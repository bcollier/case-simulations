"""Settings from the environment: a local .env file during development, Vercel
environment variables in production. Real environment variables always win
over .env (setdefault), so tests can blank keys before importing."""
import os
import secrets

PROJECT_ROOT = os.path.dirname(os.path.dirname(__file__))


def _load_dotenv() -> None:
    """Read KEY=value lines from the project's .env into os.environ (without overriding)."""
    dotenv = os.path.join(PROJECT_ROOT, ".env")
    if not os.path.exists(dotenv):
        return
    with open(dotenv) as lines:
        for line in lines:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                name, value = line.split("=", 1)
                os.environ.setdefault(name.strip(), value.strip())


_load_dotenv()

# Claude: the board debrief uses MODEL; interviews and the mentor use the faster CHAT_MODEL.
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
MODEL = os.environ.get("FOG_MODEL", "claude-opus-5-5")
# Storage: Supabase in production, SQLite locally.
SUPABASE_URL = os.environ.get("SUPABASE_URL", "").rstrip("/")
SUPABASE_KEY = os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "")
# Completion codes are an HMAC of the run id; the admin key unlocks the instructor dashboard.
_configured_secret = os.environ.get("FOG_CODE_SECRET", "")
HOSTED = bool(os.environ.get("VERCEL_ENV") in {"production", "preview"} or SUPABASE_URL)
if HOSTED and len(_configured_secret) < 32:
    raise RuntimeError("Set a random FOG_CODE_SECRET of at least 32 characters for hosted deployments.")
CODE_SECRET = _configured_secret if len(_configured_secret) >= 32 else secrets.token_hex(32)
ADMIN_KEY = os.environ.get("FOG_ADMIN_KEY", "")
CODES_ONLY = os.environ.get("FOG_CODES_ONLY", "1") == "1"          # default: only class codes can start a game
DAILY_BUDGET = float(os.environ.get("FOG_DAILY_BUDGET", "50"))      # default cap on AI spending per day, US$
SQLITE_PATH = os.environ.get("FOG_SQLITE", os.path.join(PROJECT_ROOT, "local", "fogline.db"))
CHAT_MODEL = os.environ.get("FOG_CHAT_MODEL", "claude-sonnet-5-5")   # character interviews: fast replies for voice
# ElevenLabs voices (text-to-speech) and the student's spoken questions (speech-to-text).
ELEVENLABS_API_KEY = os.environ.get("ELEVENLABS_API_KEY", "")
ELEVENLABS_TTS_MODEL = os.environ.get("ELEVENLABS_TTS_MODEL", "eleven_flash_v2_5")
ELEVENLABS_STT_MODEL = os.environ.get("ELEVENLABS_STT_MODEL", "scribe_v2")
