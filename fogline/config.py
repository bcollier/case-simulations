"""Settings from the environment (.env locally, Vercel env vars in production)."""
import os


def _load_dotenv():
    path = os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env")
    if os.path.exists(path):
        for line in open(path):
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


_load_dotenv()

ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
MODEL = os.environ.get("FOG_MODEL", "claude-opus-5-5")
SUPABASE_URL = os.environ.get("SUPABASE_URL", "").rstrip("/")
SUPABASE_KEY = os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "")
CODE_SECRET = os.environ.get("FOG_CODE_SECRET", "dev-secret-change-me")
ADMIN_KEY = os.environ.get("FOG_ADMIN_KEY", "")
SQLITE_PATH = os.environ.get("FOG_SQLITE", os.path.join(os.path.dirname(os.path.dirname(__file__)), "local", "fogline.db"))
CHAT_MODEL = os.environ.get("FOG_CHAT_MODEL", "claude-sonnet-5-5")   # character interviews: fast replies for voice
ELEVENLABS_API_KEY = os.environ.get("ELEVENLABS_API_KEY", "")
ELEVENLABS_TTS_MODEL = os.environ.get("ELEVENLABS_TTS_MODEL", "eleven_flash_v2_5")
ELEVENLABS_STT_MODEL = os.environ.get("ELEVENLABS_STT_MODEL", "scribe_v2")
