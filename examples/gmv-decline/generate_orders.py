"""Generate the synthetic orders shipped with this example."""

import argparse
import csv
from datetime import date, timedelta
from pathlib import Path
import random


START = date(2025, 4, 1)
END = date(2025, 7, 1)
# Synthetic daily demand and typical item price in cents for April, May and June.
PROFILES = {
    "Electronics": ((19, 8_600), (22, 9_200), (14, 9_100)),
    "Home": ((17, 5_500), (19, 5_750), (19, 4_500)),
    "Apparel": ((15, 3_450), (16, 3_600), (17, 3_540)),
    "Beauty": ((16, 2_380), (18, 2_450), (20, 2_740)),
}
WEEKDAY_DELTA = (0, -1, 0, 1, 2, 3, 2)


def make_orders():
    rng = random.Random(40725)
    serial = 0
    for offset in range((END - START).days):
        day = START + timedelta(days=offset)
        for category, profiles in PROFILES.items():
            daily_count, unit_price = profiles[day.month - START.month]
            count = daily_count + WEEKDAY_DELTA[day.weekday()] + rng.randint(-2, 2)
            for _ in range(count):
                serial += 1
                status = "cancelled" if rng.randrange(20) == 0 else "paid"
                quantity = rng.choice([1, 1, 1, 1, 2, 2, 3])
                price = unit_price + 100 * rng.randint(-8, 8)
                discount = quantity * rng.choice([0, 0, 0, 100, 200, 400])
                yield f"O{serial:05d}", day, category, status, quantity, price, discount


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path, help="New CSV file; existing files are preserved.")
    args = parser.parse_args()
    with args.output.open("x", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["order_id", "order_date", "category", "order_status", "quantity",
                         "unit_price_cents", "discount_cents"])
        writer.writerows(make_orders())


if __name__ == "__main__":
    main()
