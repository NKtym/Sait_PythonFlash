import math
import random

DSS_DEFAULTS = {
    "avg_daily_demand": 24.0,
    "daily_demand_std": 5.0,
    "lead_time_days": 7,
    "current_stock": 185,
    "on_order_units": 0,
    "service_level": 95,
    "order_cost": 450.0,
    "annual_holding_cost": 60.0,
    "horizon_days": 90,
}

SERVICE_Z = {
    90: 1.282,
    95: 1.645,
    97: 1.881,
    99: 2.326,
}


def _number(values, name, label, minimum, maximum, integer=False):
    raw = values.get(name, DSS_DEFAULTS[name])
    try:
        value = float(str(raw).replace(",", "."))
    except (TypeError, ValueError):
        raise ValueError(f"Поле «{label}» должно содержать число.")
    if not math.isfinite(value) or value < minimum or value > maximum:
        raise ValueError(f"Поле «{label}» должно быть в диапазоне от {minimum:g} до {maximum:g}.")
    if integer:
        if not value.is_integer():
            raise ValueError(f"Поле «{label}» должно быть целым числом.")
        return int(value)
    return value


def normalize_inputs(values):
    normalized = {
        "avg_daily_demand": _number(values, "avg_daily_demand", "Средний спрос за день", 0.01, 100000),
        "daily_demand_std": _number(values, "daily_demand_std", "Отклонение спроса", 0, 100000),
        "lead_time_days": _number(values, "lead_time_days", "Срок поставки", 1, 365, True),
        "current_stock": _number(values, "current_stock", "Текущий запас", 0, 10000000, True),
        "on_order_units": _number(values, "on_order_units", "Товар в пути", 0, 10000000, True),
        "service_level": _number(values, "service_level", "Уровень обслуживания", 90, 99, True),
        "order_cost": _number(values, "order_cost", "Стоимость оформления заказа", 0.01, 1000000000),
        "annual_holding_cost": _number(values, "annual_holding_cost", "Годовые затраты хранения единицы", 0.01, 1000000000),
        "horizon_days": _number(values, "horizon_days", "Период моделирования", 30, 180, True),
    }
    if normalized["daily_demand_std"] > normalized["avg_daily_demand"] * 5:
        raise ValueError("Отклонение спроса не должно превышать средний спрос более чем в пять раз.")
    if normalized["service_level"] not in SERVICE_Z:
        raise ValueError("Выберите уровень обслуживания 90, 95, 97 или 99 процентов.")
    return normalized


