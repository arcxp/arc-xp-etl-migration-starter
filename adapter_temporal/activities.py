import asyncio
import os
import sys
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any, List
from temporalio.client import Client

import aiohttp
from temporalio import activity

# Add parent directory to path to allow importing adapter modules
parent_dir = Path(__file__).parent.parent
if str(parent_dir) not in sys.path:
    sys.path.insert(0, str(parent_dir))



# Import converter classes after path is set up
from adapter.convert_story import (
    StoryConverter,
    StoryConverterHTMLBody,
    StoryConverterRecipeBody,
)
from adapter.convert_image import ImageConverter

TASK_QUEUE_NAME = "temporal-adapter-task-queue"

# Mapping of converter names to their classes
CONVERTER_CLASSES = {
    "StoryConverter": StoryConverter,
    "StoryConverterHTMLBody": StoryConverterHTMLBody,
    "StoryConverterRecipeBody": StoryConverterRecipeBody,
    "ImageConverter": ImageConverter,
}

@activity.defn
async def call_extract_api() -> List:
    # Make API call to fake-news CMS source (replicates adapter/extract.py behavior)
    api_endpoint = "http://127.0.0.1:8000/"
    activity.logger.info(f"Calling fake-news API: {api_endpoint}")
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(api_endpoint) as response:
                if response.ok:
                    return_data = await response.json()
                    return return_data
                else:
                    activity.logger.error(f"API call failed with status: {response.status}")
                    return []
    except Exception as e:
        activity.logger.error(f"Error calling fake-news API: {e}")
        raise  # Re-raise the exception to allow Temporal to handle retries

@activity.defn
async def identify_extract_item(source_content: dict, org: str = "cetest", env: str = "sandbox") -> dict:
    # Asynchronously apply the identify action from adapter/identify.py
    activity.logger.info(f"Identifying content item for org: {org}")
    try:
        # Import here to avoid issues with Temporal's import restrictions
        from adapter.identify import identify_source_item
        from adapter_temporal.orchestration_workflow import AdapterTransformWorkflow
        
        # Run the synchronous identify function in a thread executor to make it async
        identified_item = await asyncio.to_thread(identify_source_item, source_content, org)
        activity.logger.info(f"Successfully identified item: ans_id={identified_item.get('ans_id', 'unknown')}, type={identified_item.get('arc_xp_type', 'unknown')}, converter={identified_item.get('converter_name', 'unknown')}")
        
        # Start the transformation workflow with source_data and identified_item
        activity.logger.info(f"Starting AdapterTransformWorkflow for ans_id: {identified_item.get('ans_id', 'unknown')}")
        client = await Client.connect("localhost:7233")
        # Temporal start_workflow may accepts one positional workflow argument
        # Pass multiple arguments as a single dict and update workflow to unpack it
        workflow_handle = await client.start_workflow(
            AdapterTransformWorkflow.run,
            {"org": org, "env": env, "identified_item": identified_item},
            id=f"transform_{identified_item.get('ans_id', 'unknown')}",
            task_queue=TASK_QUEUE_NAME,
        )
        activity.logger.info(f"Started transformation workflow with ID: {workflow_handle.id}")
        
        return identified_item
    except Exception as e:
        activity.logger.error(f"Error identifying content item: {e}")
        raise  # Re-raise the exception to allow Temporal to handle retries

# @activity.defn
# async def start_sub_workflow_activity(data_from_first_activity: dict) -> None:
#     client = await Client.connect("localhost:7233")  # Connect to your Temporal server
#     await client.start_workflow(
#         YourSubWorkflow.run,  # The workflow function to start
#         data_item,
#         id=f"sub_workflow_id_{data_item}",  # Unique ID for each sub-workflow
#         task_queue="your-sub-workflow-task-queue",
#     )