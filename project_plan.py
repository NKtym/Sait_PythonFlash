from datetime import date, datetime, timedelta

PROJECT_TITLE = "Разработка комплексного учебного веб-приложения"
PROJECT_START = "2026-11-02"
PROJECT_END = "2027-01-05"

PROJECT_RESOURCES = [
    {"name": "Руководитель проекта", "capacity": 0.5, "role": "Планирование, требования и контроль"},
    {"name": "Backend-разработчик", "capacity": 1.0, "role": "Flask, PostgreSQL, API и интеграция"},
    {"name": "Аналитик данных", "capacity": 0.75, "role": "Машинное обучение, прогноз и DSS"},
    {"name": "Тестировщик", "capacity": 0.75, "role": "Проверки, регрессия и приёмка"},
    {"name": "DevOps-инженер", "capacity": 0.25, "role": "Render, конфигурация и развёртывание"},
]

PROJECT_TASKS = [
    {"id": 1, "title": "Сбор требований и определение состава проекта", "start": "2026-11-02", "end": "2026-11-04", "owner": "Руководитель проекта", "status": "done", "progress": 100, "effort": 12, "predecessor": "Нет", "milestone": False},
    {"id": 2, "title": "Проектирование архитектуры и выбор платформы", "start": "2026-11-05", "end": "2026-11-06", "owner": "Backend-разработчик", "status": "done", "progress": 100, "effort": 12, "predecessor": "1", "milestone": False},
    {"id": 3, "title": "Создание Flask-приложения и размещение на Render", "start": "2026-11-09", "end": "2026-11-13", "owner": "Backend-разработчик", "status": "done", "progress": 100, "effort": 32, "predecessor": "2", "milestone": False},
    {"id": 4, "title": "Регистрация, PostgreSQL и административная страница", "start": "2026-11-16", "end": "2026-11-20", "owner": "Backend-разработчик", "status": "done", "progress": 100, "effort": 32, "predecessor": "3", "milestone": False},
    {"id": 5, "title": "Классификатор Iris и оценка качества модели", "start": "2026-11-23", "end": "2026-11-27", "owner": "Аналитик данных", "status": "done", "progress": 100, "effort": 30, "predecessor": "4", "milestone": False},
    {"id": 6, "title": "Интеграция NLP через OpenRouter", "start": "2026-11-30", "end": "2026-12-04", "owner": "Backend-разработчик", "status": "done", "progress": 100, "effort": 28, "predecessor": "5", "milestone": False},
    {"id": 7, "title": "Agile-доска и модернизация приложения", "start": "2026-12-07", "end": "2026-12-11", "owner": "Руководитель проекта", "status": "done", "progress": 100, "effort": 20, "predecessor": "6", "milestone": False},
    {"id": 8, "title": "Модель прогнозирования и система DSS", "start": "2026-12-10", "end": "2026-12-14", "owner": "Аналитик данных", "status": "done", "progress": 100, "effort": 30, "predecessor": "7", "milestone": False},
    {"id": 9, "title": "Разработка календарного плана и диаграммы Ганта", "start": "2026-12-14", "end": "2026-12-18", "owner": "Руководитель проекта", "status": "doing", "progress": 70, "effort": 20, "predecessor": "8", "milestone": False},
    {"id": 10, "title": "Интеграционное и регрессионное тестирование", "start": "2026-12-21", "end": "2026-12-23", "owner": "Тестировщик", "status": "todo", "progress": 0, "effort": 18, "predecessor": "9", "milestone": False},
    {"id": 11, "title": "Подготовка документации и пользовательских инструкций", "start": "2026-12-24", "end": "2026-12-29", "owner": "Руководитель проекта", "status": "todo", "progress": 0, "effort": 20, "predecessor": "10", "milestone": False},
    {"id": 12, "title": "Финальное развёртывание и приёмка проекта", "start": "2026-12-30", "end": "2027-01-05", "owner": "DevOps-инженер", "status": "todo", "progress": 0, "effort": 14, "predecessor": "11", "milestone": True},
]

