"""Start the app with:  python app.py"""
from flask import Flask, render_template
from config import Config
from database.db import init_db
from routes.admin import admin_bp
from routes.api import api_bp
from routes.auth import auth_bp
from routes.helpers import csrf_token, current_user
from routes.main import main_bp


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(api_bp)
    app.register_blueprint(admin_bp)
    app.jinja_env.globals["csrf_token"] = csrf_token
    app.context_processor(lambda: {"current_user": current_user()})

    @app.errorhandler(404)
    def not_found(error):
        return render_template("error.html", code=404, message="We could not find that page."), 404

    @app.errorhandler(413)
    def too_large(error):
        return render_template("error.html", code=413, message="That file is too large. The limit is 10 MB."), 413

    @app.errorhandler(500)
    def server_error(error):
        return render_template("error.html", code=500, message="Something went wrong on our side. Please try again."), 500

    @app.after_request
    def security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        return response

    return app


app = create_app()

if __name__ == "__main__":
    try:
        init_db()
    except Exception as error:
        print("\nDatabase error:", error)
        print("Check DB_PASSWORD in the .env file and make sure MySQL is running.\n")
        raise SystemExit(1)
    app.run(debug=True)
