import csv
from datetime import datetime
from functools import lru_cache
from pathlib import Path

import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error

DATA_PATH = Path(__file__).resolve().parent / "data" / "monthly_energy.csv"
HOLDOUT_MONTHS = 12
FORECAST_MONTHS = 12


def load_energy_data():
    dates = []
    values = []
    with DATA_PATH.open("r", encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        for row in reader:
            dates.append(datetime.strptime(row["month"], "%Y-%m"))
            value = float(row["consumption_mwh"])
            if not np.isfinite(value):
                raise ValueError("В наборе данных обнаружено некорректное значение.")
            values.append(value)

    if len(values) <= HOLDOUT_MONTHS:
        raise ValueError("Для обучения модели недостаточно исторических данных.")

    for previous, current in zip(dates, dates[1:]):
        expected_year = previous.year + (1 if previous.month == 12 else 0)
        expected_month = 1 if previous.month == 12 else previous.month + 1
        if current.year != expected_year or current.month != expected_month:
            raise ValueError("Временной ряд должен содержать последовательные месяцы.")

    return dates, np.asarray(values, dtype=float)


def build_features(time_index, months):
    time_index = np.asarray(time_index, dtype=float)
    months = np.asarray(months, dtype=float)
    angle = 2 * np.pi * (months - 1) / 12
    return np.column_stack(
        [
            time_index,
            np.sin(angle),
            np.cos(angle),
            np.sin(2 * angle),
            np.cos(2 * angle),
        ]
    )


def next_month(date_value, offset):
    absolute_month = date_value.year * 12 + date_value.month - 1 + offset
    year, month_index = divmod(absolute_month, 12)
    return datetime(year, month_index + 1, 1)


def build_chart_svg(dates, values, split_index, test_predictions, future_dates, future_predictions):
    actual_values = np.asarray(values, dtype=float)
    all_values = np.concatenate(
        [actual_values, np.asarray(test_predictions), np.asarray(future_predictions)]
    )
    low = float(all_values.min()) - 45
    high = float(all_values.max()) + 45
    left = 72
    top = 24
    width = 790
    height = 300
    total_points = len(actual_values) + len(future_predictions)

    def point(index, value):
        x = left + width * index / (total_points - 1)
        y = top + height * (high - float(value)) / (high - low)
        return x, y

    def polyline(points):
        return " ".join(f"{x:.1f},{y:.1f}" for x, y in points)

    actual_points = [point(index, value) for index, value in enumerate(actual_values)]
    test_points = [point(split_index + index, value) for index, value in enumerate(test_predictions)]
    forecast_points = [point(len(actual_values) - 1, actual_values[-1])]
    forecast_points.extend(
        point(len(actual_values) + index, value)
        for index, value in enumerate(future_predictions)
    )

    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="900" height="390" viewBox="0 0 900 390" role="img" aria-label="График фактического потребления и прогноза">',
        '<rect width="900" height="390" rx="12" fill="#ffffff"/>',
    ]

    for tick in range(5):
        value = low + (high - low) * tick / 4
        y = top + height * (high - value) / (high - low)
        parts.append(f'<line x1="{left}" y1="{y:.1f}" x2="{left + width}" y2="{y:.1f}" stroke="#e7edf3"/>')
        parts.append(f'<text x="{left - 12}" y="{y + 4:.1f}" text-anchor="end" font-size="12" fill="#68778a">{value:.0f}</text>')

    year_ticks = [0, 24, 48, 72, 96, 120]
    for index in year_ticks:
        x, _ = point(index, low)
        year = dates[0].year + index // 12
        parts.append(f'<line x1="{x:.1f}" y1="{top}" x2="{x:.1f}" y2="{top + height}" stroke="#f0f3f6"/>')
        parts.append(f'<text x="{x:.1f}" y="{top + height + 24}" text-anchor="middle" font-size="12" fill="#68778a">{year}</text>')

    forecast_start_x, _ = point(len(actual_values) - 1, low)
    parts.append(f'<line x1="{forecast_start_x:.1f}" y1="{top}" x2="{forecast_start_x:.1f}" y2="{top + height}" stroke="#aebdcd" stroke-dasharray="5 5"/>')
    parts.append(f'<polyline points="{polyline(actual_points)}" fill="none" stroke="#315f91" stroke-width="2.8" stroke-linejoin="round" stroke-linecap="round"/>')
    parts.append(f'<polyline points="{polyline(test_points)}" fill="none" stroke="#d18a28" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"/>')
    parts.append(f'<polyline points="{polyline(forecast_points)}" fill="none" stroke="#25845c" stroke-width="3" stroke-dasharray="8 5" stroke-linejoin="round" stroke-linecap="round"/>')
    parts.append('<text x="72" y="370" font-size="12" fill="#68778a">Месяц</text>')
    parts.append('<text x="450" y="18" text-anchor="middle" font-size="13" font-weight="600" fill="#34465a">Электропотребление, МВт·ч</text>')
    parts.append('<line x1="270" y1="355" x2="295" y2="355" stroke="#315f91" stroke-width="3"/><text x="301" y="359" font-size="12" fill="#46576a">Факт</text>')
    parts.append('<line x1="375" y1="355" x2="400" y2="355" stroke="#d18a28" stroke-width="3"/><text x="406" y="359" font-size="12" fill="#46576a">Тестовый прогноз</text>')
    parts.append('<line x1="600" y1="355" x2="625" y2="355" stroke="#25845c" stroke-width="3" stroke-dasharray="6 4"/><text x="631" y="359" font-size="12" fill="#46576a">Будущее</text>')
    parts.append('</svg>')
    return "".join(parts)


