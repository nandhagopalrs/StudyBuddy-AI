"""Builds the numbers shown on a student's Study page."""
from datetime import timedelta
from database.db import query


def build_progress(user_id):
    today = query("SELECT CURDATE() AS d", one=True)["d"]

    totals = query(
        "SELECT COALESCE(SUM(minutes), 0) AS minutes, COUNT(*) AS sessions FROM study_sessions WHERE user_id = %s",
        (user_id,), one=True,
    )

    # Minutes studied on each of the last 7 days
    rows = query(
        "SELECT DATE(created_at) AS d, SUM(minutes) AS m FROM study_sessions "
        "WHERE user_id = %s AND created_at >= CURDATE() - INTERVAL 6 DAY GROUP BY DATE(created_at)",
        (user_id,),
    )
    per_day = {r["d"]: int(r["m"]) for r in rows}
    days = [today - timedelta(days=i) for i in range(6, -1, -1)]
    biggest = max([per_day.get(d, 0) for d in days] + [1])
    week = [
        {"label": d.strftime("%a"), "minutes": per_day.get(d, 0), "pct": round(per_day.get(d, 0) / biggest * 100)}
        for d in days
    ]

    # Streak: how many days in a row (ending today or yesterday) the student studied
    studied = {r["d"] for r in query("SELECT DISTINCT DATE(created_at) AS d FROM study_sessions WHERE user_id = %s", (user_id,))}
    day = today if today in studied else today - timedelta(days=1)
    streak = 0
    while day in studied:
        streak += 1
        day -= timedelta(days=1)

    quiz = query(
        "SELECT COALESCE(ROUND(AVG(score / total * 100)), 0) AS avg_pct, COUNT(*) AS n FROM quiz_attempts WHERE user_id = %s",
        (user_id,), one=True,
    )
    recent = query(
        "SELECT a.score, a.total, a.created_at, n.title FROM quiz_attempts a "
        "LEFT JOIN notes n ON n.id = a.note_id WHERE a.user_id = %s ORDER BY a.id DESC LIMIT 8",
        (user_id,),
    )
    notes = query("SELECT COUNT(*) AS n FROM notes WHERE user_id = %s", (user_id,), one=True)["n"]

    return {
        "total_minutes": int(totals["minutes"]),
        "sessions": totals["sessions"],
        "streak": streak,
        "week": week,
        "avg_quiz": int(quiz["avg_pct"]),
        "quiz_count": quiz["n"],
        "recent_quizzes": recent,
        "notes": notes,
    }
