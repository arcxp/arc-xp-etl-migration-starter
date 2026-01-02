"""Pytest fixtures for activity tests."""

import json
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from adapter_temporal.workflow_dataclasses import (IdentifiedItem, ImageData,
                                                   InventoryInput,
                                                   LoadWorkflowData,
                                                   TransformWorkflowData)


@pytest.fixture
def sample_source_content():
    """Sample source content from fake-news API."""
    return {
        "headline": "Test Story",
        "publish_date": "2023-02-07T16:20:23.150067",
        "many_lines_of_content": ["Line 1", "Line 2"],
        "section": "Politics",
        "url": "https://example.com/story",
        "author": "John Doe, Reuters",
        "hero": "https://images.pexels.com/photos/96428/pexels-photo-96428.jpeg",
        "extra_properties": {
            "identifier": "test-123",
            "num_content_elements": 2,
        },
    }


@pytest.fixture
def sample_identified_item_dict():
    """Sample identified item as dictionary."""
    return {
        "ans_id": "TEST1234567890123456789012",
        "arc_xp_type": "story",
        "converter_name": "StoryConverter",
        "content": {
            "headline": "Test Story",
            "publish_date": "2023-02-07T16:20:23.150067",
            "many_lines_of_content": ["Line 1", "Line 2"],
            "section": "Politics",
            "url": "https://example.com/story",
            "author": "John Doe, Reuters",
            "hero": "https://images.pexels.com/photos/96428/pexels-photo-96428.jpeg",
            "extra_properties": {
                "identifier": "test-123",
                "num_content_elements": 2,
            },
        },
    }


@pytest.fixture
def sample_identified_item(sample_identified_item_dict):
    """Sample IdentifiedItem dataclass."""
    return IdentifiedItem(
        ans_id=sample_identified_item_dict["ans_id"],
        arc_xp_type=sample_identified_item_dict["arc_xp_type"],
        converter_name=sample_identified_item_dict["converter_name"],
        content=sample_identified_item_dict["content"],
    )


@pytest.fixture
def sample_transform_workflow_data(sample_identified_item):
    """Sample TransformWorkflowData."""
    return TransformWorkflowData(
        org="testorg",
        env="sandbox",
        website="testwebsite",
        identified_item=sample_identified_item,
    )


@pytest.fixture
def sample_image_data():
    """Sample ImageData."""
    return ImageData(
        org="testorg",
        env="sandbox",
        url="https://images.pexels.com/photos/96428/pexels-photo-96428.jpeg",
    )


@pytest.fixture
def sample_inventory_input(sample_identified_item):
    """Sample InventoryInput."""
    return InventoryInput(
        identified_content=sample_identified_item,
        env="sandbox",
        message="inventoried",
    )


@pytest.fixture
def sample_load_workflow_data():
    """Sample LoadWorkflowData."""
    return LoadWorkflowData(
        mc_payloads=[
            {"ANS": {"_id": "IMAGE123"}, "arcAdditionalProperties": {}},
            {
                "ANS": {"_id": "STORY123"},
                "arcAdditionalProperties": {"story": {"publish": True}},
            },
        ],
        org="testorg",
        env="sandbox",
        website="testwebsite",
        story_arc_id="STORY123",
    )


@pytest.fixture
def mock_aiohttp_response():
    """Mock aiohttp response."""
    response = AsyncMock()
    response.ok = True
    response.status = 200
    response.json = AsyncMock(return_value=[{"headline": "Test"}])
    response.text = AsyncMock(return_value="OK")
    return response


@pytest.fixture
def mock_temporal_client():
    """Mock Temporal client."""
    client = AsyncMock()
    workflow_handle = MagicMock()
    workflow_handle.id = "test-workflow-id"
    client.start_workflow = AsyncMock(return_value=workflow_handle)
    client.connect = AsyncMock(return_value=client)
    return client
