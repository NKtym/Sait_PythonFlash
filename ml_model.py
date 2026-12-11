"""Обучение и оценка модели классификации набора Iris."""

from functools import lru_cache

from sklearn.datasets import load_iris
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

FEATURE_LABELS = [
    "Длина чашелистика (см)",
    "Ширина чашелистика (см)",
    "Длина лепестка (см)",
    "Ширина лепестка (см)",
]


@lru_cache(maxsize=1)
def train_and_evaluate():
    """Загружает данные, обучает модель и один раз вычисляет метрики."""
    dataset = load_iris()
    X = dataset.data
    y = dataset.target

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.2,
        random_state=42,
        stratify=y,
    )

    model = Pipeline(
        [
            ("scaler", StandardScaler()),
            ("classifier", LogisticRegression(max_iter=1000, random_state=42)),
        ]
    )
    model.fit(X_train, y_train)
    predictions = model.predict(X_test)

    metrics = {
        "accuracy": accuracy_score(y_test, predictions),
        "precision": precision_score(y_test, predictions, average="weighted"),
        "recall": recall_score(y_test, predictions, average="weighted"),
        "f1": f1_score(y_test, predictions, average="weighted"),
    }

    return {
        "model": model,
        "metrics": metrics,
        "confusion_matrix": confusion_matrix(y_test, predictions).tolist(),
        "classification_report": classification_report(
            y_test,
            predictions,
            target_names=dataset.target_names,
            output_dict=True,
            zero_division=0,
        ),
        "class_names": [str(name) for name in dataset.target_names],
        "class_counts": [int((y == class_id).sum()) for class_id in range(len(dataset.target_names))],
        "dataset_size": int(len(X)),
        "train_size": int(len(X_train)),
        "test_size": int(len(X_test)),
        "feature_names": FEATURE_LABELS,
        "feature_ranges": [
            (float(X[:, index].min()), float(X[:, index].max()))
            for index in range(X.shape[1])
        ],
    }


def predict_flower(features):
    """Возвращает предсказанный класс и вероятности для четырёх признаков."""
    result = train_and_evaluate()
    model = result["model"]
    prediction = int(model.predict([features])[0])
    probabilities = model.predict_proba([features])[0]

    return {
        "class_name": result["class_names"][prediction],
        "confidence": float(probabilities[prediction]),
        "probabilities": [
            {
                "class_name": class_name,
                "value": float(probability),
            }
            for class_name, probability in zip(result["class_names"], probabilities)
        ],
    }


if __name__ == "__main__":
    result = train_and_evaluate()
    print("Набор данных: Iris")
    print(f"Всего объектов: {result['dataset_size']}")
    print(f"Обучающая выборка: {result['train_size']}")
    print(f"Тестовая выборка: {result['test_size']}")
    print("Метрики качества:")
    for name, value in result["metrics"].items():
        print(f"{name}: {value:.4f}")
    print("Матрица ошибок:")
    for row in result["confusion_matrix"]:
        print(row)
