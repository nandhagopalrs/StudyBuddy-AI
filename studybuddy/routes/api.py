"""JSON endpoints used by the page scripts: study material, AI chat, study time and quiz scores."""
import json
from flask import Blueprint, jsonify, request
from database.db import execute, query
from routes.helpers import check_ai_limit, current_user, find_note, log_ai_use
from services import ai_service
from services.ai_service import AIError

api_bp = Blueprint("api", __name__, url_prefix="/api")

GENERATORS = {
    "summary": ai_service.summarize,
    "flashcards": ai_service.make_flashcards,
    "quiz": ai_service.make_quiz,
    "slides": ai_service.make_slides,
}


@api_bp.route("/note/<token>/<kind>", methods=["POST"])
def generate(token, kind):
    if kind not in GENERATORS:
        return jsonify(error="Unknown type."), 400
    note = find_note(token)
    if not note:
        return jsonify(error="Note not found."), 404

    # Already generated before? Return the saved copy. It does not use your daily AI limit.
    if note[kind]:
        return jsonify(result=note[kind] if kind == "summary" else json.loads(note[kind]))

    limit_message = check_ai_limit()
    if limit_message:
        return jsonify(error=limit_message), 429
    try:
        result = GENERATORS[kind](note["content"])
    except AIError as error:
        return jsonify(error=str(error)), 502

    log_ai_use(kind)
    stored = result if kind == "summary" else json.dumps(result)
    execute(f"UPDATE notes SET {kind} = %s WHERE id = %s", (stored, note["id"]))  # kind is checked above
    return jsonify(result=result)


@api_bp.route("/chat", methods=["POST"])
def chat():
    data = request.get_json(silent=True) or {}
    message = str(data.get("message", "")).strip()
    if not message:
        return jsonify(error="Type a message first."), 400
    if len(message) > 2000:
        return jsonify(error="Message is too long (maximum 2000 characters)."), 400

    note = find_note(str(data["note"])) if data.get("note") else None
    history = data.get("history") if isinstance(data.get("history"), list) else []

    limit_message = check_ai_limit()
    if limit_message:
        return jsonify(error=limit_message), 429
    try:
        reply = ai_service.chat_reply(message, history, note["content"] if note else None)
    except AIError as error:
        return jsonify(error=str(error)), 502

    log_ai_use("chat")
    execute(
        "INSERT INTO chat_logs (note_id, user_message, ai_reply) VALUES (%s, %s, %s)",
        (note["id"] if note else None, message, reply),
    )
    return jsonify(reply=reply)


@api_bp.route("/study/log", methods=["POST"])
def study_log():
    user = current_user()
    if not user:
        return jsonify(error="Log in to save your study time."), 401
    try:
        minutes = int((request.get_json(silent=True) or {}).get("minutes"))
    except (TypeError, ValueError):
        return jsonify(error="Invalid time."), 400
    if not 1 <= minutes <= 180:
        return jsonify(error="Invalid time."), 400
    execute("INSERT INTO study_sessions (user_id, minutes) VALUES (%s, %s)", (user["id"], minutes))
    return jsonify(ok=True)


@api_bp.route("/note/<token>/quiz/attempt", methods=["POST"])
def quiz_attempt(token):
    user = current_user()
    note = find_note(token)
    if not user or not note:
        return jsonify(error="Log in to save your score."), 401
    data = request.get_json(silent=True) or {}
    try:
        score, total = int(data.get("score")), int(data.get("total"))
    except (TypeError, ValueError):
        return jsonify(error="Invalid score."), 400
    if not (1 <= total <= 50 and 0 <= score <= total):
        return jsonify(error="Invalid score."), 400
    execute(
        "INSERT INTO quiz_attempts (user_id, note_id, score, total) VALUES (%s, %s, %s, %s)",
        (user["id"], note["id"], score, total),
    )
    return jsonify(ok=True)
