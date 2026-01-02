import asyncio
import json
import logging
import sys
from pathlib import Path
from typing import Any, List, Optional

import aiohttp
from decouple import config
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
# CUSTOMIZE: Add your custom converter classes here after creating them
# 1. Import your custom converter class at the top of this file
# 2. Add it to this dictionary with the same name used in ConverterNames enum
# 3. Ensure the name matches what's returned by identify_content_type()
CONVERTER_CLASSES = {
    "StoryConverter": StoryConverter,
    "StoryConverterHTMLBody": StoryConverterHTMLBody,
    "StoryConverterRecipeBody": StoryConverterRecipeBody,
    "ImageConverter": ImageConverter,
    # TODO: Add your custom converters here, e.g.:
    # "StoryConverterCustomFormat": StoryConverterCustomFormat,
}

from adapter_temporal.workflow_dataclasses import (IdentifiedItem, ImageData,
                                                   InventoryInput,
                                                   LoadWorkflowData,
                                                   TransformedPayloads,
                                                   TransformWorkflowData)

# Configuration from environment variables
TEMPORAL_SERVER_URL = config("TEMPORAL_SERVER_URL", "localhost:7233")
EXTRACT_API_URL = config("EXTRACT_API_URL", "http://127.0.0.1:8000/")

# Shared Temporal client for reuse across activities
_shared_client: Optional[Client] = None
_client_lock = asyncio.Lock()


async def get_temporal_client() -> Client:
    """
    Get or create a shared Temporal client instance.
    Uses lazy initialization with locking to ensure thread safety.
    """
    global _shared_client
    if _shared_client is None:
        async with _client_lock:
            # Double-check pattern in case another coroutine created it
            if _shared_client is None:
                _shared_client = await Client.connect(TEMPORAL_SERVER_URL)
    return _shared_client


@activity.defn
async def call_extract_api() -> List:
    # Make API call to CMS source (replicates adapter/extract.py behavior)
    activity.logger.info(f"Calling extract API: {EXTRACT_API_URL}")
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(EXTRACT_API_URL) as response:
                if response.ok:
                    return_data = await response.json()
                    return return_data
                else:
                    activity.logger.error(
                        f"API call failed with status: {response.status}"
                    )
                    return []
    except Exception as e:
        activity.logger.error(f"Error calling extract API: {e}")
        raise  # Re-raise the exception to allow Temporal to handle retries


@activity.defn
async def identify_extract_item(
    source_content: dict,
    org: str = config("ORG", "undefined"),
    env: str = config("ENV", "undefined"),
    website: str = config("WEBSITE", "undefined"),
) -> dict:
    # Asynchronously apply the identify action from adapter/identify.py
    activity.logger.info(f"Identifying content item for org: {org}")
    try:
        # Import here to avoid issues with Temporal's import restrictions
        from adapter.identify import identify_source_item
        from adapter_temporal.orchestration_workflow import \
            AdapterTransformWorkflow

        # Run the synchronous identify function in a thread executor to make it async
        identified_item_dict = await asyncio.to_thread(
            identify_source_item, source_content, org
        )
        # Convert dict to IdentifiedItem dataclass
        identified_item = IdentifiedItem(
            ans_id=identified_item_dict.get("ans_id", ""),
            arc_xp_type=identified_item_dict.get("arc_xp_type", ""),
            converter_name=identified_item_dict.get("converter_name", ""),
            content=identified_item_dict.get("content", {}),
        )
        activity.logger.info(
            f"Successfully identified item: ans_id={identified_item.ans_id}, type={identified_item.arc_xp_type}, converter={identified_item.converter_name}"
        )

        # Start the transformation sub workflow with identified_item
        activity.logger.info(
            f"Starting AdapterTransformWorkflow for ans_id: {identified_item.ans_id}"
        )
        # Use shared Temporal client
        client = await get_temporal_client()
        # Temporal start_workflow accepts one positional workflow argument
        # Pass workflow data as a dataclass instance
        workflow_data = TransformWorkflowData(
            org=org,
            env=env,
            website=website,
            identified_item=identified_item,
        )
        workflow_handle = await client.start_workflow(
            AdapterTransformWorkflow.run,
            workflow_data,
            id=f"transform_{identified_item.arc_xp_type}_{identified_item.ans_id}",
            task_queue=TASK_QUEUE_NAME,
        )
        activity.logger.info(
            f"Started transformation workflow with ID: {workflow_handle.id}"
        )

        # Return as dict for compatibility with existing code
        return identified_item.__dict__

    except Exception as e:
        # Log the error but don't retry - return None to indicate failure
        activity.logger.error(f"Error identifying content item: {e}", exc_info=True)
        # Log source content since we can't write to database without ans_id
        activity.logger.error(
            f"Source content that failed identification: {json.dumps(source_content, indent=2)}"
        )
        return None  # Return None to indicate failure without triggering retries


