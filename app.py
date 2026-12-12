import math
import os
import psycopg2
from flask import Flask, render_template, request
from werkzeug.security import generate_password_hash

from ml_model import FEATURE_LABELS, predict_flower, train_and_evaluate
from nlp_service import NLPServiceError, analyze_text
from agile_data import SPRINTS, TEAM_ROLES, STATUS_LABELS

app = Flask(__name__)


def get_database_url():
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise RuntimeError("DATABASE_URL is not configured")
    return url


def get_connection():
    return psycopg2.connect(get_database_url())


def ensure_users_table():
    with get_connection() as conn:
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
        conn.commit()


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
                with get_connection() as conn:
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
                    conn.commit()
                message = f"Регистрация выполнена. Ваш ID: {user_id}."
            except psycopg2.errors.UniqueViolation:
                error = "Пользователь с таким email уже зарегистрирован."
            except Exception as exc:
                app.logger.exception("Database error: %s", exc)
                error = "Не удалось сохранить данные в базе. Проверьте подключение к PostgreSQL."

    return render_template("register.html", message=message, error=error)


@app.route("/admin")
def admin():
    """Simple admin page showing registered users (without password hashes)."""
    try:
        ensure_users_table()
        with get_connection() as conn:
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
        return render_template("admin.html", users=[], error="Не удалось получить данные из базы данных."), 500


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
    """Project board for the two educational Agile sprints."""
    return render_template(
        "agile.html",
        sprints=SPRINTS,
        team_roles=TEAM_ROLES,
        status_labels=STATUS_LABELS,
    )


@app.route("/health")
def health():
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
                cur.fetchone()
        return {"status": "ok", "database": "connected"}
    except Exception as exc:
        app.logger.warning("Health check: PostgreSQL is unavailable: %s", exc)
        return {"status": "ok", "database": "unavailable"}, 200


if __name__ == "__main__":
    ensure_users_table()
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)), debug=False)
