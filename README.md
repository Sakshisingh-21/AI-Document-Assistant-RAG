# DocuMind AI

A local PDF workspace with separate accounts, local retrieval, extractive question answering, summaries and page previews. The application needs no model API key. Internet access is needed to install dependencies and download model weights. Keep the Ollama endpoint local.

## Local accounts

Choose **Sign up** and enter an email address and a password of 12 to 256 characters. Email addresses serve as local usernames. There is no email verification or password recovery. Sign up opens your workspace immediately. Use **Log out** to end the session on this browser. Sessions expire after 12 hours.

Each account starts empty. The server stores account records in `accounts.sqlite` and individual libraries in `users/<id>/workspace.sqlite` under the configured data directory. Existing single-user databases stay in place and are never automatically assigned to a new account. Re-upload PDFs to add them to your account.

For the local offline version with bundled dependencies and built frontend, run `python run_offline.py` and open http://127.0.0.1:8080. It uses lexical search and a separate `.offline-workspace` directory. Stop this server before starting Docker on the same port.

## Start with Docker Desktop and native Ollama

Use Docker Compose v2 and a running Ollama installation on the host. This keeps inference on the host on macOS, including access to Apple hardware acceleration. The app containers do not download or run models.

Open the Ollama desktop application or start the server in its own terminal if it is not already running.

```sh
ollama serve
```

In a second terminal at the repository root run

```sh
ollama pull qwen2.5:3b
ollama pull nomic-embed-text
ollama list
docker compose up --build
```

Open **http://127.0.0.1:8080**. Upload [Kestrel.pdf](examples/Kestrel.pdf), select it and try the questions below. Choose multiple files to queue uploads. Each conversation uses one selected PDF. Press Enter to send or Shift+Enter for a new line. Click a page chip to inspect the source. Use the plus beside Conversations for a fresh thread.

Run `docker compose down` to stop. The named volume survives this command. Compose reads optional overrides from a root `.env` file copied from [.env.example](.env.example). The default host endpoint inside Docker Desktop is `http://host.docker.internal:11434`. If host networking blocks it, use the native setup below. Keep Ollama off public interfaces.

## Native development

Use 64-bit Python 3.12 and Node 24 with npm. Run the two model pulls above first. The following commands assume a shell in the repository root.

### Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m uvicorn app.main:create_app --factory --host 127.0.0.1 --port 8000
```

If `python --version` is not 3.12, use `py -3.12 -m venv .venv` with the Python launcher.

### macOS or Linux

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.lock
python -m pip check
python -m uvicorn app.main:create_app --factory --host 127.0.0.1 --port 8000
```

### Frontend in another terminal

```sh
cd frontend
npm ci
npm run dev
```

Open **http://127.0.0.1:5173**. Vite proxies API requests to port 8000. Use `npm.cmd` on Windows if PowerShell blocks `npm.ps1`. The API schema is at http://127.0.0.1:8000/docs. Mutations require the header `X-DocuMind: 1`. A single upload is a raw PDF body posted to `/api/documents?filename=example.pdf`. The browser queues files individually and reports transfer progress followed by indexing status.

## Architecture

```mermaid
flowchart TD
    UI[React + TypeScript + Tailwind] -->|Vite or nginx| API[FastAPI + Pydantic]
    API -->|signature, size, checksum| PDF[PyMuPDF]
    PDF -->|physical page chunks| EMB[Ollama embed]
    EMB --> IDX[FAISS IDMap2 cosine]
    IDX --> DB[(SQLite via SQLAlchemy)]
    PDF --> DB
    API -->|selected PDF and chat| R[Scoped retrieval]
    DB --> R
    R -->|evidence and limited history| LC[LangChain Core prompt]
    LC --> LLM[Ollama structured chat]
    LLM --> V[Exact quote and ID validation]
    V -->|NDJSON| UI
    V --> DB
    DB -->|PDF bytes| PRE[PyMuPDF PNG preview]
    PRE --> UI
```

