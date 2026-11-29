"""Concurrency stress harness for the account and quota endpoints.

Run it inside the web container, for example:
    docker compose exec -e PYTHONPATH=/usr/src/src web python src/tests/stress_harness.py quota --iterations 200
    docker compose exec -e PYTHONPATH=/usr/src/src web python src/tests/stress_harness.py transfer --iterations 200
"""

import argparse
import asyncio
import sys
import time
from collections import Counter
from collections.abc import Awaitable, Callable

import sqlalchemy
from httpx import ASGITransport, AsyncClient

from app.db import dispose_db, primary_engine
from app.main import app

CONCURRENCY = 50
QUOTA_MAX_COUNT = 10
START_BALANCE = 10_000
TAG = "stress-harness"


def report(message: str) -> None:
    sys.stdout.write(f"{message}\n")


async def run_workers(jobs: list[Callable[[], Awaitable[int]]], concurrency: int) -> list[int]:
    """Run the jobs with at most `concurrency` of them in flight at the same time."""
    semaphore = asyncio.Semaphore(concurrency)

    async def run(job: Callable[[], Awaitable[int]]) -> int:
        async with semaphore:
            return await job()

    return list(await asyncio.gather(*(run(job) for job in jobs)))


async def quota_scenario(client: AsyncClient, iterations: int) -> None:
    response = await client.post("/quota/", json={"name": TAG, "max_count": QUOTA_MAX_COUNT})
    quota_id = response.json()["quota_id"]

    async def consume() -> int:
        response = await client.post(f"/quota/consume?quota_id={quota_id}")
        return response.status_code

    started = time.perf_counter()
    statuses = await run_workers([consume] * iterations, CONCURRENCY)
    elapsed = time.perf_counter() - started

    report(f"quota: {iterations} requests in {elapsed:.2f}s")
    report(f"status codes: {dict(Counter(statuses))}")
    # TODO: check the invariant against the primary (accepted requests must equal the stored count)
    # TODO: report p99 request latency


async def transfer_scenario(client: AsyncClient, iterations: int) -> None:
    john = (await client.post("/account/", json={"owner_name": TAG, "balance": START_BALANCE})).json()["account_id"]
    alice = (await client.post("/account/", json={"owner_name": TAG, "balance": START_BALANCE})).json()["account_id"]

    def make_transfer(source: str, destination: str) -> Callable[[], Awaitable[int]]:
        async def transfer() -> int:
            payload = {"from_account_id": source, "to_account_id": destination, "amount": 1}
            response = await client.post("/account/transfer", json=payload)
            return response.status_code

        return transfer

    jobs = [make_transfer(john, alice) if i % 2 == 0 else make_transfer(alice, john) for i in range(iterations)]

    started = time.perf_counter()
    statuses = await run_workers(jobs, CONCURRENCY)
    elapsed = time.perf_counter() - started

    report(f"transfer: {iterations} requests in {elapsed:.2f}s")
    report(f"status codes: {dict(Counter(statuses))}")
    # TODO: check that the total balance is unchanged and that no request failed
    # TODO: report p99 request latency and lock hold time


async def cleanup() -> None:
    async with primary_engine.begin() as conn:
        await conn.execute(sqlalchemy.text("DELETE FROM quota WHERE name = :tag"), {"tag": TAG})
        await conn.execute(sqlalchemy.text("DELETE FROM account WHERE owner_name = :tag"), {"tag": TAG})


async def main() -> None:
    parser = argparse.ArgumentParser(description="Stress test the quota and transfer endpoints")
    parser.add_argument("scenario", choices=["quota", "transfer"])
    parser.add_argument("--iterations", type=int, default=200)
    args = parser.parse_args()

    transport = ASGITransport(app=app, raise_app_exceptions=False)
    try:
        async with AsyncClient(transport=transport, base_url="http://test", timeout=120) as client:
            if args.scenario == "quota":
                await quota_scenario(client, args.iterations)
            else:
                await transfer_scenario(client, args.iterations)
    finally:
        await cleanup()
        await dispose_db()


if __name__ == "__main__":
    asyncio.run(main())
