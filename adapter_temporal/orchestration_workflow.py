import logging
from dataclasses import dataclass
from datetime import timedelta
from typing import Any, List

from temporalio import workflow
from temporalio.common import RetryPolicy

with workflow.unsafe.imports_passed_through():
    from activities import (add_update_inventory, call_extract_api,
                            identify_extract_item, transform_content_item)


@dataclass
class InventoryInput:
    identified_content: dict
    env: str
    message: str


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
            identified_items.append(identified_content)
            workflow.logger.info(
                f"Item {idx} identified: ans_id={identified_content.get('ans_id', 'unknown')}, type={identified_content.get('arc_xp_type', 'unknown')}"
            )

            # call the third Activity, adding inventory record
            # TODO make org, env, website be variables that come from environment or script arguments
            workflow.logger.info(
                f"Inventorying item {identified_content['ans_id']} {identified_content['arc_xp_type']}"
            )
            inventory_data = InventoryInput(
                identified_content=identified_content,
                env="sandbox",
                message="inventoried",
            )
            await workflow.execute_activity(
                add_update_inventory,
                inventory_data.__dict__,
                start_to_close_timeout=timedelta(seconds=30),
            )
        workflow.logger.info(
            f"Workflow completed. Processed {len(identified_items)} items"
        )
        return extract_result


@workflow.defn
class AdapterTransformWorkflow:
    @workflow.run
    async def run(self, workflow_data: dict) -> dict:
        # Set up logging
        logging.basicConfig(level=logging.INFO)

        # Unpack the workflow data
        org = workflow_data["org"]
        env = workflow_data["env"]
        website = workflow_data["website"]
        identified_item = workflow_data["identified_item"]

        workflow.logger.info(
            f"Starting AdapterTransformWorkflow for ans_id: {identified_item.get('ans_id', 'unknown')}"
        )
        workflow.logger.info(
            f"Content type: {identified_item.get('arc_xp_type', 'unknown')}, Converter: {identified_item.get('converter_name', 'unknown')}"
        )

        # Transform content using the appropriate converter
        workflow.logger.info(f"Calling transform_content_item activity")
        transformed_payloads = await workflow.execute_activity(
            transform_content_item,
            workflow_data,
            start_to_close_timeout=timedelta(minutes=10),
        )
        
        workflow.logger.info(
            f"Successfully transformed {identified_item.get('ans_id', 'unknown')}. "
            f"Images to convert: {len(transformed_payloads.image_sources) if transformed_payloads.image_sources else 0}"
        )

        # TODO: Add loading activity here
        # - Load content to Arc XP

        return {
            "status": "transformed",
            "ans_id": identified_item.get("ans_id"),
            "transformed_payloads": transformed_payloads.__dict__,
        }
