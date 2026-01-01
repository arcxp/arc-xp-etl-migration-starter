import asyncio

from temporalio.client import Client
from temporalio.worker import Worker

from activities import (TASK_QUEUE_NAME, add_update_inventory,
                        call_extract_api, identify_extract_item,
                        load_to_arcxp, transform_content_item,
                        transform_image_item)
from orchestration_workflow import (AdapterTransformWorkflow,
                                    TemporalAdapterWorkflow)


async def main():
    client = await Client.connect("localhost:7233")
    worker = Worker(
        client,
        task_queue=TASK_QUEUE_NAME,
        workflows=[TemporalAdapterWorkflow, AdapterTransformWorkflow],
        activities=[
            call_extract_api,
            identify_extract_item,
            add_update_inventory,
            transform_content_item,
            transform_image_item,
            load_to_arcxp,
        ],
    )
    await worker.run()


if __name__ == "__main__":
    asyncio.run(main())
