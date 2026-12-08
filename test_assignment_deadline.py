from datetime import date

from app.agents.assignment import add_deadline_information


def test_overdue_assignment():

    assignment = {
        "title": "CPU Scheduling",
        "due_date": "2026-12-05",
        "status": "pending",
    }

    result = add_deadline_information(
        assignment,
        today=date(2026, 12, 7),
    )

    assert result["deadline_status"] == "overdue"
    assert result["days_remaining"] == -2
    assert result["status"] == "pending"


def test_assignment_due_today():

    assignment = {
        "title": "SQL Joins",
        "due_date": "2026-12-07",
        "status": "pending",
    }

    result = add_deadline_information(
        assignment,
        today=date(2026, 12, 7),
    )

    assert result["deadline_status"] == "due_today"
    assert result["days_remaining"] == 0


def test_upcoming_assignment():

    assignment = {
        "title": "TCP/IP Analysis",
        "due_date": "2026-12-10",
        "status": "pending",
    }

    result = add_deadline_information(
        assignment,
        today=date(2026, 12, 7),
    )

    assert result["deadline_status"] == "upcoming"
    assert result["days_remaining"] == 3