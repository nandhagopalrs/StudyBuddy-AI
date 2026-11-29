"""Student sign up, log in and log out."""
import time
from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash
from database.db import execute, query
from routes.helpers import check_csrf

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        check_csrf()
        name = request.form.get("name", "").strip()[:100]
        email = request.form.get("email", "").strip().lower()[:190]
        password = request.form.get("password", "")
        if not name or "@" not in email or "." not in email.split("@")[-1]:
            flash("Enter your name and a valid email.", "error")
        elif len(password) < 8:
            flash("Password must be at least 8 characters.", "error")
        elif query("SELECT id FROM users WHERE email = %s", (email,), one=True):
            flash("This email is already registered. Please log in.", "error")
        else:
            user_id = execute(
                "INSERT INTO users (name, email, password_hash) VALUES (%s, %s, %s)",
                (name, email, generate_password_hash(password)),
            )
            session.clear()
            session["user_id"] = user_id
            flash("Welcome to StudyBuddy!", "ok")
            return redirect(url_for("main.my_notes"))
    return render_template("register.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        check_csrf()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = query("SELECT id, password_hash, is_blocked FROM users WHERE email = %s", (email,), one=True)
        if user and check_password_hash(user["password_hash"], password):
            if user["is_blocked"]:
                flash("This account has been blocked. Contact the site owner.", "error")
            else:
                session.clear()
                session["user_id"] = user["id"]
                return redirect(url_for("main.my_notes"))
        else:
            time.sleep(1)  # slows down password guessing
            flash("Wrong email or password.", "error")
    return render_template("login.html")


@auth_bp.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("main.home"))
