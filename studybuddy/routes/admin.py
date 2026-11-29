"""Admin area. Only the owner can log in (username and password come from .env)."""
import hmac
import time
from datetime import timedelta
from functools import wraps
from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from config import Config
from database.db import execute, query
from routes.helpers import check_csrf

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


def _same(a, b):
    return hmac.compare_digest(a.encode(), b.encode())


def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if not session.get("is_admin"):
            return redirect(url_for("admin.login"))
        return view(*args, **kwargs)
    return wrapper


def _daily(table):
    """Counts per day for the last 14 days. The table name is fixed in this file, never from a user."""
    rows = query(
        f"SELECT DATE(created_at) AS d, COUNT(*) AS n FROM {table} "
        "WHERE created_at >= CURDATE() - INTERVAL 13 DAY GROUP BY DATE(created_at)"
    )
    counts = {r["d"]: r["n"] for r in rows}
    today = query("SELECT CURDATE() AS d", one=True)["d"]
    days = [today - timedelta(days=i) for i in range(13, -1, -1)]
    biggest = max([counts.get(d, 0) for d in days] + [1])
    return [
        {"label": d.strftime("%d"), "full": d.strftime("%d %b"), "n": counts.get(d, 0),
         "pct": round(counts.get(d, 0) / biggest * 100)}
        for d in days
    ]


@admin_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        check_csrf()
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        if not Config.ADMIN_PASSWORD:
            flash("Admin password is not set. Add ADMIN_PASSWORD in the .env file.", "error")
        elif _same(username, Config.ADMIN_USERNAME) and _same(password, Config.ADMIN_PASSWORD):
            session.clear()
            session["is_admin"] = True
            return redirect(url_for("admin.dashboard"))
        else:
            time.sleep(1)  # slows down password guessing
            flash("Wrong username or password.", "error")
    return render_template("admin_login.html")


@admin_bp.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("main.home"))


@admin_bp.route("/")
@login_required
def dashboard():
    def count(sql):
        return query(sql, one=True)["n"]

    usage_rows = query(
        "SELECT identity, COUNT(*) AS n FROM usage_log WHERE created_at >= NOW() - INTERVAL 1 DAY GROUP BY identity"
    )
    usage = {r["identity"]: r["n"] for r in usage_rows}

    stats = {
        "users": count("SELECT COUNT(*) AS n FROM users"),
        "notes": count("SELECT COUNT(*) AS n FROM notes"),
        "chats": count("SELECT COUNT(*) AS n FROM chat_logs"),
        "ai_today": sum(usage.values()),
        "guest_ai_today": sum(n for who, n in usage.items() if who.startswith("ip:")),
    }
    users = query(
        "SELECT u.id, u.name, u.email, u.is_blocked, u.created_at, "
        "(SELECT COUNT(*) FROM notes WHERE user_id = u.id) AS notes "
        "FROM users u ORDER BY u.id DESC LIMIT 50"
    )
    for u in users:
        u["ai_today"] = usage.get(f"u:{u['id']}", 0)

    notes = query(
        "SELECT n.id, n.token, n.title, CHAR_LENGTH(n.content) AS size, u.name AS owner, "
        "n.summary IS NOT NULL AS has_summary, n.flashcards IS NOT NULL AS has_cards, "
        "n.quiz IS NOT NULL AS has_quiz, n.slides IS NOT NULL AS has_slides, n.created_at "
        "FROM notes n LEFT JOIN users u ON u.id = n.user_id ORDER BY n.id DESC LIMIT 50"
    )
    chats = query("SELECT user_message, ai_reply, created_at FROM chat_logs ORDER BY id DESC LIMIT 30")

    return render_template(
        "admin_dashboard.html", stats=stats, users=users, notes=notes, chats=chats,
        notes_chart=_daily("notes"), ai_chart=_daily("usage_log"),
        limit_guest=Config.LIMIT_AI_PER_DAY_GUEST, limit_user=Config.LIMIT_AI_PER_DAY_USER,
    )


@admin_bp.route("/notes/<int:note_id>/delete", methods=["POST"])
@login_required
def delete_note(note_id):
    check_csrf()
    execute("DELETE FROM notes WHERE id = %s", (note_id,))
    flash("Note deleted.", "ok")
    return redirect(url_for("admin.dashboard"))


@admin_bp.route("/users/<int:user_id>/block", methods=["POST"])
@login_required
def toggle_block(user_id):
    check_csrf()
    execute("UPDATE users SET is_blocked = 1 - is_blocked WHERE id = %s", (user_id,))
    flash("User updated.", "ok")
    return redirect(url_for("admin.dashboard"))