- **Storage.** Startup initializes SQLite in WAL mode. SQLAlchemy owns connections to the file. Explicit SQLite transactions group the PDF bytes, SHA-256 checksum, page chunks and serialized FAISS index. Native data defaults to `data/workspace.sqlite`. Compose stores it in `/data`. Only use a trusted local database. Stop the service before copying its data directory.
- **Indexing.** Chunk offsets count characters. Chunks never cross physical PDF pages, including when blank pages are skipped. Embeddings are batched in groups of 16 with Nomic search prefixes. Each document gets an independent normalized inner-product index keyed by actual chunk primary keys. Search results are joined against the selected document only. One process serializes writes and inference, with a conflict response for concurrent work. Run one worker.
- **Lifecycle.** The refresh icon rebuilds a document after model or chunk setting changes. A failed rebuild rolls back. New chunks receive fresh IDs. Old messages keep immutable citation snapshots with their original IDs, page and quote. Deletion cascades to chunks, chats and turns and removes the embedded index. This is logical deletion, without secure erasure of database files or backups.
- **Generation.** A short follow-up also uses the previous question for retrieval. Up to three recent turns supply limited conversational context. The model selects verbatim passages from the retrieved set. Complete validated passages stream as NDJSON, followed by a completion record after persistence. Missing or invalid evidence produces an abstention. The summary action samples up to ten evenly spaced chunks, then selects key passages. It can miss details in long PDFs. Responses are extractive, so do not expect calculations, paraphrases or exhaustive synthesis.
- **Trust boundary.** The prompt marks all evidence and history as untrusted. No tools, model-directed actions, HTML injection, uploaded scripts or PDF JavaScript are executed. The server derives all citation metadata. An exact substring and correct chunk ID prove provenance only. An irrelevant quote can still pass. Prompt injection can affect passage selection. Review the preview for substantive decisions.
- **Limits.** Designed for a 16 GB laptop with a 3B chat model and an 8192-token context. Memory and latency have not been benchmarked. Defaults are 20 MiB per PDF, 300 pages, 1.5 million text characters, 4000 chunks, 700 characters per chunk, 100 overlap and five neighbors. nginx caps requests at 100 MiB. PyMuPDF runs in process. These bounds do not prevent every malformed or compressed PDF from exhausting resources. Login protects API access. Files and chats are not encrypted at rest. Do not publish it as a multi-user service.

## Example queries

| Question | Expected evidence in Kestrel.pdf |
|---|---|
| What is the Cedar library archive code? | Page 5, CL-52 |
| What is the River shuttle departure time? | Page 3, 08:25 |
| What is the Finch trail marker color? | Page 8, teal |
| Who designed the district? | No evidence, abstain |

## Verification and evaluation

Use the virtual environment's Python from the repository root. On Windows substitute `.\.venv\Scripts\python.exe` for `python` or activate the environment.

```sh
python -m pytest -q
python -m examples.fixture
python evaluate.py
python evaluate.py --real
cd frontend
npm test
npm run build
```

The separate real smoke test uses a temporary database and requires both pulled models. Run from the repository root.

```sh
REAL_OLLAMA=1 python -m pytest -q tests/test_api.py::test_real
```

```powershell
$env:REAL_OLLAMA='1'
.\.venv\Scripts\python.exe -m pytest -q tests/test_api.py::test_real
Remove-Item Env:REAL_OLLAMA
```

[36 labels](examples/labels.json) contain expected values, exact sentences, page numbers and six absent questions. The [offline report](evaluation.md) measures a test-only word-count retriever and sentence selector through the API. The production app never uses that baseline. The real evaluation writes `evaluation-ollama.md` after a successful run. Both use automated checks. Neither measures human-rated relevance. Keep default chunk sizes for comparison.

### Verification status in the original workspace

15 backend tests passed with cached packages, native SQLite test connections and simulated inference/search. FAISS and real inference were skipped in the regular run. The explicit smoke run failed at the missing SQLAlchemy import. Ollama was also unavailable. Four frontend protocol tests passed, TypeScript syntax transpilation passed and Compose configuration validated. The React rendering, complete typecheck, production bundle, Docker images, SQLAlchemy, LangChain, FAISS and actual model quality remain unverified. The environment blocked registry downloads and Docker engine access. Both version locks were assembled offline without integrity hashes. npm accepted the lock in dry-run mode. A networked clean installation is still required to confirm the dependency graph. The included CI workflow runs installation, deterministic tests, evaluation and builds on a connected runner.

## Troubleshooting

| Symptom | Check |
|---|---|
| Unable to index or answer | Run `ollama list`, confirm exact model tags and test `curl http://127.0.0.1:11434/api/tags`. Let the first model load finish. Check the API log for the exception type. |
| Host works but Compose fails | Use Docker Desktop with host resolution or run the native setup. On Linux the native setup avoids host gateway configuration. |
| Model or vector dimensions changed | Restart after editing `.env`, then reindex using the refresh icon. Use a model compatible with the search prefixes. |
| Unreadable or partial PDF | Unlock encrypted PDFs. Apply OCR to scans before uploading. Pages with little readable text are skipped. Headers on a scan can fool detection. Printed page labels may differ from physical page numbers. |
| Large file or slow indexing | Split the PDF or reduce overlap. Lower TOP_K for shorter answers. Avoid parallel uploads from other tabs. |
| Dependency installation fails | Check registry access, Python 3.12 and Node 24. Inspect the first resolver error. Use a fresh virtual environment. On macOS use native architecture binaries throughout. |
| No answers after a restart | Verify the same data directory or Compose volume is mounted. Native and container workspaces are separate. |
| Chat interrupted | Reopen conversation history. Only completed turns are committed. |
