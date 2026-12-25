
from pathlib import Path
import os
from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parents[1]
ENV_FILE = BACKEND_DIR / ".env"

load_dotenv(ENV_FILE, encoding="utf-8-sig")

# ==========================================
# SECURITY CONFIGURATION
# ==========================================

SECRET_KEY = os.getenv("SECRET_KEY", "")
ALGORITHM = os.getenv("ALGORITHM", "HS256")

ACCESS_TOKEN_EXPIRE_MINUTES = int(
    os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30")
)

# ==========================================
# GEMINI CONFIGURATION
# ==========================================

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv(
    "GEMINI_MODEL",
    "gemini-2.5-flash"
)

# ==========================================
# GROQ CONFIGURATION
# ==========================================

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = os.getenv(
    "GROQ_MODEL",
    "openai/gpt-oss-20b"
)

# ==========================================
# AI PROVIDER CONFIGURATION
# ==========================================

# Supported providers: mock, gemini, groq

AI_PROVIDER = os.getenv(
    "AI_PROVIDER",
    "mock"
).lower().strip()

# ==========================================
# VALIDATE CONFIGURATION
# ==========================================

if len(SECRET_KEY.encode("utf-8")) < 32:
    raise RuntimeError(
        "SECRET_KEY must contain at least 32 bytes. Check backend/.env"
    )

if ALGORITHM != "HS256":
    raise RuntimeError("Unsupported JWT algorithm.")

if AI_PROVIDER not in ("mock", "gemini", "groq"):
    raise RuntimeError(
        "AI_PROVIDER must be 'mock', 'gemini', or 'groq'."
    )

if AI_PROVIDER == "gemini" and not GEMINI_API_KEY:
    raise RuntimeError(
        "GEMINI_API_KEY is missing. Check backend/.env"
    )

if AI_PROVIDER == "groq" and not GROQ_API_KEY:
    raise RuntimeError(
        "GROQ_API_KEY is missing. Check backend/.env"
    )
