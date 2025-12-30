import asyncio
import logging
import os
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, List, Optional
from decouple import config
import aiohttp
from temporalio import activity
from temporalio.client import Client

# Add parent directory to path to allow importing adapter modules
parent_dir = Path(__file__).parent.parent
if str(parent_dir) not in sys.path:
    sys.path.insert(0, str(parent_dir))

# Import converter classes after path is set up
from adapter.convert_image import ImageConverter
from adapter.convert_story import (StoryConverter, StoryConverterHTMLBody,
                                   StoryConverterRecipeBody)

TASK_QUEUE_NAME = "temporal-adapter-task-queue"

# Mapping of converter names to their classes
CONVERTER_CLASSES = {
    "StoryConverter": StoryConverter,
    "StoryConverterHTMLBody": StoryConverterHTMLBody,
    "StoryConverterRecipeBody": StoryConverterRecipeBody,
    "ImageConverter": ImageConverter,
}

@dataclass
class TransformedPayloads:
    mc_payload: dict
    image_sources: Optional[List] = None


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
                    activity.logger.error(
                        f"API call failed with status: {response.status}"
                    )
                    return []
    except Exception as e:
        activity.logger.error(f"Error calling fake-news API: {e}")
        raise  # Re-raise the exception to allow Temporal to handle retries


@activity.defn
async def identify_extract_item(
    source_content: dict, org: str = config("ORG", "undefined"), env: str = config("ENV", "undefined"), website: str = config("WEBSITE", "undefined")
) -> dict:
    # TODO make org, env, website be variables that come from environment or script arguments
    # Asynchronously apply the identify action from adapter/identify.py
    activity.logger.info(f"Identifying content item for org: {org}")
    try:
        # Import here to avoid issues with Temporal's import restrictions
        from adapter.identify import identify_source_item

        from adapter_temporal.orchestration_workflow import \
            AdapterTransformWorkflow

        # Run the synchronous identify function in a thread executor to make it async
        identified_item = await asyncio.to_thread(
            identify_source_item, source_content, org
        )
        activity.logger.info(
            f"Successfully identified item: ans_id={identified_item.get('ans_id', 'unknown')}, type={identified_item.get('arc_xp_type', 'unknown')}, converter={identified_item.get('converter_name', 'unknown')}"
        )

        # Start the transformation sub workflow with fake-news identified_item
        content_type = identified_item.get('arc_xp_type', 'unknown')
        ans_id = identified_item.get('ans_id', 'unknown')
        activity.logger.info(
            f"Starting AdapterTransformWorkflow for ans_id: {ans_id}"
        )
        client = await Client.connect("localhost:7233")
        # Temporal start_workflow accepts one positional workflow argument
        # Pass multiple arguments as a single dict and update workflow to unpack it
        workflow_handle = await client.start_workflow(
            AdapterTransformWorkflow.run,
            {
                "org": org,
                "env": env,
                "website": website,
                "identified_item": identified_item,
            },
            id=f"transform_{content_type}_{ans_id}",
            task_queue=TASK_QUEUE_NAME,
        )
        activity.logger.info(
            f"Started transformation workflow with ID: {workflow_handle.id}"
        )

        return identified_item
    except Exception as e:
        activity.logger.error(f"Error identifying content item: {e}")
        raise  # Re-raise the exception to allow Temporal to handle retries


def _sync_add_update_inventory(identified_content: dict, env: str, message: str) -> None:
    """Synchronous helper function to run all inventory operations in a single thread."""
    from adapter.inventory import FakeNewsToArcInventory
    
    # Create inventory instance and perform all operations in the same thread
    inventory = FakeNewsToArcInventory(env)
    try:
        inventory.inventory_db()
        inventory.load_inventory(
            identified_content["ans_id"],
            env,
            identified_content.get("arc_xp_type"),
            identified_content.get("content", {}).get("extra_properties", {}).get("identifier", ""),
            identified_content.get("converter", ""),
            message
        )
    finally:
        # Always close the connection
        inventory.conn.close()


