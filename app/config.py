import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    root: Path = Path(os.getenv("DATA_DIR", "data"))
    host: str = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
    model: str = os.getenv("CHAT_MODEL", "qwen2.5:3b")
    embed: str = os.getenv("EMBED_MODEL", "nomic-embed-text")
    size: int = int(os.getenv("CHUNK_SIZE", 700))
    overlap: int = int(os.getenv("CHUNK_OVERLAP", 100))
    limit: int = int(os.getenv("MAX_MB", 20)) * 1048576
    k: int = int(os.getenv("TOP_K", 5))

    def __post_init__(self):
        if not (0 <= self.overlap < self.size <= 1200 and 1 <= self.k <= 10):
            raise ValueError("Check chunk length, overlap and TOP_K")