def _sync_add_update_inventory(
    identified_content: IdentifiedItem, env: str, message: str
) -> None:
    """Synchronous helper function to run all inventory operations in a single thread."""
    from adapter.inventory import FakeNewsToArcInventory

    # Create inventory instance and perform all operations in the same thread
    inventory = FakeNewsToArcInventory(env)
    try:
        inventory.inventory_db()
        inventory.load_inventory(
            identified_content.ans_id,
            env,
            identified_content.arc_xp_type,
            identified_content.content.get("extra_properties", {}).get(
                "identifier", ""
            ),
            identified_content.converter_name,
            message,
        )
    finally:
        # Always close the connection
        inventory.conn.close()


@activity.defn
async def add_update_inventory(inventory_data: InventoryInput) -> None:
    activity.logger.info(
        f"Inventory content item: {inventory_data.identified_content.ans_id} {inventory_data.identified_content.arc_xp_type}"
    )
    try:
        # Run all inventory operations in a single thread to avoid SQLite thread issues
        await asyncio.to_thread(
            _sync_add_update_inventory,
            inventory_data.identified_content,
            inventory_data.env,
            inventory_data.message,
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
async def transform_image_item(image_data: ImageData) -> dict:
    """Transform a single image URL to ans ANS object and return Migration Center payload."""
    activity.logger.info(f"Converting image: {image_data.url}")

    try:
        # Import here to avoid issues with Temporal's import restrictions
        from adapter.convert_image import ImageConverter
        from adapter.utils import generate_ans_id

        # Generate ANS ID from image URL
        image_ans_id = generate_ans_id(image_data.url.lower(), image_data.org)

        # Run the synchronous converter operations in a thread executor
        def _sync_convert_image():
            # Create source data dict for ImageConverter
            source_data = {"url": image_data.url}

            # Instantiate the image converter
            converted = ImageConverter(
                org=image_data.org,
                env=image_data.env,
                ans_id=image_ans_id,
                source_data=source_data,
            )
            # Build the ANS
            converted.build_ans()
            return converted

        converted = await asyncio.to_thread(_sync_convert_image)

        # Create Migration Center payload for image (images don't have circulations or publish commands)
        mc_payload = {
            "ANS": converted.ans,
            "arcAdditionalProperties": {},
        }

        activity.logger.info(f"Successfully converted image {image_ans_id}")
        return mc_payload

    except Exception as e:
        activity.logger.error(f"Error converting image {image_data.url}: {e}")
        raise  # Re-raise the exception to allow Temporal to handle retries


@activity.defn
async def transform_content_item(
    workflow_data: TransformWorkflowData,
) -> Optional[TransformedPayloads]:
    ans_id = workflow_data.identified_item.ans_id
    source_data = workflow_data.identified_item.content
    converter_name = workflow_data.identified_item.converter_name

    activity.logger.info(
        f"Converting {ans_id} {workflow_data.identified_item.arc_xp_type} using {converter_name}"
    )

    try:
        # Get the converter class
        ConverterClass = _get_converter_class(converter_name)

        # Run the synchronous converter operations in a thread executor
        def _sync_convert():
            # Instantiate the converter
            converted = ConverterClass(
                org=workflow_data.org,
                env=workflow_data.env,
                website=workflow_data.website,
                ans_id=ans_id,
                source_data=source_data,
            )
            # Build the ANS
            converted.build_ans()
            return converted

        converted = await asyncio.to_thread(_sync_convert)

        activity.logger.info(
            f"Successfully converted {ans_id}. Images to convert: {len(converted.images_to_convert)}"
        )

        # Return the transformed payloads
        return TransformedPayloads(
            mc_payload=converted.mc,
            image_sources=(
                converted.images_to_convert if converted.images_to_convert else None
            ),
        )

    except Exception as e:
        # Log the error but don't retry - return None to indicate failure
        activity.logger.error(
            f"Error converting content item {ans_id} (type: {workflow_data.identified_item.arc_xp_type}, "
            f"converter: {converter_name}): {e}",
            exc_info=True,
        )
        return None  # Return None to indicate failure without triggering retries


@activity.defn
async def load_to_arcxp(load_data: LoadWorkflowData) -> dict:
    """Load transformed content to Arc XP using Bulk Migration Center API."""
    activity.logger.info(
        f"Loading {len(load_data.mc_payloads)} payloads to Arc XP for story {load_data.story_arc_id}"
    )

    # Get bearer token from config
    bearer_token = config("BEARER_TOKEN", default="")
    if not bearer_token:
        raise ValueError("BEARER_TOKEN environment variable is required")

    arc_auth_header = {"Authorization": f"Bearer {bearer_token}"}

    # Format org for API (add sandbox prefix if needed)
    api_org = (
        f"sandbox.{load_data.org}" if load_data.env == "sandbox" else load_data.org
    )

    # Split payloads into chunks of 50 or less (Bulk API limit)
    MAX_PAYLOADS_PER_REQUEST = 50
    payload_chunks = [
        load_data.mc_payloads[i : i + MAX_PAYLOADS_PER_REQUEST]
        for i in range(0, len(load_data.mc_payloads), MAX_PAYLOADS_PER_REQUEST)
    ]

    results = []
    async with aiohttp.ClientSession() as session:
        for chunk_idx, chunk in enumerate(payload_chunks, 1):
            activity.logger.info(
                f"Submitting chunk {chunk_idx}/{len(payload_chunks)} with {len(chunk)} payloads"
            )

            # Build bulk payload according to API spec
            bulk_payload = {
                "defaultPriority": "historical",
                "defaultWebsite": load_data.website,
                "defaultGroupId": f"story_{load_data.story_arc_id}",
                "content": chunk,
            }

            mc_url = f"https://api.{api_org}.arcpublishing.com/migrations/v3/content/ans/bulk"

            try:
                async with session.post(
                    mc_url,
                    json=bulk_payload,
                    headers=arc_auth_header,
                    timeout=aiohttp.ClientTimeout(total=120),
                ) as response:
                    if response.ok:
                        data = await response.json()
                        activity.logger.info(
                            f"Successfully loaded chunk {chunk_idx}: {response.status}"
                        )
                        results.append(
                            {
                                "chunk": chunk_idx,
                                "status": "success",
                                "payload_count": len(chunk),
                                "response": data,
                            }
                        )
                    else:
                        error_text = await response.text()
                        activity.logger.error(
                            f"Failed to load chunk {chunk_idx}: {response.status} - {error_text}"
                        )
                        results.append(
                            {
                                "chunk": chunk_idx,
                                "status": "error",
                                "payload_count": len(chunk),
                                "status_code": response.status,
                                "error": error_text,
                            }
                        )
            except Exception as e:
                activity.logger.error(
                    f"Exception loading chunk {chunk_idx}: {e}", exc_info=True
                )
                results.append(
                    {
                        "chunk": chunk_idx,
                        "status": "exception",
                        "payload_count": len(chunk),
                        "error": str(e),
                    }
                )

    # Count successes and failures
    successful_chunks = sum(1 for r in results if r["status"] == "success")
    total_payloads_loaded = sum(
        r["payload_count"] for r in results if r["status"] == "success"
    )

    activity.logger.info(
        f"Load complete: {successful_chunks}/{len(payload_chunks)} chunks successful, "
        f"{total_payloads_loaded}/{len(load_data.mc_payloads)} payloads loaded"
    )

    return {
        "status": "submitted_to_migration_center",
        "total_payloads": len(load_data.mc_payloads),
        "total_chunks": len(payload_chunks),
        "successful_chunks": successful_chunks,
        "total_payloads_loaded": total_payloads_loaded,
        "results": results,
    }
