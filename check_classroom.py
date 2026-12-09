import asyncio

from app.data.classroom import ClassroomDataSource


async def main() -> None:
    source = ClassroomDataSource()
    await source.connect()
    try:
        courses = await source._courses_raw()
        print(f"Courses found: {len(courses)}")
        for raw in courses:
            print(f"  - {raw.get('name')} (id {raw['id']})")

        assignments = await source.list_assignments()
        print(f"Assignments found: {len(assignments)}")
        for a in assignments[:5]:
            print(f"  - {a.title} | due {a.due_at:%Y-%m-%d %H:%M} | {a.status.value}")
    finally:
        await source.close()


asyncio.run(main())