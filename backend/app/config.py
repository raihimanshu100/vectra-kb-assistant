"""Central config. Everything tunable lives here or in .env, never hard-coded in logic."""
import os
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")

# .env uses "Open_api"; also accept the standard name.
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY") or os.getenv("Open_api", "")
PINECONE_API_KEY = os.getenv("PINECONE_API_KEY", "")
PINECONE_INDEX = os.getenv("PINECONE_INDEX", "vectra-kb")

EMBED_MODEL = os.getenv("EMBED_MODEL", "text-embedding-3-small")
EMBED_DIM = 1536
CHAT_MODEL = os.getenv("CHAT_MODEL", "gpt-4.1-mini")
# 0 = most repeatable. Higher values vary the wording and can drift from the KB.
TEMPERATURE = float(os.getenv("TEMPERATURE", "0"))

TOP_K = int(os.getenv("TOP_K", "4"))
SIM_THRESHOLD = float(os.getenv("SIM_THRESHOLD", "0.20"))  # measured: off-topic <= 0.15, work >= 0.27
MAX_QUESTION_CHARS = 1000
HISTORY_MESSAGES = 6  # earlier chat messages used as context (3 exchanges)

KB_DIR = ROOT / "kb"
PROMPT_DIR = ROOT / "backend" / "prompts"
