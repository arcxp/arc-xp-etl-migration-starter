import asyncio
import logging

from decouple import config
from temporalio.client import Client

from activities import TASK_QUEUE_NAME
from orchestration_workflow import TemporalAdapterWorkflow

# Configuration from environment variables
TEMPORAL_SERVER_URL = config("TEMPORAL_SERVER_URL", "localhost:7233")


async def main():
    # Set up logging
    logging.basicConfig(level=logging.INFO)
    client = await Client.connect(TEMPORAL_SERVER_URL)

    source_content = await client.execute_workflow(
        TemporalAdapterWorkflow.run,
        id="temporal-adapter-workflow",
        task_queue=TASK_QUEUE_NAME,
    )
    # logging.info(source_content)
    return source_content


if __name__ == "__main__":
    asyncio.run(main())
