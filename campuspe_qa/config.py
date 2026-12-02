"""Central configuration. Secrets come from .env / environment variables only."""
import os
import pathlib


def _load_env():
    p = pathlib.Path(__file__).parent / ".env"
    if p.exists():
        for line in p.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"'))


_load_env()

BASE_URL = os.getenv("CP_BASE_URL", "https://preprod-5927.campuspe.com").rstrip("/")
STUDENT_EMAIL = os.getenv("CP_STUDENT_EMAIL", "")
STUDENT_PASSWORD = os.getenv("CP_STUDENT_PASSWORD", "")
API_LOGIN_PATH = os.getenv("CP_API_LOGIN_PATH", "")
MAX_PAGES = int(os.getenv("CP_MAX_PAGES", "25"))

# Tune these after exploring the app manually
LOGIN_PATHS = ["/login", "/signin", "/auth/login", "/student/login"]
PROTECTED_PATHS = ["/dashboard", "/profile", "/student/dashboard", "/applications", "/resume"]
ADMIN_PATHS = ["/admin", "/admin/dashboard", "/college/dashboard", "/employer/dashboard"]
