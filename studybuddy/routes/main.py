"""Public and student pages: home, about, chat, upload, notes, study timer and downloads."""
import io
import json
import re
import secrets
from textwrap import shorten
from flask import Blueprint, abort, flash, redirect, render_template, request, send_file, url_for
from database.db import execute, query
from routes.helpers import check_csrf, current_user, find_note, get_note_or_404, student_required
from services import export_service
from services.pdf_service import extract_text
from services.progress_service import build_progress

main_bp = Blueprint("main", __name__)


def _safe_name(title):
    return re.sub(r"[^A-Za-z0-9_-]+", "-", title).strip("-")[:40] or "notes"


@main_bp.route("/")
def home():
    return render_template("home.html")


@main_bp.route("/about")
def about():
    return render_template("about.html")


@main_bp.route("/chat")
def chat():
    token = request.args.get("note", "")
    note = find_note(token) if token else None
    return render_template("chat.html", note=note)


@main_bp.route("/upload", methods=["POST"])
def upload():
    pasted = request.form.get("text", "").strip()
    file = request.files.get("pdf")
    try:
        if file and file.filename:
            if not file.filename.lower().endswith(".pdf"):
                raise ValueError("Please upload a PDF file.")
            content = extract_text(file.stream)
            title = file.filename.rsplit(".", 1)[0][:100]
        elif len(pasted) >= 50:
            content = pasted[:40000]
            title = shorten(pasted, width=60, placeholder="...")
            if title == "...":  # first word is very long
                title = " ".join(pasted.split())[:60]
        else:
            raise ValueError("Upload a PDF or paste at least 50 characters of notes.")
    except ValueError as error:
        flash(str(error), "error")
        return redirect(url_for("main.home"))

    user = current_user()
    token = secrets.token_urlsafe(8)
    execute(
        "INSERT INTO notes (token, user_id, title, content) VALUES (%s, %s, %s, %s)",
        (token, user["id"] if user else None, title, content),
    )
    return redirect(url_for("main.note", token=token))


@main_bp.route("/note/<token>")
def note(token):
    row = get_note_or_404(token)
    note_data = {
        "token": row["token"],
        "title": row["title"],
        "loggedIn": bool(current_user()),
        "summary": row["summary"],
        "flashcards": json.loads(row["flashcards"]) if row["flashcards"] else None,
        "quiz": json.loads(row["quiz"]) if row["quiz"] else None,
        "slides": json.loads(row["slides"]) if row["slides"] else None,
    }
    return render_template("note.html", note=row, note_data=note_data)


@main_bp.route("/note/<token>/pdf/<kind>")
def download_pdf(token, kind):
    row = get_note_or_404(token)
    if kind not in ("summary", "flashcards", "quiz") or not row[kind]:
        abort(404)
    content = row[kind] if kind == "summary" else json.loads(row[kind])
    data = export_service.build_pdf(row["title"], kind, content)
    return send_file(io.BytesIO(data), mimetype="application/pdf", as_attachment=True,
                     download_name=f"{_safe_name(row['title'])}-{kind}.pdf")


@main_bp.route("/note/<token>/pptx")
def download_pptx(token):
    row = get_note_or_404(token)
    if not row["slides"]:
        abort(404)
    data = export_service.build_pptx(row["title"], json.loads(row["slides"]))
    return send_file(io.BytesIO(data), as_attachment=True, download_name=f"{_safe_name(row['title'])}-slides.pptx",
                     mimetype="application/vnd.openxmlformats-officedocument.presentationml.presentation")


@main_bp.route("/my-notes")
@student_required
def my_notes():
    notes = query(
        "SELECT token, title, created_at, summary IS NOT NULL AS has_summary, flashcards IS NOT NULL AS has_cards, "
        "quiz IS NOT NULL AS has_quiz, slides IS NOT NULL AS has_slides "
        "FROM notes WHERE user_id = %s ORDER BY id DESC",
        (current_user()["id"],),
    )
    return render_template("my_notes.html", notes=notes)


@main_bp.route("/my-notes/<token>/delete", methods=["POST"])
@student_required
def delete_my_note(token):
    check_csrf()
    row = find_note(token)
    if not row or row["user_id"] != current_user()["id"]:
        abort(404)
    execute("DELETE FROM notes WHERE id = %s", (row["id"],))
    flash("Note deleted.", "ok")
    return redirect(url_for("main.my_notes"))


@main_bp.route("/study")
def study():
    user = current_user()
    return render_template("study.html", progress=build_progress(user["id"]) if user else None)