@activity.defn
async def add_update_inventory(inventory_data: dict) -> None:
    identified_content = inventory_data["identified_content"]
    env = inventory_data["env"]
    message = inventory_data["message"]
    activity.logger.info(
        f"Inventory content item: {identified_content['ans_id']} {identified_content['arc_xp_type']}"
    )
    try:
        # Run all inventory operations in a single thread to avoid SQLite thread issues
        await asyncio.to_thread(
            _sync_add_update_inventory,
            identified_content,
            env,
            message
        )
    except Exception as e:
        activity.logger.error(f"Error inventorying content item: {e}")
        raise  # Re-raise the exception to allow Temporal to handle retries


def _get_converter_class(converter_name: str):
    """
    Get a converter class by name.
    """
    converter_class = CONVERTER_CLASSES.get(converter_name)
    if converter_class is None:
        raise ValueError(
            f"Unknown converter: {converter_name}. Available converters: {list(CONVERTER_CLASSES.keys())}"
        )
    return converter_class

@activity.defn
async def transform_image_item(image_data: dict) -> dict:
    """Transform a single image URL to ANS format and return MC payload."""
    org = image_data["org"]
    env = image_data["env"]
    image_url = image_data["url"]
    
    activity.logger.info(f"Converting image: {image_url}")
    
    try:
        # Import here to avoid issues with Temporal's import restrictions
        from adapter.convert_image import ImageConverter
        from adapter.utils import generate_ans_id
        
        # Generate ANS ID from image URL (include org for consistency with story IDs)
        image_ans_id = generate_ans_id(image_url.lower(), org)
        
        # Run the synchronous converter operations in a thread executor
        def _sync_convert_image():
            # Create source data dict for ImageConverter
            source_data = {"url": image_url}
            
            # Instantiate the image converter
            converted = ImageConverter(
                org=org,
                env=env,
                ans_id=image_ans_id,
                source_data=source_data,
            )
            # Build the ANS
            converted.build_ans()
            return converted
        
        converted = await asyncio.to_thread(_sync_convert_image)
        
        # Create MC payload for image (images don't have circulations)
        mc_payload = {
            "ANS": converted.ans,
            "arcAdditionalProperties": {},
        }
        
        activity.logger.info(f"Successfully converted image {image_ans_id}")
        return mc_payload
        
    except Exception as e:
        activity.logger.error(f"Error converting image {image_url}: {e}")
        raise  # Re-raise the exception to allow Temporal to handle retries


@activity.defn
async def transform_content_item(workflow_data: dict) -> TransformedPayloads:
    # Unpack workflow data
    org = workflow_data["org"]
    env = workflow_data["env"]
    website = workflow_data["website"]
    identified_item = workflow_data["identified_item"]
    
    ans_id = identified_item["ans_id"]
    source_data = identified_item["content"]
    converter_name = identified_item["converter_name"]
    
    activity.logger.info(f"Converting {ans_id} {identified_item['arc_xp_type']} using {converter_name}")
    
    try:
        # Get the converter class
        ConverterClass = _get_converter_class(converter_name)
        
        # Run the synchronous converter operations in a thread executor
        def _sync_convert():
            # Instantiate the converter
            converted = ConverterClass(
                org=org,
                env=env,
                website=website,
                ans_id=ans_id,
                source_data=source_data,
            )
            # Build the ANS
            converted.build_ans()
            return converted
        
        converted = await asyncio.to_thread(_sync_convert)
        
        activity.logger.info(f"Successfully converted {ans_id}. Images to convert: {len(converted.images_to_convert)}")
        
        # Return the transformed payloads
        return TransformedPayloads(
            mc_payload=converted.mc,
            image_sources=converted.images_to_convert if converted.images_to_convert else None
        )
        
    except Exception as e:
        activity.logger.error(f"Error converting content item: {e}")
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