PROJECT_CHANGES = [
    {
        "title": "Выбор бесплатного NLP-провайдера",
        "detail": "Интеграция с Google Cloud была заменена на OpenRouter, чтобы не требовалась настройка платёжного аккаунта. В план включены настройка ключа и повторная проверка API.",
        "effect": "Изменён способ интеграции, сохранён общий срок этапа."
    },
    {
        "title": "Восстановление подключения PostgreSQL",
        "detail": "После истечения бесплатного периода базы добавлена отдельная задача проверки новой строки DATABASE_URL и повторной проверки регистрации.",
        "effect": "Уточнён объём тестирования и развёртывания."
    },
    {
        "title": "Расширение состава приложения",
        "detail": "После добавления прогноза и DSS календарный план был дополнен аналитическими задачами, проверкой математических расчётов и визуализации.",
        "effect": "Появились дополнительные задачи аналитика и регрессионного тестирования."
    },
    {
        "title": "Выравнивание трудозатрат по ролям",
        "detail": "После первичной оценки пиковая загрузка руководителя проекта, аналитика и DevOps превышала доступную ёмкость. Оценки трудозатрат уточнены после повторной декомпозиции задач.",
        "effect": "Пиковая плановая загрузка ресурсов приведена к доступной ёмкости."
    },
]

STATUS_LABELS = {"todo": "Запланировано", "doing": "В работе", "done": "Выполнено"}


def _parse_date(value):
    return datetime.strptime(value, "%Y-%m-%d").date()


def task_duration(task):
    return (_parse_date(task["end"]) - _parse_date(task["start"])).days + 1


def calculate_project_summary(tasks=None, resources=None, today=None):
    tasks = PROJECT_TASKS if tasks is None else tasks
    resources = PROJECT_RESOURCES if resources is None else resources
    today = date.today() if today is None else today
    effort_total = sum(float(task["effort"]) for task in tasks)
    weighted_progress = (
        sum(float(task["effort"]) * float(task["progress"]) for task in tasks) / effort_total
        if effort_total else 0.0
    )
    completed = sum(1 for task in tasks if task["status"] == "done")
    overdue = sum(
        1 for task in tasks
        if task["status"] != "done" and _parse_date(task["end"]) < today
    )
    loads = {}
    for resource in resources:
        daily = {}
        resource_tasks = [task for task in tasks if task["owner"] == resource["name"]]
        for task in resource_tasks:
            start = _parse_date(task["start"])
            end = _parse_date(task["end"])
            duration = (end - start).days + 1
            if duration <= 0:
                continue
            hours_per_day = float(task["effort"]) / duration
            current = start
            while current <= end:
                daily[current] = daily.get(current, 0.0) + hours_per_day
                current += timedelta(days=1)
        capacity = float(resource["capacity"]) * 8
        peak_hours = max(daily.values(), default=0.0)
        loads[resource["name"]] = {
            "task_count": len(resource_tasks),
            "effort_hours": round(sum(float(task["effort"]) for task in resource_tasks), 1),
            "peak_hours": round(peak_hours, 1),
            "capacity_hours": round(capacity, 1),
            "utilization": round(peak_hours / capacity * 100, 1) if capacity else 0.0,
            "overloaded": bool(capacity and peak_hours > capacity),
        }
    return {
        "task_count": len(tasks),
        "completed_count": completed,
        "doing_count": sum(1 for task in tasks if task["status"] == "doing"),
        "todo_count": sum(1 for task in tasks if task["status"] == "todo"),
        "overdue_count": overdue,
        "total_effort": round(effort_total, 1),
        "progress": round(weighted_progress, 1),
        "resource_loads": loads,
    }


if __name__ == "__main__":
    from pprint import pprint

    pprint(calculate_project_summary(today=date(2026, 12, 14)))
