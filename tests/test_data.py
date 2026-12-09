import asyncio
from datetime import date, datetime, timezone
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.core.config import settings
from app.data.models import Assignment, AssignmentStatus, TimetableEntry
from app.data.postgres import PostgresDataSource
from app.data.seed import load_table, seed

SEED_DIR = Path(__file__).resolve().parents[1] / "data" / "seed"


def test_timetable_rejects_end_before_start():
    with pytest.raises(ValidationError):
        TimetableEntry(
            course_code="CS601", day_of_week=0,
            start_time="10:00", end_time="09:00", room="A-1",
        )


def test_assignment_requires_timezone():
    with pytest.raises(ValidationError):
        Assignment(id="X1", course_code="CS601", title="Test", due_at="2026-12-11T23:59:00")


def test_seed_files_validate_without_a_database():
    assert len(load_table(SEED_DIR, "courses")) == 4
    assert len(load_table(SEED_DIR, "timetable")) == 7
    assert len(load_table(SEED_DIR, "assignments")) == 4


@pytest.fixture
def seeded_db():
    asyncio.run(seed(SEED_DIR, settings.database_url))


def test_timetable_for_a_monday(seeded_db):
    async def scenario():
        source = PostgresDataSource(settings.database_url)
        await source.connect()
        try:
            return await source.get_timetable(date(2026, 12, 14))  # a Monday
        finally:
            await source.close()

    entries = asyncio.run(scenario())
    assert [e.course_code for e in entries] == ["CS601", "CS602"]
    assert entries[0].room == "A-204"


def test_pending_assignments_sorted_by_due_date(seeded_db):
    async def scenario():
        source = PostgresDataSource(settings.database_url)
        await source.connect()
        try:
            return await source.list_assignments(
                status=AssignmentStatus.PENDING,
                due_after=datetime(2026, 12, 10, tzinfo=timezone.utc),
            )
        finally:
            await source.close()

    assignments = asyncio.run(scenario())
    assert [a.id for a in assignments] == ["A1", "A2", "A4"]


def test_get_course_returns_none_for_unknown_code(seeded_db):
    async def scenario():
        source = PostgresDataSource(settings.database_url)
        await source.connect()
        try:
            return await source.get_course("CS999")
        finally:
            await source.close()

    assert asyncio.run(scenario()) is None