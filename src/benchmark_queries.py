import json
import math
import os
import platform
import sqlite3
import statistics
import sys
import tempfile
import time
from datetime import date, timedelta


def prepare_database(database_path, record_count):
    root = os.path.join(os.path.dirname(__file__), "src")
    sys.path.insert(0, root)
    os.environ["DB_ENGINE"] = "sqlite"
    os.environ["DB_NAME"] = database_path

    from persistence.create_db import create_tables

    create_tables()
    connection = sqlite3.connect(database_path)
    today = date.today()
    start_date = (today + timedelta(days=30)).isoformat()
    end_date = (today + timedelta(days=37)).isoformat()

    connection.executemany(
        "INSERT INTO users (id, full_name, email, password_hash, role) VALUES (?, ?, ?, ?, ?)",
        [
            (1, "Benchmark Admin", "benchmark-admin@example.test", "not-used", "admin"),
            (2, "Benchmark Client", "benchmark-client@example.test", "not-used", "client"),
        ],
    )
    connection.executemany(
        "INSERT INTO destinations (id, name, description, activities, base_cost, active) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        [
            (1, "Benchmark Destination 1", "Test", "Test", 100.0, 1),
            (2, "Benchmark Destination 2", "Test", "Test", 150.0, 1),
        ],
    )
    connection.execute("INSERT INTO packages (id, name) VALUES (1, ?)", ("Benchmark Package",))
    connection.executemany(
        "INSERT INTO package_destinations (package_id, destination_id, visit_order) VALUES (1, ?, ?)",
        [(1, 1), (2, 2)],
    )
    connection.execute(
        "INSERT INTO package_departures "
        "(id, package_id, start_date, end_date, total_slots, available_slots, price_per_traveler) "
        "VALUES (1, 1, ?, ?, ?, 0, 250.0)",
        (start_date, end_date, record_count),
    )
    connection.executemany(
        "INSERT INTO reservations "
        "(id, user_id, departure_id, reservation_date, travelers, price_per_traveler, total_paid, status) "
        "VALUES (?, 2, 1, ?, 1, 250.0, 250.0, 'confirmed')",
        [(index, today.isoformat()) for index in range(1, record_count + 1)],
    )
    connection.executemany(
        "INSERT INTO passengers (id, reservation_id, full_name, document_number) VALUES (?, ?, ?, ?)",
        [
            (index, index, "Passenger " + str(index), "BENCH-" + str(index))
            for index in range(1, record_count + 1)
        ],
    )
    connection.executemany(
        "INSERT INTO passenger_progress (passenger_id, destination_id, status) "
        "VALUES (?, ?, 'pending')",
        [
            (passenger_id, destination_id)
            for passenger_id in range(1, record_count + 1)
            for destination_id in (1, 2)
        ],
    )
    connection.commit()
    connection.close()


def percentile_95(values):
    ordered = sorted(values)
    return ordered[math.ceil(0.95 * len(ordered)) - 1]


def measure(operation, repeats):
    operation()
    durations = []
    for _ in range(repeats):
        started = time.perf_counter()
        operation()
        durations.append((time.perf_counter() - started) * 1000)
    return {
        "p95_ms": round(percentile_95(durations), 3),
        "max_ms": round(max(durations), 3),
        "median_ms": round(statistics.median(durations), 3),
    }


def main():
    record_count = 500
    repeats = 30

    with tempfile.TemporaryDirectory() as temporary_directory:
        database_path = os.path.join(temporary_directory, "benchmark.db")
        prepare_database(database_path, record_count)

        from services import package_service, progress_service, reservation_service

        admin = {"id": 1, "role": "admin", "full_name": "Benchmark Admin"}
        client = {"id": 2, "role": "client", "full_name": "Benchmark Client"}
        operations = {
            "availability": lambda: package_service.list_offers(admin),
            "reservation_history": lambda: reservation_service.list_my_reservations(client),
            "passenger_report": lambda: progress_service.passengers_report(admin),
        }
        results = {
            name: measure(operation, repeats)
            for name, operation in operations.items()
        }
        passed = all(result["p95_ms"] < 1000 for result in results.values())
        print(
            json.dumps(
                {
                    "database": "SQLite",
                    "python_version": platform.python_version(),
                    "sqlite_version": sqlite3.sqlite_version,
                    "platform": platform.platform(),
                    "reservations": record_count,
                    "repeats_per_query": repeats,
                    "threshold_p95_ms": 1000,
                    "results": results,
                    "passed": passed,
                },
                indent=2,
            )
        )
        return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