def build_inventory_chart(stock_history, reorder_point, order_days, arrival_days):
    width = 900
    height = 390
    left = 78
    top = 32
    plot_width = 770
    plot_height = 270
    maximum = max(max(stock_history, default=0), reorder_point, 1) * 1.18
    count = len(stock_history)

    def point(index, value):
        x = left + plot_width * index / max(count - 1, 1)
        y = top + plot_height * (maximum - value) / maximum
        return x, y

    points = [point(index, value) for index, value in enumerate(stock_history)]
    line = " ".join(f"{x:.1f},{y:.1f}" for x, y in points)
    threshold_y = point(0, reorder_point)[1]
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="900" height="390" viewBox="0 0 900 390" role="img" aria-label="Результат моделирования складского запаса">',
        '<rect width="900" height="390" rx="12" fill="#ffffff"/>',
    ]

    for tick in range(5):
        value = maximum * tick / 4
        y = point(0, value)[1]
        parts.append(f'<line x1="{left}" y1="{y:.1f}" x2="{left + plot_width}" y2="{y:.1f}" stroke="#e7edf3"/>')
        parts.append(f'<text x="{left - 12}" y="{y + 4:.1f}" text-anchor="end" font-size="12" fill="#68778a">{value:.0f}</text>')

    for day in range(0, count, 15):
        x, _ = point(day, 0)
        parts.append(f'<line x1="{x:.1f}" y1="{top}" x2="{x:.1f}" y2="{top + plot_height}" stroke="#f0f3f6"/>')
        parts.append(f'<text x="{x:.1f}" y="{top + plot_height + 22}" text-anchor="middle" font-size="12" fill="#68778a">{day + 1}</text>')

    parts.append(f'<line x1="{left}" y1="{threshold_y:.1f}" x2="{left + plot_width}" y2="{threshold_y:.1f}" stroke="#c27a2c" stroke-width="2" stroke-dasharray="7 5"/>')
    parts.append(f'<polyline points="{line}" fill="none" stroke="#315f91" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"/>')

    for day in arrival_days:
        if 1 <= day <= count:
            x, _ = point(day - 1, 0)
            parts.append(f'<line x1="{x:.1f}" y1="{top}" x2="{x:.1f}" y2="{top + plot_height}" stroke="#2c8a61" stroke-dasharray="3 5" opacity="0.7"/>')

    for day in order_days:
        if 1 <= day <= count:
            x, y = point(day - 1, stock_history[day - 1])
            parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.5" fill="#c27a2c" stroke="#ffffff" stroke-width="1.5"/>')

    parts.extend([
        '<text x="450" y="18" text-anchor="middle" font-size="14" font-weight="600" fill="#34465a">Изменение складского остатка по дням</text>',
        '<text x="78" y="355" font-size="12" fill="#68778a">День моделирования</text>',
        '<line x1="340" y1="350" x2="365" y2="350" stroke="#315f91" stroke-width="3"/><text x="371" y="354" font-size="12" fill="#46576a">Остаток</text>',
        '<line x1="455" y1="350" x2="480" y2="350" stroke="#c27a2c" stroke-width="2" stroke-dasharray="7 5"/><text x="486" y="354" font-size="12" fill="#46576a">Точка заказа</text>',
        '<line x1="610" y1="350" x2="635" y2="350" stroke="#2c8a61" stroke-width="2" stroke-dasharray="3 5"/><text x="641" y="354" font-size="12" fill="#46576a">Поступление</text>',
        '</svg>',
    ])
    return "".join(parts)


def simulate_inventory(inputs, reorder_point, eoq, safety_stock):
    rng = random.Random(37)
    average_demand = inputs["avg_daily_demand"]
    demand_std = inputs["daily_demand_std"]
    lead_time = inputs["lead_time_days"]
    horizon = inputs["horizon_days"]
    target_level = reorder_point + eoq
    stock = float(inputs["current_stock"])
    pipeline = {}
    if inputs["on_order_units"] > 0:
        pipeline[lead_time] = float(inputs["on_order_units"])

    order_records = []
    stock_history = []
    demand_history = []
    order_days = []
    arrival_days = []
    total_demand = 0.0
    fulfilled_demand = 0.0
    unmet_demand = 0.0
    stockout_days = 0

    initial_position = stock + sum(pipeline.values())
    if initial_position <= reorder_point:
        quantity = max(0, math.ceil(target_level - initial_position))
        if quantity > 0:
            arrival_day = lead_time
            pipeline[arrival_day] = pipeline.get(arrival_day, 0.0) + quantity
            order_records.append({"order_day": 0, "arrival_day": arrival_day, "quantity": quantity, "initial": True})
            order_days.append(1)
            arrival_days.append(arrival_day)

    for day in range(1, horizon + 1):
        stock += pipeline.pop(day, 0.0)
        if demand_std > 0:
            demand = max(0.0, rng.gauss(average_demand, demand_std))
        else:
            demand = average_demand
        total_demand += demand
        fulfilled = min(stock, demand)
        shortage = demand - fulfilled
        stock -= fulfilled
        fulfilled_demand += fulfilled
        unmet_demand += shortage
        if shortage > 0.000001:
            stockout_days += 1

        position = stock + sum(quantity for arrival, quantity in pipeline.items() if arrival > day)
        if position <= reorder_point:
            quantity = max(0, math.ceil(target_level - position))
            if quantity > 0:
                arrival_day = day + lead_time
                pipeline[arrival_day] = pipeline.get(arrival_day, 0.0) + quantity
                order_records.append({"order_day": day, "arrival_day": arrival_day, "quantity": quantity, "initial": False})
                order_days.append(day)
                arrival_days.append(arrival_day)

        stock_history.append(round(stock, 2))
        demand_history.append(round(demand, 2))

    average_stock = sum(stock_history) / len(stock_history) if stock_history else 0.0
    service_actual = fulfilled_demand / total_demand * 100 if total_demand else 100.0
    return {
        "stock_history": stock_history,
        "demand_history": demand_history,
        "order_records": order_records,
        "order_days": order_days,
        "arrival_days": arrival_days,
        "total_demand": total_demand,
        "fulfilled_demand": fulfilled_demand,
        "unmet_demand": unmet_demand,
        "stockout_days": stockout_days,
        "average_stock": average_stock,
        "ending_stock": stock_history[-1] if stock_history else stock,
        "service_actual": service_actual,
        "order_count": len(order_records),
        "target_level": target_level,
        "chart_svg": build_inventory_chart(stock_history, reorder_point, order_days, arrival_days),
    }


