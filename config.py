import logging
import os
import shutil
from datetime import timedelta

SERVERLESS = bool(
    os.environ.get("VERCEL")
    or os.environ.get("VERCEL_ENV")
    or os.environ.get("AWS_LAMBDA_FUNCTION_NAME")
)

BASE_DIR = "/tmp" if SERVERLESS else os.getcwd()
DOWNLOAD_FOLDER = os.path.join(BASE_DIR, "downloads")
MUSIC_FOLDER = os.path.join(DOWNLOAD_FOLDER, "music")

os.makedirs(DOWNLOAD_FOLDER, exist_ok=True)
os.makedirs(MUSIC_FOLDER, exist_ok=True)

LOG_LEVEL = os.environ.get("LOG_LEVEL", "INFO").upper()
logging.basicConfig(
    level=getattr(logging, LOG_LEVEL, logging.INFO),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)


def _resolve_cookies_file():
    """Return a usable cookies file path, or None.

    Local mode: reads ``GRABIFY_COOKIES_FILE`` (default ``cookies.txt``).
    Serverless mode: the filesystem is read-only except /tmp, so cookies must
    be supplied through the ``GRABIFY_COOKIES`` env var (raw Netscape format or
    base64-encoded). They are decoded to /tmp/cookies.txt on import.
    """
    if SERVERLESS:
        raw = os.environ.get("GRABIFY_COOKIES", "")
        if raw:
            try:
                import base64

                content = base64.b64decode(raw).decode("utf-8", errors="replace")
                if "# Netscape" not in content[:500]:
                    content = raw
            except Exception:
                content = raw
            try:
                path = os.path.join("/tmp", "cookies.txt")
                with open(path, "w", encoding="utf-8") as f:
                    f.write(content if content.endswith("\n") else content + "\n")
                logging.getLogger(__name__).info("Loaded cookies from GRABIFY_COOKIES env var")
                return path
            except Exception:
                return None
        return None
    path = os.environ.get("GRABIFY_COOKIES_FILE", "cookies.txt")
    return path if os.path.isfile(path) else None


COOKIES_FILE = _resolve_cookies_file()

SUPPORTED_BROWSERS = {
    "brave",
    "chrome",
    "chromium",
    "edge",
    "firefox",
    "opera",
    "safari",
    "vivaldi",
    "whale",
}


def _resolve_browser_cookies():
    """Return a browser name for yt-dlp's cookies-from-browser, or None.

    Desktop/local mode only: set ``GRABIFY_BROWSER_COOKIES`` to a browser
    name (e.g. ``chrome``) and yt-dlp will reuse that browser's logged-in
    session cookies, which is required for Instagram and many Facebook posts.
    Ignored in serverless mode (no access to the browser's cookie store).
    """
    if SERVERLESS:
        return None
    value = os.environ.get("GRABIFY_BROWSER_COOKIES", "").strip().lower()
    return value if value in SUPPORTED_BROWSERS else None


BROWSER_COOKIES = _resolve_browser_cookies()

PLATFORM_NAMES = {
    "youtube": "YouTube",
    "instagram": "Instagram",
    "facebook": "Facebook",
    "tiktok": "TikTok",
    "twitter": "X (Twitter)",
    "reddit": "Reddit",
    "pinterest": "Pinterest",
    "vimeo": "Vimeo",
    "dailymotion": "Dailymotion",
    "twitch": "Twitch",
    "linkedin": "LinkedIn",
    "snapchat": "Snapchat",
    "whatsapp": "WhatsApp",
    "telegram": "Telegram",
    "rumble": "Rumble",
    "bitchute": "BitChute",
}

_URL_PLATFORM_HINTS = {
    "youtube.com": "youtube",
    "youtu.be": "youtube",
    "instagram.com": "instagram",
    "facebook.com": "facebook",
    "fb.watch": "facebook",
    "fb.com": "facebook",
    "tiktok.com": "tiktok",
    "twitter.com": "twitter",
    "x.com": "twitter",
    "reddit.com": "reddit",
    "pinterest.": "pinterest",
    "vimeo.com": "vimeo",
    "dailymotion.com": "dailymotion",
    "twitch.tv": "twitch",
    "linkedin.com": "linkedin",
    "snapchat.com": "snapchat",
    "whatsapp.com": "whatsapp",
    "t.me": "telegram",
    "telegram.": "telegram",
    "rumble.com": "rumble",
    "bitchute.com": "bitchute",
}


def detect_platform(url):
    """Best-effort platform key (e.g. ``instagram``) from a URL."""
    if not url or not isinstance(url, str):
        return ""
    lower = url.lower()
    for hint, key in _URL_PLATFORM_HINTS.items():
        if hint in lower:
            return key
    return ""


def platform_label(key):
    """Human-readable platform name for a platform key."""
    return PLATFORM_NAMES.get(key, "This platform")


def get_ffmpeg_path():
    """Return a usable ffmpeg/avconv binary path or None.

    Prefers a system binary, falls back to the statically bundled
    imageio-ffmpeg binary so audio extraction and format merging work
    even inside serverless runtimes without ffmpeg installed.
    """
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None


class ProductionConfig:
    SERVER_NAME = None
    PREFERRED_URL_SCHEME = "https" if SERVERLESS else "http"
    SESSION_COOKIE_SECURE = SERVERLESS
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    PERMANENT_SESSION_LIFETIME = timedelta(hours=2)


def format_duration(seconds):
    if not seconds:
        return "--:--"
    seconds = int(seconds)
    minutes = seconds // 60
    secs = seconds % 60
    if minutes >= 60:
        hours = minutes // 60
        minutes = minutes % 60
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes}:{secs:02d}"


def format_number(num):
    if not num:
        return "--"
    if num >= 1_000_000_000:
        return f"{num / 1_000_000_000:.1f}B"
    if num >= 1_000_000:
        return f"{num / 1_000_000:.1f}M"
    if num >= 1_000:
        return f"{num / 1_000:.1f}K"
    return str(num)


def is_valid_url(url):
    if not url or not isinstance(url, str):
        return False
    url = url.strip()
    if len(url) > 2048:
        return False
    return url.startswith("http://") or url.startswith("https://")