import asyncio
import json
import logging
from dataclasses import dataclass
from datetime import timedelta
from typing import Any, List

from decouple import config
from temporalio import workflow

with workflow.unsafe.imports_passed_through():
    from adapter_temporal.activities import (add_update_inventory,
                                             call_extract_api,
                                             identify_extract_item,
                                             load_to_arcxp,
                                             transform_content_item,
                                             transform_image_item)
    from adapter_temporal.workflow_dataclasses import (IdentifiedItem,
                                                       ImageData,
                                                       InventoryInput,
                                                       LoadWorkflowData,
                                                       TransformWorkflowData)

ENV = config("ENV", "undefined")


@workflow.defn
class TemporalAdapterWorkflow:
    @workflow.run
    async def run(self) -> List:
        workflow.logger.info("Starting TemporalAdapterWorkflow")

        # Call the first Activity: Extract data from fake-news api
        workflow.logger.info("Calling extract API activity")
        extract_result = await workflow.execute_activity(
            call_extract_api,
            start_to_close_timeout=timedelta(seconds=15),
        )
        workflow.logger.info(f"Extract API returned {len(extract_result)} items")

        # Call the second Activity, passing the result of the first
        identified_items = []
        for idx, item in enumerate(extract_result, 1):
            workflow.logger.info(f"Identifying item {idx}/{len(extract_result)}")
            identified_content = await workflow.execute_activity(
                identify_extract_item,
                item,  # Data passed here
                schedule_to_close_timeout=timedelta(minutes=5),
            )

            # Check if identification failed (returned None)
            if identified_content is None:
                workflow.logger.error(
                    f"Failed to identify item {idx}/{len(extract_result)}. "
                    f"Skipping this item and continuing with next."
                )
                # Log source content since we can't write to database without ans_id
                workflow.logger.error(
                    f"Source content that failed identification: {json.dumps(item, indent=2)}"
                )
                continue  # Skip to next item without processing further

            identified_items.append(identified_content)

            # Convert dict to IdentifiedItem dataclass
            identified_item = IdentifiedItem(
                ans_id=identified_content.get("ans_id", ""),
                arc_xp_type=identified_content.get("arc_xp_type", ""),
                converter_name=identified_content.get("converter_name", ""),
                content=identified_content.get("content", {}),
            )
            # Update inventory database with identified item status
            workflow.logger.info(
                f"Inventorying identified item {idx}: {identified_item.ans_id} {identified_item.arc_xp_type}"
            )
            inventory_data = InventoryInput(
                identified_content=identified_item,
                env=ENV,
                message="inventoried",
            )
            await workflow.execute_activity(
                add_update_inventory,
                inventory_data,
                start_to_close_timeout=timedelta(seconds=30),
            )
        workflow.logger.info(
            f"Workflow completed. Processed {len(identified_items)} items"
        )
        return extract_result


@workflow.defn
class AdapterTransformWorkflow:
    @workflow.run
    async def run(self, workflow_data: TransformWorkflowData) -> dict:
        # Set up logging
        logging.basicConfig(level=logging.INFO)

        workflow.logger.info(
            f"Starting AdapterTransformWorkflow for ans_id: {workflow_data.identified_item.ans_id}"
        )
        workflow.logger.info(
            f"Content type: {workflow_data.identified_item.arc_xp_type}, Converter: {workflow_data.identified_item.converter_name}"
        )

        mc_payloads = []
        # Transform content using the appropriate converter
        workflow.logger.info("Calling transform_content_item activity")
        transformed_story = await workflow.execute_activity(
            transform_content_item,
            workflow_data,
            start_to_close_timeout=timedelta(minutes=10),
        )

        # Check if story conversion failed (returned None)
        if transformed_story is None:
            workflow.logger.error(
                f"Failed to transform story {workflow_data.identified_item.ans_id}. "
                f"Skipping this item and continuing with next."
            )
            # Log source content since we may not be able to write to database
            workflow.logger.error(
                f"Source content that failed transformation: {json.dumps(workflow_data.identified_item.content, indent=2)}"
            )
            # Try to update inventory with error message (may fail if ans_id is missing)
            try:
                error_inventory = InventoryInput(
                    identified_content=workflow_data.identified_item,
                    env=workflow_data.env,
                    message="transformation_failed",
                )
                await workflow.execute_activity(
                    add_update_inventory,
                    error_inventory,
                    start_to_close_timeout=timedelta(seconds=30),
                )
            except Exception as inv_error:
                workflow.logger.warning(
                    f"Could not write inventory record for failed transformation: {inv_error}"
                )
            # Return early - don't process images or add to mc_payloads
            return {
                "status": "failed",
                "ans_id": workflow_data.identified_item.ans_id,
                "mc_payloads": [],
            }

        mc_payloads.append(transformed_story.mc_payload)

        # Call inventory activity with message of "transformed"
        workflow.logger.info(
            f"Inventorying transformed item {workflow_data.identified_item.ans_id}"
        )
        transformed_inventory = InventoryInput(
            identified_content=workflow_data.identified_item,
            env=workflow_data.env,
            message="transformed",
        )
        await workflow.execute_activity(
            add_update_inventory,
            transformed_inventory,
            start_to_close_timeout=timedelta(seconds=30),
        )

        workflow.logger.info(
            f"Successfully transformed {workflow_data.identified_item.ans_id}. "
            f"Images to convert: {len(transformed_story.image_sources) if transformed_story.image_sources else 0}"
        )

        # Transform images async if there are any to convert
        if transformed_story.image_sources:
            workflow.logger.info(
                f"Converting {len(transformed_story.image_sources)} images asynchronously"
            )
            # Transform each image asynchronously
            image_tasks = []
            for image_source in transformed_story.image_sources:
                image_data = ImageData(
                    org=workflow_data.org,
                    env=workflow_data.env,
                    url=image_source["url"],
                )
                image_tasks.append(
                    workflow.execute_activity(
                        transform_image_item,
                        image_data,
                        start_to_close_timeout=timedelta(minutes=5),
                    )
                )

            # Wait for all image transformations to complete
            image_payloads = await asyncio.gather(*image_tasks)

            # Add image payloads to mc_payloads array (images first, then story)
            mc_payloads = image_payloads + mc_payloads

            workflow.logger.info(f"Successfully converted {len(image_payloads)} images")

        # Load content to Arc XP using Bulk Migration Center API
        # Images are first in mc_payloads, then story
        workflow.logger.info(
            f"Loading {len(mc_payloads)} payloads to Arc XP for story {workflow_data.identified_item.ans_id}"
        )
        load_data = LoadWorkflowData(
            mc_payloads=mc_payloads,
            org=workflow_data.org,
            env=workflow_data.env,
            website=workflow_data.website,
            story_arc_id=workflow_data.identified_item.ans_id,
        )
        load_result = await workflow.execute_activity(
            load_to_arcxp,
            load_data,
            start_to_close_timeout=timedelta(minutes=5),
        )
        # Update inventory with submitted_to_migration_center status
        workflow.logger.info(
            f"Inventorying loaded item {workflow_data.identified_item.ans_id}"
        )
        loaded_inventory = InventoryInput(
            identified_content=workflow_data.identified_item,
            env=workflow_data.env,
            message="transformed_and_submitted_to_migration_center",
        )
        await workflow.execute_activity(
            add_update_inventory,
            loaded_inventory,
            start_to_close_timeout=timedelta(seconds=30),
        )

        return {
            "status": "transformed_and_submitted_to_migration_center",
            "ans_id": workflow_data.identified_item.ans_id,
            "mc_payloads": mc_payloads,
            "load_result": load_result,
        }
