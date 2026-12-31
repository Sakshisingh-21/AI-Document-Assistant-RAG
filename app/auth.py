"""Local accounts and per-request workspace selection for both servers."""
import hashlib
import hmac
import json
import re
import secrets
import sqlite3
import time
from collections import deque
from contextlib import closing, contextmanager
from contextvars import ContextVar

from starlette.concurrency import run_in_threadpool
from starlette.requests import Request
from starlette.responses import JSONResponse

from .models import Database

COOKIE = "foliquire_session"
LIFETIME = 12 * 3600


class Workspaces:
    def __init__(self, root, connect=None):
        self.root = root
        self.connect = connect
        self.current = ContextVar("workspace")
        root.mkdir(parents=True, exist_ok=True)
        self.attempts = deque()
        with self.accounts() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS users(
                    id INTEGER PRIMARY KEY, email TEXT UNIQUE NOT NULL,
                    salt BLOB NOT NULL, password_hash BLOB NOT NULL);
                CREATE TABLE IF NOT EXISTS sessions(
                    digest BLOB PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users,
                    expires INTEGER NOT NULL);
            """)

    @contextmanager
    def accounts(self):
        with closing(sqlite3.connect(self.root / "accounts.sqlite")) as db, db:
            yield db

    def transaction(self):
        return self.current.get().transaction()

    def identify(self, digest):
        with self.accounts() as db:
            return db.execute("SELECT id,email FROM users JOIN sessions ON user_id=id "
                              "WHERE digest=? AND expires>?", (digest, time.time())).fetchone()

    def authenticate(self, signup, email, password, old):
        with self.accounts() as db:
            row = db.execute("SELECT id,salt,password_hash FROM users WHERE email=?", (email,)).fetchone()
            salt = secrets.token_bytes(16) if signup or not row else row[1]
            key = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 600000)
            if signup:
                try:
                    uid = db.execute("INSERT INTO users(email,salt,password_hash) VALUES(?,?,?)",
                                     (email, salt, key)).lastrowid
                except sqlite3.IntegrityError:
                    return None
            elif row and hmac.compare_digest(key, row[2]):
                uid = row[0]
            else:
                return None
            token = secrets.token_urlsafe(32)
            db.execute("DELETE FROM sessions WHERE expires<=? OR digest=?", (time.time(), old))
            db.execute("INSERT INTO sessions VALUES(?,?,?)",
                       (hashlib.sha256(token.encode()).digest(), uid, int(time.time()) + LIFETIME))
            return token


def error(message, status):
    return JSONResponse({"detail": message}, status)


class Accounts:
    def __init__(self, app, store):
        self.app, self.store = app, store

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or not scope["path"].startswith("/api/"):
            return await self.app(scope, receive, send)

        async def private(message):
            if message["type"] == "http.response.start":
                message["headers"].append((b"cache-control", b"no-store"))
            await send(message)

        request = Request(scope, receive)
        digest = hashlib.sha256(request.cookies.get(COOKIE, "").encode()).digest()
        if request.method not in ("GET", "HEAD") and request.headers.get("x-documind") != "1":
            response = error("Missing request header.", 403)
        elif scope["path"].startswith("/api/auth/"):
            response = await self.auth(request, digest)
        else:
            user = self.store.identify(digest)
            if user:
                db = Database(self.store.root / "users" / str(user[0]), self.store.connect)
                marker = self.store.current.set(db)
                try:
                    return await self.app(scope, receive, private)
                finally:
                    self.store.current.reset(marker)
            response = error("Please log in.", 401)
        await response(scope, receive, private)

    async def auth(self, request, digest):
        action = request.url.path.removeprefix("/api/auth/")
        if action == "session" and request.method == "GET":
            user = self.store.identify(digest)
            return JSONResponse({"email": user[1] if user else None})
        if request.method != "POST":
            return error("Method not allowed.", 405)
        if action == "logout":
            with self.store.accounts() as db:
                db.execute("DELETE FROM sessions WHERE digest=?", (digest,))
            response = JSONResponse({"email": None})
            response.delete_cookie(COOKIE)
            return response
        if action not in ("login", "signup"):
            return error("Unknown action.", 404)
        data = bytearray()
        async for chunk in request.stream():
            if len(data) + len(chunk) > 4096:
                return error("Request too large.", 413)
            data.extend(chunk)
        try:
            body = json.loads(data.decode())
            email, password = body["email"].strip().lower(), body["password"]
            if not isinstance(password, str):
                raise ValueError
            password.encode()
        except (ValueError, KeyError, AttributeError, TypeError, RecursionError):
            return error("Enter your email and password.", 400)
        if len(email) > 254 or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email, re.ASCII) or not email.isprintable():
            return error("Enter a valid email address.", 400)
        if not 12 <= len(password) <= 256:
            return error("Use a password with 12 to 256 characters.", 400)
        attempts = self.store.attempts
        now = time.monotonic()
        while attempts and attempts[0] < now - 60:
            attempts.popleft()
        if len(attempts) >= 20:
            return error("Too many attempts. Try again in a minute.", 429)
        attempts.append(now)
        token = await run_in_threadpool(self.store.authenticate, action == "signup", email, password, digest)
        if not token:
            if action == "signup":
                return error("That email is already registered. Try logging in.", 409)
            return error("Incorrect email or password.", 401)
        response = JSONResponse({"email": email})
        response.set_cookie(COOKIE, token, httponly=True, samesite="strict",
                            secure=request.url.scheme == "https", max_age=LIFETIME)
        return response
