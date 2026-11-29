"""Shared helpers: CSRF token, logged-in student, note access and daily AI limits."""
import hmac
import secrets
from functools import wraps
from flask import abort, flash, g, redirect, request, session, url_for
from config import Config
from database.db import execute, query


# ---------- CSRF (protects forms from fake requests) ----------
def csrf_token():
    if "csrf" not in session:
        session["csrf"] = secrets.token_hex(16)
    return session["csrf"]


def check_csrf():
    sent = request.form.get("csrf", "").encode()
    if not hmac.compare_digest(sent, session.get("csrf", "").encode()):
        abort(400)


# ---------- Logged-in student ----------
def _load_user():
    user_id = session.get("user_id")
    if not user_id:
        return None
    try:
        user = query("SELECT id, name, email, is_blocked FROM users WHERE id = %s", (user_id,), one=True)
    except Exception:
        return None
    if not user or user["is_blocked"]:
        session.pop("user_id", None)
        return None
    return user


def current_user():
    if "user" not in g:
        g.user = _load_user()
    return g.user


def student_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if not current_user():
            flash("Please log in first.", "error")
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)
    return wrapper


# ---------- Notes: who may open which note ----------
def can_access(note):
    """Guest notes are open to anyone with the link. A student's notes are private to them."""
    if note["user_id"] is None or session.get("is_admin"):
        return True
    user = current_user()
    return bool(user and user["id"] == note["user_id"])


def find_note(token):
    note = query("SELECT * FROM notes WHERE token = %s", (token,), one=True)
    return note if note and can_access(note) else None


def get_note_or_404(token):
    note = find_note(token)
    if not note:
        abort(404)
    return note


# ---------- Daily AI limits ----------
def _identity():
    user = current_user()
    if user:
        return f"u:{user['id']}", Config.LIMIT_AI_PER_DAY_USER
    return f"ip:{request.remote_addr}", Config.LIMIT_AI_PER_DAY_GUEST


def check_ai_limit():
    """Returns an error message if today's limit is used up, otherwise None."""
    identity, limit = _identity()
    used = query(
        "SELECT COUNT(*) AS n FROM usage_log WHERE identity = %s AND created_at >= NOW() - INTERVAL 1 DAY",
        (identity,), one=True,
    )["n"]
    if used >= limit:
        tip = " Log in to get a higher limit." if identity.startswith("ip:") else ""
        return f"Daily AI limit reached ({limit} per day).{tip} Try again tomorrow."
    return None


def log_ai_use(action):
    execute("INSERT INTO usage_log (identity, action) VALUES (%s, %s)", (_identity()[0], action))
