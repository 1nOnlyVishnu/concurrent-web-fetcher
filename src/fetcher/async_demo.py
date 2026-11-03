import asyncio
import time


async def fetch(number: int) -> None:
    print(f"Starting task {number}")
    await asyncio.sleep(2)
    print(f"Finished task {number}")


async def main() -> None:
    start = time.time()

    await asyncio.gather(
        fetch(1),
        fetch(2),
        fetch(3),
    )

    print(f"Total time: {time.time() - start:.2f} seconds")


if __name__ == "__main__":
    asyncio.run(main())