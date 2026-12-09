from datetime import datetime, timezone

from app.data.classroom import map_assignment, map_course
from app.data.models import AssignmentStatus


def test_map_course_uses_section_as_code():
    course = map_course({"id": "123", "name": "Operating Systems", "section": "CS 601", "ownerId": "t1"})
    assert course.code == "CS601"
    assert course.name == "Operating Systems"


def test_map_course_falls_back_to_id_when_no_section_or_name():
    course = map_course({"id": "999"})
    assert course.code == "999"


def test_map_assignment_builds_utc_due_date():
    raw = {
        "id": "cw1",
        "title": "Process scheduling simulation",
        "state": "PUBLISHED",
        "dueDate": {"year": 2026, "month": 12, "day": 11},
        "dueTime": {"hours": 18, "minutes": 0},
    }
    a = map_assignment(raw, "CS601")

    assert a.id == "classroom:cw1"
    assert a.due_at == datetime(2026, 12, 11, 18, 0, tzinfo=timezone.utc)
    assert a.status is AssignmentStatus.PENDING


def test_assignment_without_due_date_sorts_last():
    raw = {"id": "cw2", "title": "Open-ended task", "state": "PUBLISHED"}
    a = map_assignment(raw, "CS602")
    assert a.due_at.year == 2100


def test_draft_assignment_is_not_pending():
    raw = {"id": "cw3", "title": "Draft", "state": "DRAFT"}
    assert map_assignment(raw, "CS603").status is AssignmentStatus.SUBMITTED