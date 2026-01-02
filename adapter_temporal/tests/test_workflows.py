"""Tests for adapter_temporal workflows."""
import sys
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from temporalio.testing import WorkflowEnvironment

# Add parent directory to path for imports
parent_dir = Path(__file__).parent.parent.parent
if str(parent_dir) not in sys.path:
    sys.path.insert(0, str(parent_dir))

from adapter_temporal.orchestration_workflow import (
    AdapterTransformWorkflow,
    TemporalAdapterWorkflow,
)
from adapter_temporal.workflow_dataclasses import (
    IdentifiedItem,
    InventoryInput,
    LoadWorkflowData,
    TransformedPayloads,
    TransformWorkflowData,
)


class TestTemporalAdapterWorkflow:
    """Tests for TemporalAdapterWorkflow (main workflow)."""

    @pytest.mark.asyncio
    async def test_temporal_adapter_workflow_full_flow(self):
        """Test main workflow processes items successfully."""
        async with await WorkflowEnvironment.start_time_skipping() as env:
            # Mock activities
            async def mock_call_extract_api():
                return [
                    {"headline": "Story 1", "url": "https://example.com/1"},
                    {"headline": "Story 2", "url": "https://example.com/2"},
                ]

            async def mock_identify_extract_item(item, org, env, website):
                return {
                    "ans_id": f"ANS{item.get('headline', 'unknown')[:5]}",
                    "arc_xp_type": "story",
                    "converter_name": "StoryConverter",
                    "content": item,
                }

            async def mock_add_update_inventory(inventory_data):
                return None

            # Register activities
            env.register_activity_implementation(mock_call_extract_api)
            env.register_activity_implementation(mock_identify_extract_item)
            env.register_activity_implementation(mock_add_update_inventory)

            # Execute workflow
            result = await env.execute_workflow(
                TemporalAdapterWorkflow.run,
                id="test-workflow",
                task_queue="test-task-queue",
            )

            assert len(result) == 2

    @pytest.mark.asyncio
    async def test_temporal_adapter_workflow_skips_failed_identification(self):
        """Test workflow continues when identification fails."""
        async with await WorkflowEnvironment.start_time_skipping() as env:
            async def mock_call_extract_api():
                return [
                    {"headline": "Story 1", "url": "https://example.com/1"},
                    {"headline": "Story 2", "url": "https://example.com/2"},
                ]

            async def mock_identify_extract_item(item, org, env, website):
                # First item fails, second succeeds
                if "Story 1" in item.get("headline", ""):
                    return None
                return {
                    "ans_id": "ANS123",
                    "arc_xp_type": "story",
                    "converter_name": "StoryConverter",
                    "content": item,
                }

            async def mock_add_update_inventory(inventory_data):
                return None

            env.register_activity_implementation(mock_call_extract_api)
            env.register_activity_implementation(mock_identify_extract_item)
            env.register_activity_implementation(mock_add_update_inventory)

            result = await env.execute_workflow(
                TemporalAdapterWorkflow.run,
                id="test-workflow",
                task_queue="test-task-queue",
            )

            # Should still return all items from extract
            assert len(result) == 2

    @pytest.mark.asyncio
    async def test_temporal_adapter_workflow_processes_all_items(self):
        """Test workflow processes all items in the extract result."""
        async with await WorkflowEnvironment.start_time_skipping() as env:
            extract_items = [
                {"headline": f"Story {i}", "url": f"https://example.com/{i}"}
                for i in range(5)
            ]

            async def mock_call_extract_api():
                return extract_items

            async def mock_identify_extract_item(item, org, env, website):
                return {
                    "ans_id": f"ANS{item.get('headline', '')[:5]}",
                    "arc_xp_type": "story",
                    "converter_name": "StoryConverter",
                    "content": item,
                }

            async def mock_add_update_inventory(inventory_data):
                return None

            env.register_activity_implementation(mock_call_extract_api)
            env.register_activity_implementation(mock_identify_extract_item)
            env.register_activity_implementation(mock_add_update_inventory)

            result = await env.execute_workflow(
                TemporalAdapterWorkflow.run,
                id="test-workflow",
                task_queue="test-task-queue",
            )

            assert len(result) == 5


