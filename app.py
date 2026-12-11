import math
import os
from urllib.parse import urlparse

import psycopg2
from flask import Flask, render_template, request
from werkzeug.security import generate_password_hash

from ml_model import FEATURE_LABELS, predict_flower, train_and_evaluate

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

    matrix = result["confusion_matrix"]
    correct_predictions = sum(matrix[index][index] for index in range(len(matrix)))
    incorrect_predictions = result["test_size"] - correct_predictions
    class_errors = []
    for actual_index, row in enumerate(matrix):
        for predicted_index, amount in enumerate(row):
            if actual_index != predicted_index and amount:
                class_errors.append(
                    f"{amount} наблюдение(я): фактический класс — "
                    f"«{result['class_names'][actual_index]}», модель предсказала "
                    f"«{result['class_names'][predicted_index]}»"
                )

    if result["metrics"]["accuracy"] >= 0.9:
        model_conclusion = (
            "На тестовой выборке модель показала высокое качество классификации. "
            "Полученные значения метрик свидетельствуют о том, что логистическая "
            "регрессия в целом корректно различает три вида ириса."
        )
    elif result["metrics"]["accuracy"] >= 0.75:
        model_conclusion = (
            "Модель показывает удовлетворительное качество, однако часть объектов "
            "классифицируется неверно. Для улучшения результата можно сравнить её "
            "с другими алгоритмами и подобрать параметры."
        )
    else:
        model_conclusion = (
            "Качество модели на тестовой выборке невысокое. Следует проверить данные, "
            "подготовку признаков и сравнить несколько алгоритмов классификации."
        )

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
        correct_predictions=correct_predictions,
        incorrect_predictions=incorrect_predictions,
        class_errors=class_errors,
        model_conclusion=model_conclusion,
        feature_names=FEATURE_LABELS,
        feature_ranges=result["feature_ranges"],
        values=values,
        prediction=prediction,
        error=error,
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
        app.logger.exception("Health check failed: %s", exc)
        return {"status": "error", "database": "unavailable"}, 500


if __name__ == "__main__":
    ensure_users_table()
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)), debug=False)