@lru_cache(maxsize=1)
def forecast_and_evaluate():
    dates, values = load_energy_data()
    count = len(values)
    split_index = count - HOLDOUT_MONTHS
    time_index = np.arange(count)
    months = np.asarray([date_value.month for date_value in dates])
    features = build_features(time_index, months)

    validation_model = LinearRegression()
    validation_model.fit(features[:split_index], values[:split_index])
    test_predictions = validation_model.predict(features[split_index:])
    actual_test = values[split_index:]

    mae = float(mean_absolute_error(actual_test, test_predictions))
    rmse = float(np.sqrt(mean_squared_error(actual_test, test_predictions)))

    final_model = LinearRegression()
    final_model.fit(features, values)

    future_dates = [next_month(dates[-1], offset) for offset in range(1, FORECAST_MONTHS + 1)]
    future_time = np.arange(count, count + FORECAST_MONTHS)
    future_months = np.asarray([date_value.month for date_value in future_dates])
    future_features = build_features(future_time, future_months)
    future_predictions = final_model.predict(future_features)

    test_rows = [
        {
            "month": date_value.strftime("%m.%Y"),
            "actual": float(actual),
            "predicted": float(predicted),
            "error": float(abs(actual - predicted)),
        }
        for date_value, actual, predicted in zip(dates[split_index:], actual_test, test_predictions)
    ]
    future_rows = [
        {"month": date_value.strftime("%m.%Y"), "predicted": float(predicted)}
        for date_value, predicted in zip(future_dates, future_predictions)
    ]

    return {
        "dataset_size": count,
        "train_size": split_index,
        "test_size": count - split_index,
        "date_start": dates[0].strftime("%m.%Y"),
        "date_end": dates[-1].strftime("%m.%Y"),
        "test_start": dates[split_index].strftime("%m.%Y"),
        "test_end": dates[-1].strftime("%m.%Y"),
        "mae": mae,
        "rmse": rmse,
        "test_rows": test_rows,
        "future_rows": future_rows,
        "intercept": float(final_model.intercept_),
        "coefficients": [float(value) for value in final_model.coef_],
        "parameter_rows": [
            {"name": "Свободный коэффициент", "value": float(final_model.intercept_)},
            {"name": "Номер месяца в ряду", "value": float(final_model.coef_[0])},
            {"name": "sin(месяц)", "value": float(final_model.coef_[1])},
            {"name": "cos(месяц)", "value": float(final_model.coef_[2])},
            {"name": "sin(2 × месяц)", "value": float(final_model.coef_[3])},
            {"name": "cos(2 × месяц)", "value": float(final_model.coef_[4])},
        ],
        "chart_svg": build_chart_svg(
            dates,
            values,
            split_index,
            test_predictions,
            future_dates,
            future_predictions,
        ),
    }


def get_forecast_cache_info():
    info = forecast_and_evaluate.cache_info()
    return {"hits": info.hits, "misses": info.misses, "currsize": info.currsize, "maxsize": info.maxsize}


if __name__ == "__main__":
    result = forecast_and_evaluate()
    print(f"MAE: {result['mae']:.2f}")
    print(f"RMSE: {result['rmse']:.2f}")
    print(f"Train: {result['train_size']}, test: {result['test_size']}")
    for row in result["future_rows"]:
        print(f"{row['month']}: {row['predicted']:.2f} MWh")