class TestAdapterTransformWorkflow:
    """Tests for AdapterTransformWorkflow (child workflow)."""

    @pytest.mark.asyncio
    async def test_adapter_transform_workflow_success(self, sample_transform_workflow_data):
        """Test transformation workflow completes successfully."""
        async with await WorkflowEnvironment.start_time_skipping() as env:
            async def mock_transform_content_item(workflow_data):
                return TransformedPayloads(
                    mc_payload={"ANS": {"_id": "TEST123"}, "arcAdditionalProperties": {}},
                    image_sources=None,
                )

            async def mock_add_update_inventory(inventory_data):
                return None

            async def mock_load_to_arcxp(load_data):
                return {
                    "status": "submitted_to_migration_center",
                    "total_payloads": 1,
                    "total_chunks": 1,
                    "successful_chunks": 1,
                    "total_payloads_loaded": 1,
                    "results": [],
                }

            env.register_activity_implementation(mock_transform_content_item)
            env.register_activity_implementation(mock_add_update_inventory)
            env.register_activity_implementation(mock_load_to_arcxp)

            result = await env.execute_workflow(
                AdapterTransformWorkflow.run,
                sample_transform_workflow_data,
                id="test-transform-workflow",
                task_queue="test-task-queue",
            )

            assert result["status"] == "transformed_and_submitted_to_migration_center"
            assert result["ans_id"] == sample_transform_workflow_data.identified_item.ans_id
            assert len(result["mc_payloads"]) == 1

    @pytest.mark.asyncio
    async def test_adapter_transform_workflow_handles_transformation_error(
        self, sample_transform_workflow_data
    ):
        """Test workflow handles transformation failure gracefully."""
        async with await WorkflowEnvironment.start_time_skipping() as env:
            async def mock_transform_content_item(workflow_data):
                return None  # Transformation failed

            async def mock_add_update_inventory(inventory_data):
                return None

            env.register_activity_implementation(mock_transform_content_item)
            env.register_activity_implementation(mock_add_update_inventory)

            result = await env.execute_workflow(
                AdapterTransformWorkflow.run,
                sample_transform_workflow_data,
                id="test-transform-workflow",
                task_queue="test-task-queue",
            )

            assert result["status"] == "failed"
            assert result["ans_id"] == sample_transform_workflow_data.identified_item.ans_id
            assert result["mc_payloads"] == []

    @pytest.mark.asyncio
    async def test_adapter_transform_workflow_transforms_images(
        self, sample_transform_workflow_data
    ):
        """Test workflow transforms images asynchronously."""
        async with await WorkflowEnvironment.start_time_skipping() as env:
            async def mock_transform_content_item(workflow_data):
                return TransformedPayloads(
                    mc_payload={"ANS": {"_id": "STORY123"}, "arcAdditionalProperties": {}},
                    image_sources=[{"url": "https://example.com/image1.jpg"}],
                )

            async def mock_transform_image_item(image_data):
                return {
                    "ANS": {"_id": "IMAGE123", "type": "image"},
                    "arcAdditionalProperties": {},
                }

            async def mock_add_update_inventory(inventory_data):
                return None

            async def mock_load_to_arcxp(load_data):
                return {
                    "status": "submitted_to_migration_center",
                    "total_payloads": 2,
                    "total_chunks": 1,
                    "successful_chunks": 1,
                    "total_payloads_loaded": 2,
                    "results": [],
                }

            env.register_activity_implementation(mock_transform_content_item)
            env.register_activity_implementation(mock_transform_image_item)
            env.register_activity_implementation(mock_add_update_inventory)
            env.register_activity_implementation(mock_load_to_arcxp)

            result = await env.execute_workflow(
                AdapterTransformWorkflow.run,
                sample_transform_workflow_data,
                id="test-transform-workflow",
                task_queue="test-task-queue",
            )

            assert result["status"] == "transformed_and_submitted_to_migration_center"
            # Images should be first, then story
            assert len(result["mc_payloads"]) == 2
            assert result["mc_payloads"][0]["ANS"]["_id"] == "IMAGE123"
            assert result["mc_payloads"][1]["ANS"]["_id"] == "STORY123"

    @pytest.mark.asyncio
    async def test_adapter_transform_workflow_multiple_images(
        self, sample_transform_workflow_data
    ):
        """Test workflow handles multiple images correctly."""
        async with await WorkflowEnvironment.start_time_skipping() as env:
            async def mock_transform_content_item(workflow_data):
                return TransformedPayloads(
                    mc_payload={"ANS": {"_id": "STORY123"}, "arcAdditionalProperties": {}},
                    image_sources=[
                        {"url": "https://example.com/image1.jpg"},
                        {"url": "https://example.com/image2.jpg"},
                        {"url": "https://example.com/image3.jpg"},
                    ],
                )

            async def mock_transform_image_item(image_data):
                image_id = image_data.url.split("/")[-1].replace(".jpg", "").upper()
                return {
                    "ANS": {"_id": f"{image_id}123", "type": "image"},
                    "arcAdditionalProperties": {},
                }

            async def mock_add_update_inventory(inventory_data):
                return None

            async def mock_load_to_arcxp(load_data):
                return {
                    "status": "submitted_to_migration_center",
                    "total_payloads": 4,  # 3 images + 1 story
                    "total_chunks": 1,
                    "successful_chunks": 1,
                    "total_payloads_loaded": 4,
                    "results": [],
                }

            env.register_activity_implementation(mock_transform_content_item)
            env.register_activity_implementation(mock_transform_image_item)
            env.register_activity_implementation(mock_add_update_inventory)
            env.register_activity_implementation(mock_load_to_arcxp)

            result = await env.execute_workflow(
                AdapterTransformWorkflow.run,
                sample_transform_workflow_data,
                id="test-transform-workflow",
                task_queue="test-task-queue",
            )

            assert len(result["mc_payloads"]) == 4
            # First 3 should be images, last should be story
            assert result["mc_payloads"][3]["ANS"]["_id"] == "STORY123"

    @pytest.mark.asyncio
    async def test_adapter_transform_workflow_inventory_updates(
        self, sample_transform_workflow_data
    ):
        """Test all inventory status updates are called."""
        async with await WorkflowEnvironment.start_time_skipping() as env:
            inventory_calls = []

            async def mock_transform_content_item(workflow_data):
                return TransformedPayloads(
                    mc_payload={"ANS": {"_id": "TEST123"}, "arcAdditionalProperties": {}},
                    image_sources=None,
                )

            async def mock_add_update_inventory(inventory_data):
                inventory_calls.append(inventory_data.message)
                return None

            async def mock_load_to_arcxp(load_data):
                return {
                    "status": "submitted_to_migration_center",
                    "total_payloads": 1,
                    "total_chunks": 1,
                    "successful_chunks": 1,
                    "total_payloads_loaded": 1,
                    "results": [],
                }

            env.register_activity_implementation(mock_transform_content_item)
            env.register_activity_implementation(mock_add_update_inventory)
            env.register_activity_implementation(mock_load_to_arcxp)

            await env.execute_workflow(
                AdapterTransformWorkflow.run,
                sample_transform_workflow_data,
                id="test-transform-workflow",
                task_queue="test-task-queue",
            )

            # Should have "transformed" and "transformed_and_submitted_to_migration_center"
            assert "transformed" in inventory_calls
            assert "transformed_and_submitted_to_migration_center" in inventory_calls

    @pytest.mark.asyncio
    async def test_adapter_transform_workflow_loads_to_arcxp(
        self, sample_transform_workflow_data
    ):
        """Test load activity is called with correct data."""
        async with await WorkflowEnvironment.start_time_skipping() as env:
            load_data_captured = None

            async def mock_transform_content_item(workflow_data):
                return TransformedPayloads(
                    mc_payload={"ANS": {"_id": "TEST123"}, "arcAdditionalProperties": {}},
                    image_sources=None,
                )

            async def mock_add_update_inventory(inventory_data):
                return None

            async def mock_load_to_arcxp(load_data):
                nonlocal load_data_captured
                load_data_captured = load_data
                return {
                    "status": "submitted_to_migration_center",
                    "total_payloads": 1,
                    "total_chunks": 1,
                    "successful_chunks": 1,
                    "total_payloads_loaded": 1,
                    "results": [],
                }

            env.register_activity_implementation(mock_transform_content_item)
            env.register_activity_implementation(mock_add_update_inventory)
            env.register_activity_implementation(mock_load_to_arcxp)

            await env.execute_workflow(
                AdapterTransformWorkflow.run,
                sample_transform_workflow_data,
                id="test-transform-workflow",
                task_queue="test-task-queue",
            )

            assert load_data_captured is not None
            assert isinstance(load_data_captured, LoadWorkflowData)
            assert load_data_captured.org == sample_transform_workflow_data.org
            assert load_data_captured.env == sample_transform_workflow_data.env
            assert load_data_captured.website == sample_transform_workflow_data.website
            assert load_data_captured.story_arc_id == sample_transform_workflow_data.identified_item.ans_id
            assert len(load_data_captured.mc_payloads) == 1

    @pytest.mark.asyncio
    async def test_adapter_transform_workflow_no_images(
        self, sample_transform_workflow_data
    ):
        """Test workflow works when no images are present."""
        async with await WorkflowEnvironment.start_time_skipping() as env:
            async def mock_transform_content_item(workflow_data):
                return TransformedPayloads(
                    mc_payload={"ANS": {"_id": "TEST123"}, "arcAdditionalProperties": {}},
                    image_sources=None,  # No images
                )

            async def mock_add_update_inventory(inventory_data):
                return None

            async def mock_load_to_arcxp(load_data):
                return {
                    "status": "submitted_to_migration_center",
                    "total_payloads": 1,
                    "total_chunks": 1,
                    "successful_chunks": 1,
                    "total_payloads_loaded": 1,
                    "results": [],
                }

            env.register_activity_implementation(mock_transform_content_item)
            env.register_activity_implementation(mock_add_update_inventory)
            env.register_activity_implementation(mock_load_to_arcxp)

            result = await env.execute_workflow(
                AdapterTransformWorkflow.run,
                sample_transform_workflow_data,
                id="test-transform-workflow",
                task_queue="test-task-queue",
            )

            assert result["status"] == "transformed_and_submitted_to_migration_center"
            assert len(result["mc_payloads"]) == 1  # Only story, no images

