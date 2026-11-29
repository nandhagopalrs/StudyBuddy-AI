"""All settings live here. Values come from the .env file."""
import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-change-me")
    MAX_CONTENT_LENGTH = 10 * 1024 * 1024  # 10 MB upload limit
    SESSION_COOKIE_SAMESITE = "Lax"

    DB_HOST = os.getenv("DB_HOST", "localhost")
    DB_PORT = int(os.getenv("DB_PORT", "3306"))
    DB_USER = os.getenv("DB_USER", "root")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "")
    DB_NAME = os.getenv("DB_NAME", "studybuddy")

    ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "admin")
    ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "")

    AI_API_KEY = os.getenv("AI_API_KEY", "")
    AI_BASE_URL = os.getenv("AI_BASE_URL", "https://generativelanguage.googleapis.com/v1beta/openai/")
    AI_MODEL = os.getenv("AI_MODEL", "gemini-3.8-flash")

    LIMIT_AI_PER_DAY_GUEST = int(os.getenv("LIMIT_AI_PER_DAY_GUEST", "10"))
    LIMIT_AI_PER_DAY_USER = int(os.getenv("LIMIT_AI_PER_DAY_USER", "40"))
