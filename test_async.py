
import asyncio
import time


async def academic_agent():
    print("Academic Agent started")

    await asyncio.sleep(3)

    print("Academic Agent completed")

    return "Timetable fetched successfully"


async def assignment_agent():
    print("Assignment Agent started")

    await asyncio.sleep(2)

    print("Assignment Agent completed")

    return "Assignments fetched successfully"


async def main():

    start = time.perf_counter()

    print("Concurrent execution started")

    results = await asyncio.gather(
        academic_agent(),
        assignment_agent()
    )

    end = time.perf_counter()

    print("\nResults:")

    for result in results:
        print(result)

    print(f"\nConcurrent time: {end - start:.2f} seconds")


asyncio.run(main())
