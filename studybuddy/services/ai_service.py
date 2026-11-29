"""Talks to the AI API (any OpenAI-compatible service). Settings come from .env."""
import json
import re
import requests
from config import Config


class AIError(Exception):
    """Raised with a friendly message that is safe to show to the user."""


SYSTEM = (
    "You are StudyBuddy AI, a friendly study helper for college students. "
    "Use simple, clear English. Be accurate and say when you are not sure."
)


def _call(messages, temperature=0.4):
    if not Config.AI_API_KEY:
        raise AIError("AI key is not set. Add AI_API_KEY in the .env file.")
    url = Config.AI_BASE_URL.rstrip("/") + "/chat/completions"
    try:
        print("AI DEBUG:", Config.AI_MODEL, "| Message characters:", sum(len(str(m.get("content", ""))) for m in messages))
        r = requests.post(
            url,
            headers={"Authorization": f"Bearer {Config.AI_API_KEY}"},
            json={"model": Config.AI_MODEL, "messages": messages, "temperature": temperature},
            timeout=90,
        )
    except requests.RequestException as e:
         print("Gemini connection error:", repr(e))
         raise AIError("Could not reach the AI service. Check terminal for details.")
    if r.status_code == 429:
        raise AIError("The free AI limit is reached. Wait a minute and try again.")
    
    if r.status_code != 200:
       print("Gemini API error details:", r.text[:2000])
       raise AIError(f"AI service error ({r.status_code}). Check terminal for details.")
    try:
        return r.json()["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError, ValueError, TypeError, AttributeError):
        raise AIError("The AI sent an unexpected reply. Please try again.")


def _parse_list(raw):
    raw = re.sub(r"^```(?:json)?|```$", "", raw.strip(), flags=re.MULTILINE).strip()
    start, end = raw.find("["), raw.rfind("]")
    if start == -1 or end == -1:
        raise AIError("The AI did not return valid data. Please try again.")
    try:
        data = json.loads(raw[start:end + 1])
    except ValueError:
        raise AIError("The AI did not return valid data. Please try again.")
    if not isinstance(data, list):
        raise AIError("The AI did not return valid data. Please try again.")
    return data


def summarize(text):
    prompt = (
        "Summarize these study notes in simple English.\n"
        "Use this format:\n"
        "Overview: 3 to 4 short lines.\n"
        "Key points: a bullet list (start each line with '- ').\n"
        "Likely exam questions: 3 questions as a bullet list.\n\n"
        "NOTES:\n" + text
    )
    return _call([{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}])


def make_flashcards(text):
    prompt = (
        "Create 8 flashcards from these notes. Return ONLY a JSON array, no other text. "
        'Format: [{"question": "...", "answer": "..."}]. Keep answers short.\n\nNOTES:\n' + text
    )
    raw = _call([{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}])
    cards = []
    for c in _parse_list(raw):
        if isinstance(c, dict) and c.get("question") and c.get("answer"):
            cards.append({"question": str(c["question"]).strip(), "answer": str(c["answer"]).strip()})
    if not cards:
        raise AIError("The AI did not return valid flashcards. Please try again.")
    return cards


def make_quiz(text):
    prompt = (
        "Create 5 multiple-choice questions from these notes, each with 4 options. "
        "Return ONLY a JSON array, no other text. Format: "
        '[{"question": "...", "options": ["A", "B", "C", "D"], "answer": 0, "explanation": "..."}]. '
        '"answer" is the index (0 to 3) of the correct option.\n\nNOTES:\n' + text
    )
    raw = _call([{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}])
    quiz = []
    for q in _parse_list(raw):
        try:
            options = [str(o) for o in q["options"]]
            answer = int(q["answer"])
            if q.get("question") and len(options) >= 2 and 0 <= answer < len(options):
                quiz.append({
                    "question": str(q["question"]),
                    "options": options,
                    "answer": answer,
                    "explanation": str(q.get("explanation", "")),
                })
        except (KeyError, TypeError, ValueError):
            continue
    if not quiz:
        raise AIError("The AI did not return a valid quiz. Please try again.")
    return quiz


def make_slides(text):
    prompt = (
        "Create a slide deck of 6 to 8 slides from these notes for a college student. "
        "Return ONLY a JSON array, no other text. Format: "
        '[{"title": "...", "bullets": ["...", "..."]}]. '
        "Each slide has a short title (maximum 8 words) and 3 to 5 short bullets (maximum 14 words each). "
        'Cover the main ideas in a logical order and end with a "Key takeaways" slide.\n\nNOTES:\n' + text
    )
    raw = _call([{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}])
    slides = []
    for s in _parse_list(raw):
        if isinstance(s, dict) and s.get("title") and isinstance(s.get("bullets"), list):
            bullets = [str(b).strip() for b in s["bullets"] if str(b).strip()][:6]
            if bullets:
                slides.append({"title": str(s["title"]).strip(), "bullets": bullets})
    if not slides:
        raise AIError("The AI did not return valid slides. Please try again.")
    return slides[:10]


def chat_reply(message, history, note_text=None):
    system = SYSTEM
    if note_text:
        system += "\n\nThe student is studying these notes. Use them when they help:\n" + note_text[:12000]
    messages = [{"role": "system", "content": system}]
    for m in history[-8:]:
        if isinstance(m, dict) and m.get("role") in ("user", "assistant") and isinstance(m.get("content"), str):
            messages.append({"role": m["role"], "content": m["content"][:2000]})
    messages.append({"role": "user", "content": message})
    return _call(messages, temperature=0.5)
