from datetime import timedelta
from typing import Any, List
import logging

from temporalio import workflow
from temporalio.common import RetryPolicy
with workflow.unsafe.imports_passed_through():
    from activities import call_extract_api, identify_extract_item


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
                schedule_to_close_timeout=timedelta(minutes=5)
            )
            identified_items.append(identified_content)
            workflow.logger.info(f"Item {idx} identified: ans_id={identified_content.get('ans_id', 'unknown')}, type={identified_content.get('arc_xp_type', 'unknown')}")
        
        workflow.logger.info(f"Workflow completed. Processed {len(identified_items)} items")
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
        identified_item = workflow_data["identified_item"]
        
        workflow.logger.info(f"Starting AdapterTransformWorkflow for ans_id: {identified_item.get('ans_id', 'unknown')}")
        workflow.logger.info(f"Content type: {identified_item.get('arc_xp_type', 'unknown')}, Converter: {identified_item.get('converter_name', 'unknown')}")

        # TODO: Add transformation activities here
        # - Convert content using the appropriate converter
        # - Load content to Arc XP
        
        return {"status": "transformed", "ans_id": identified_item.get('ans_id')}
