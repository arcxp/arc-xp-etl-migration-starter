import asyncio
import logging
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import timedelta

from temporalio import activity, workflow
from temporalio.client import Client
from temporalio.worker import Worker


async def main():
    logging.basicConfig(level=logging.INFO)

    # Connect client
    client = await Client.connect("localhost:7233")
    print(client)


if __name__ == "__main__":
    asyncio.run(main())
