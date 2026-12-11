from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass

from app.data.models import AttendanceRecord, AttendanceStatus


@dataclass(frozen=True)
class AttendanceSummary:
    course_code: str
    total_sessions: int
    attended: int          # present or late
    excused: int
    percentage: float | None   # None when every session was excused


def summarize_attendance(records: list[AttendanceRecord]) -> list[AttendanceSummary]:
    """
    Per-course attendance. Excused sessions are left out of the denominator,
    so they neither help nor hurt the percentage.
    """
    grouped: dict[str, list[AttendanceRecord]] = defaultdict(list)
    for record in records:
        grouped[record.course_code].append(record)

    summaries: list[AttendanceSummary] = []
    for code in sorted(grouped):
        rows = grouped[code]
        excused = sum(1 for r in rows if r.status is AttendanceStatus.EXCUSED)
        attended = sum(
            1 for r in rows if r.status in (AttendanceStatus.PRESENT, AttendanceStatus.LATE)
        )
        counted = len(rows) - excused
        percentage = round(attended / counted * 100, 1) if counted else None
        summaries.append(
            AttendanceSummary(
                course_code=code,
                total_sessions=len(rows),
                attended=attended,
                excused=excused,
                percentage=percentage,
            )
        )
    return summaries