def calculate_dss(values):
    inputs = normalize_inputs(values)
    annual_demand = inputs["avg_daily_demand"] * 365
    z_value = SERVICE_Z[inputs["service_level"]]
    eoq = math.sqrt((2 * annual_demand * inputs["order_cost"]) / inputs["annual_holding_cost"])
    safety_stock = z_value * inputs["daily_demand_std"] * math.sqrt(inputs["lead_time_days"])
    reorder_point = inputs["avg_daily_demand"] * inputs["lead_time_days"] + safety_stock
    inventory_position = inputs["current_stock"] + inputs["on_order_units"]
    order_now = inventory_position <= reorder_point
    order_quantity = max(0, math.ceil(reorder_point + eoq - inventory_position)) if order_now else 0
    days_coverage = inventory_position / inputs["avg_daily_demand"]

    ordering_cost = annual_demand / eoq * inputs["order_cost"]
    cycle_holding_cost = eoq / 2 * inputs["annual_holding_cost"]
    safety_holding_cost = safety_stock * inputs["annual_holding_cost"]
    annual_relevant_cost = ordering_cost + cycle_holding_cost + safety_holding_cost

    if order_now:
        decision = f"Рекомендуется разместить заказ на {order_quantity} ед. Сейчас позиция запаса {inventory_position:.0f} ед. находится на уровне точки заказа или ниже."
        risk_label = "Требуется заказ"
        risk_class = "danger"
    elif inventory_position <= reorder_point * 1.25:
        decision = f"Немедленный заказ пока не требуется. Запас приближается к точке заказа {reorder_point:.1f} ед. Проверьте остаток в ближайшие дни."
        risk_label = "Нужно наблюдение"
        risk_class = "warning"
    else:
        decision = f"Текущего запаса достаточно. Повторный заказ рекомендуется при достижении позиции запаса {reorder_point:.1f} ед."
        risk_label = "Запас достаточный"
        risk_class = "success"

    simulation = simulate_inventory(inputs, reorder_point, eoq, safety_stock)
    order_rows = [
        {
            "order_day": "До начала моделирования" if row["order_day"] == 0 else str(row["order_day"]),
            "arrival_day": str(row["arrival_day"]),
            "quantity": row["quantity"],
        }
        for row in simulation["order_records"]
    ]

    return {
        "inputs": inputs,
        "annual_demand": annual_demand,
        "z_value": z_value,
        "eoq": eoq,
        "safety_stock": safety_stock,
        "reorder_point": reorder_point,
        "inventory_position": inventory_position,
        "order_now": order_now,
        "order_quantity": order_quantity,
        "days_coverage": days_coverage,
        "ordering_cost": ordering_cost,
        "cycle_holding_cost": cycle_holding_cost,
        "safety_holding_cost": safety_holding_cost,
        "annual_relevant_cost": annual_relevant_cost,
        "decision": decision,
        "risk_label": risk_label,
        "risk_class": risk_class,
        "order_rows": order_rows,
        "simulation": simulation,
    }


if __name__ == "__main__":
    result = calculate_dss(DSS_DEFAULTS)
    print(f"EOQ: {result['eoq']:.2f}")
    print(f"Safety stock: {result['safety_stock']:.2f}")
    print(f"Reorder point: {result['reorder_point']:.2f}")
    print(result["decision"])
    print(f"Orders: {result['simulation']['order_count']}")
    print(f"Stockout days: {result['simulation']['stockout_days']}")
