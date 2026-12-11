from __future__ import annotations

import argparse
import asyncio
import csv
import json
from pathlib import Path

from pydantic import BaseModel, ValidationError

from app.core.config import settings
from app.data.models import (
    Assignment,
    AttendanceRecord,
    CalendarEvent,
    Course,
    TimetableEntry,
)
from app.data.postgres import PostgresDataSource

SEED_MODELS: dict[str, type[BaseModel]] = {
    "courses": Course,
    "timetable": TimetableEntry,
    "assignments": Assignment,
    "attendance": AttendanceRecord,
    "calendar": CalendarEvent,
}


def _read_rows(path: Path) -> list[dict]:
    if path.suffix == ".csv":
        # utf-8-sig tolerates a BOM, which Windows editors sometimes add.
        with path.open(encoding="utf-8-sig", newline="") as handle:
            return list(csv.DictReader(handle))
    return json.loads(path.read_text(encoding="utf-8-sig"))


def load_table(seed_dir: Path, table: str) -> list[BaseModel]:
    """Read and validate one table from <table>.csv or <table>.json. Validation happens before any DB write."""
    model = SEED_MODELS[table]
    for suffix in (".csv", ".json"):
        path = seed_dir / f"{table}{suffix}"
        if not path.exists():
            continue
        validated: list[BaseModel] = []
        for number, row in enumerate(_read_rows(path), start=1):
            try:
                validated.append(model.model_validate(row))
            except ValidationError as exc:
                raise ValueError(f"{path.name}, data row {number}: {exc}") from exc
        return validated
    raise FileNotFoundError(f"no {table}.csv or {table}.json in {seed_dir}")


async def seed(seed_dir: Path, dsn: str) -> dict[str, int]:
    courses = load_table(seed_dir, "courses")
    timetable = load_table(seed_dir, "timetable")
    assignments = load_table(seed_dir, "assignments")
    attendance = load_table(seed_dir, "attendance")
    calendar = load_table(seed_dir, "calendar")

    source = PostgresDataSource(dsn)
    await source.connect()
    try:
        await source.init_schema()
        # Replace all seed data in one transaction, so a failure leaves the old data intact.
        async with source.pool.acquire() as conn, conn.transaction():
            await conn.execute(
                "TRUNCATE assignments, timetable_entries, attendance, academic_calendar, "
                "courses RESTART IDENTITY CASCADE"
            )
            await conn.executemany(
                "INSERT INTO courses (code, name, instructor) VALUES ($1, $2, $3)",
                [(c.code, c.name, c.instructor) for c in courses],
            )
            await conn.executemany(
                "INSERT INTO timetable_entries (course_code, day_of_week, start_time, end_time, room) "
                "VALUES ($1, $2, $3, $4, $5)",
                [(t.course_code, t.day_of_week, t.start_time, t.end_time, t.room) for t in timetable],
            )
            await conn.executemany(
                "INSERT INTO assignments (id, course_code, title, due_at, status) "
                "VALUES ($1, $2, $3, $4, $5)",
                [(a.id, a.course_code, a.title, a.due_at, a.status.value) for a in assignments],
            )
            await conn.executemany(
                "INSERT INTO attendance (course_code, session_date, status) VALUES ($1, $2, $3)",
                [(r.course_code, r.session_date, r.status.value) for r in attendance],
            )
            await conn.executemany(
                "INSERT INTO academic_calendar (title, event_date, end_date, category, course_code) "
                "VALUES ($1, $2, $3, $4, $5)",
                [
                    (e.title, e.event_date, e.end_date, e.category.value, e.course_code)
                    for e in calendar
                ],
            )
    finally:
        await source.close()

    return {
        "courses": len(courses),
        "timetable": len(timetable),
        "assignments": len(assignments),
        "attendance": len(attendance),
        "calendar": len(calendar),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Load seed data into PostgreSQL.")
    parser.add_argument("--dir", type=Path, default=Path("data/seed"))
    parser.add_argument("--dsn", default=settings.database_url)
    args = parser.parse_args()

    counts = asyncio.run(seed(args.dir, args.dsn))
    print("Seeded:", ", ".join(f"{name}={count}" for name, count in counts.items()))


if __name__ == "__main__":
    main()