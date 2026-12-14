import math
import os
from contextlib import contextmanager
from functools import lru_cache

import psycopg2
from flask import Flask, render_template, request
from werkzeug.security import generate_password_hash

from agile_data import SPRINTS, STATUS_LABELS, TEAM_ROLES
from ml_model import FEATURE_LABELS, get_model_cache_info, predict_flower, train_and_evaluate
from nlp_service import NLPServiceError, analyze_text, get_analysis_cache_info
from forecast_model import forecast_and_evaluate
from dss_model import DSS_DEFAULTS, calculate_dss
from project_plan import PROJECT_TITLE, PROJECT_START, PROJECT_END, PROJECT_TASKS, PROJECT_RESOURCES, PROJECT_CHANGES, STATUS_LABELS as PLAN_STATUS_LABELS, calculate_project_summary

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 64 * 1024


def get_database_url():
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise RuntimeError("DATABASE_URL is not configured")
    return url


def get_connection():
    return psycopg2.connect(get_database_url())


@contextmanager
def database_connection():
    connection = get_connection()
    try:
        with connection:
            yield connection
    finally:
        connection.close()


@lru_cache(maxsize=1)
def ensure_users_table():
    with database_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id SERIAL PRIMARY KEY,
                    name VARCHAR(100) NOT NULL,
                    email VARCHAR(255) UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            )


@app.after_request
def add_security_headers(response):
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "same-origin")
    return response


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    message = None
    error = None

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not name or not email or not password:
            error = "Заполните все поля."
        elif len(password) < 6:
            error = "Пароль должен содержать минимум 6 символов."
        else:
            try:
                ensure_users_table()
                with database_connection() as conn:
                    with conn.cursor() as cur:
                        cur.execute(
                            """
                            INSERT INTO users (name, email, password_hash)
                            VALUES (%s, %s, %s)
                            RETURNING id
                            """,
                            (name, email, generate_password_hash(password)),
                        )
                        user_id = cur.fetchone()[0]
                message = f"Регистрация выполнена. Ваш ID: {user_id}."
            except psycopg2.errors.UniqueViolation:
                error = "Пользователь с таким email уже зарегистрирован."
            except Exception as exc:
                app.logger.exception("Database error: %s", exc)
                error = "Не удалось сохранить данные в базе. Проверьте подключение к PostgreSQL."

    return render_template("register.html", message=message, error=error)


@app.route("/admin")
def admin():
    try:
        ensure_users_table()
        with database_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT id, name, email, created_at
                    FROM users
                    ORDER BY id DESC
                    """
                )
                users = cur.fetchall()
        return render_template("admin.html", users=users)
    except Exception as exc:
        app.logger.exception("Admin page database error: %s", exc)
        return render_template(
            "admin.html",
            users=[],
            error="Не удалось получить данные из базы данных.",
        ), 500


@app.route("/classifier", methods=["GET", "POST"])
def classifier():
    result = train_and_evaluate()
    error = None
    prediction = None
    values = [5.1, 3.5, 1.4, 0.2]

    if request.method == "POST":
        try:
            values = [
                float(request.form.get(f"feature_{index}", "").replace(",", "."))
                for index in range(4)
            ]
            if any(not math.isfinite(value) or value <= 0 or value > 10 for value in values):
                raise ValueError("Значения должны находиться в диапазоне от 0 до 10.")
            prediction = predict_flower(values)
        except (TypeError, ValueError):
            error = "Введите четыре числовых значения в диапазоне от 0 до 10."
            values = [5.1, 3.5, 1.4, 0.2]

    return render_template(
        "classifier.html",
        metrics=result["metrics"],
        confusion_matrix=result["confusion_matrix"],
        class_names=result["class_names"],
        class_report=result["classification_report"],
        class_counts=result["class_counts"],
        dataset_size=result["dataset_size"],
        train_size=result["train_size"],
        test_size=result["test_size"],
        feature_names=FEATURE_LABELS,
        feature_ranges=result["feature_ranges"],
        values=values,
        prediction=prediction,
        error=error,
    )


@app.route("/nlp", methods=["GET", "POST"])
def nlp():
    text = ""
    language = "ru"
    result = None
    error = None

    if request.method == "POST":
        text = request.form.get("text", "").strip()
        language = request.form.get("language", "ru")
        if not text:
            error = "Введите текст для анализа."
        elif len(text) > 5000:
            error = "Текст не должен превышать 5000 символов."
        elif language not in {"ru", "en"}:
            error = "Выберите русский или английский язык."
        else:
            try:
                result = analyze_text(text, language)
            except NLPServiceError as exc:
                error = str(exc)

    return render_template(
        "nlp.html",
        text=text,
        language=language,
        result=result,
        error=error,
    )


@app.route("/agile")
def agile():
    return render_template(
        "agile.html",
        sprints=SPRINTS,
        team_roles=TEAM_ROLES,
        status_labels=STATUS_LABELS,
    )


@app.route("/modernization")
def modernization():
    return render_template(
        "modernization.html",
        nlp_cache=get_analysis_cache_info(),
        model_cache=get_model_cache_info(),
    )


@app.route("/forecast")
def forecast():
    result = forecast_and_evaluate()
    return render_template("forecast.html", result=result)


@app.route("/dss", methods=["GET", "POST"])
def dss():
    values = dict(DSS_DEFAULTS)
    error = None
    if request.method == "POST":
        values = {key: request.form.get(key, "") for key in DSS_DEFAULTS}
    try:
        result = calculate_dss(values)
        values = result["inputs"]
    except ValueError as exc:
        error = str(exc)
        result = calculate_dss(DSS_DEFAULTS)
    return render_template("dss.html", values=values, result=result, error=error)


@app.route("/planning")
def planning():
    summary = calculate_project_summary()
    return render_template(
        "planning.html",
        project_title=PROJECT_TITLE,
        project_start=PROJECT_START,
        project_end=PROJECT_END,
        tasks=PROJECT_TASKS,
        resources=PROJECT_RESOURCES,
        changes=PROJECT_CHANGES,
        summary=summary,
        status_labels=PLAN_STATUS_LABELS,
    )


@app.route("/health")
def health():
    try:
        with database_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
                cur.fetchone()
        return {"status": "ok", "database": "connected"}
    except Exception as exc:
        app.logger.warning("Health check: PostgreSQL is unavailable: %s", exc)
        return {"status": "ok", "database": "unavailable"}, 200


@app.errorhandler(413)
def request_too_large(error):
    return "Размер запроса превышает допустимый предел.", 413


if __name__ == "__main__":
    ensure_users_table()
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)), debug=False)
