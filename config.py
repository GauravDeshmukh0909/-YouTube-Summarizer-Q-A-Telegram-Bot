import os
from dotenv import load_dotenv

# Load .env file
load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3")

# Transcript chunking limit (llama3 context window)
MAX_TRANSCRIPT_CHARS = 10000

# Session/cache expiry: 2 hours
CACHE_TTL_SECONDS = 7200

if not BOT_TOKEN:
    raise ValueError("❌ BOT_TOKEN is missing! Add it to your .env file.")
