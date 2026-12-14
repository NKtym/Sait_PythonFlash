import csv
from pathlib import Path

import numpy as np

rng = np.random.default_rng(42)
rows = []

for index in range(119):
    year = 2017 + index // 12
    month = index % 12 + 1
    angle = 2 * np.pi * (month - 1) / 12
    seasonal = np.sin(angle)
    second_harmonic = np.cos(2 * angle)
    noise = rng.normal(0, 18)
    consumption = 1000 + 3.1 * index + 115 * seasonal + 28 * second_harmonic + noise
    rows.append((f"{year:04d}-{month:02d}", f"{consumption:.2f}"))

output_path = Path(__file__).resolve().parent / "data" / "monthly_energy.csv"
output_path.parent.mkdir(parents=True, exist_ok=True)
with output_path.open("w", encoding="utf-8", newline="") as file:
    writer = csv.writer(file)
    writer.writerow(["month", "consumption_mwh"])
    writer.writerows(rows)

print(f"Файл создан: {output_path}")
print(f"Количество наблюдений: {len(rows)}")
