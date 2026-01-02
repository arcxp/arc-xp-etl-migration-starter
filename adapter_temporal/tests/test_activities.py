"""Tests for adapter_temporal activities."""
import json
import sys
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

# Add parent directory to path for imports
parent_dir = Path(__file__).parent.parent.parent
if str(parent_dir) not in sys.path:
    sys.path.insert(0, str(parent_dir))

from adapter_temporal.activities import (
    add_update_inventory,
    call_extract_api,
    identify_extract_item,
    load_to_arcxp,
    transform_content_item,
    transform_image_item,
)
from adapter_temporal.workflow_dataclasses import (
    IdentifiedItem,
    ImageData,
    InventoryInput,
    LoadWorkflowData,
    TransformWorkflowData,
)


class TestCallExtractApi:
    """Tests for call_extract_api activity."""

    @pytest.mark.asyncio
    @patch("adapter_temporal.activities.aiohttp.ClientSession")
    async def test_call_extract_api_success(self, mock_client_session, mock_aiohttp_response):
        """Test successful API call returns data."""
        mock_aiohttp_response.json = AsyncMock(return_value=[{"headline": "Test Story"}])
        mock_aiohttp_response.ok = True
        
        mock_get = AsyncMock()
        mock_get.__aenter__ = AsyncMock(return_value=mock_aiohttp_response)
        mock_get.__aexit__ = AsyncMock(return_value=None)
        
        mock_session = AsyncMock()
        mock_session.get = MagicMock(return_value=mock_get)
        mock_session.__aenter__ = AsyncMock(return_value=mock_session)
        mock_session.__aexit__ = AsyncMock(return_value=None)
        
        mock_client_session.return_value = mock_session
        
        result = await call_extract_api()
        
        assert result == [{"headline": "Test Story"}]

    @pytest.mark.asyncio
    @patch("adapter_temporal.activities.aiohttp.ClientSession")
    async def test_call_extract_api_error_status(self, mock_client_session):
        """Test API call with error status returns empty list."""
        mock_response = AsyncMock()
        mock_response.ok = False
        mock_response.status = 500
        mock_response.text = AsyncMock(return_value="Internal Server Error")
        
        mock_get = AsyncMock()
        mock_get.__aenter__ = AsyncMock(return_value=mock_response)
        mock_get.__aexit__ = AsyncMock(return_value=None)
        
        mock_session = AsyncMock()
        mock_session.get = MagicMock(return_value=mock_get)
        mock_session.__aenter__ = AsyncMock(return_value=mock_session)
        mock_session.__aexit__ = AsyncMock(return_value=None)
        
        mock_client_session.return_value = mock_session
        
        result = await call_extract_api()
        
        assert result == []

    @pytest.mark.asyncio
    @patch("adapter_temporal.activities.aiohttp.ClientSession")
    async def test_call_extract_api_exception(self, mock_client_session):
        """Test API call exception is re-raised."""
        mock_client_session.return_value.__aenter__.side_effect = Exception("Connection error")
        
        with pytest.raises(Exception, match="Connection error"):
            await call_extract_api()


class TestIdentifyExtractItem:
    """Tests for identify_extract_item activity."""

    @pytest.mark.asyncio
    @patch("adapter_temporal.activities.Client.connect")
    @patch("adapter_temporal.activities.asyncio.to_thread")
    async def test_identify_extract_item_success(
        self, mock_to_thread, mock_client_connect, sample_source_content, sample_identified_item_dict, mock_temporal_client
    ):
        """Test successful identification returns dict."""
        mock_to_thread.return_value = sample_identified_item_dict
        mock_client_connect.return_value = mock_temporal_client
        
        result = await identify_extract_item(sample_source_content, "testorg", "sandbox", "testwebsite")
        
        assert result["ans_id"] == sample_identified_item_dict["ans_id"]
        assert result["arc_xp_type"] == sample_identified_item_dict["arc_xp_type"]
        assert result["converter_name"] == sample_identified_item_dict["converter_name"]
        mock_temporal_client.start_workflow.assert_called_once()

    @pytest.mark.asyncio
    @patch("adapter_temporal.activities.asyncio.to_thread")
    async def test_identify_extract_item_converts_to_dataclass(
        self, mock_to_thread, sample_source_content, sample_identified_item_dict
    ):
        """Test dict is converted to IdentifiedItem dataclass."""
        mock_to_thread.return_value = sample_identified_item_dict
        
        with patch("adapter_temporal.activities.Client.connect") as mock_connect:
            mock_client = AsyncMock()
            mock_handle = MagicMock()
            mock_handle.id = "test-id"
            mock_client.start_workflow = AsyncMock(return_value=mock_handle)
            mock_connect.return_value = mock_client
            
            result = await identify_extract_item(sample_source_content, "testorg")
            
            # Verify the result contains the expected fields
            assert "ans_id" in result
            assert "arc_xp_type" in result
            assert "converter_name" in result
            assert "content" in result

    @pytest.mark.asyncio
    @patch("adapter_temporal.activities.asyncio.to_thread")
    async def test_identify_extract_item_error_returns_none(
        self, mock_to_thread, sample_source_content
    ):
        """Test identification error returns None and logs source content."""
        mock_to_thread.side_effect = Exception("Identification failed")
        
        result = await identify_extract_item(sample_source_content, "testorg")
        
        assert result is None

    @pytest.mark.asyncio
    @patch("adapter_temporal.activities.get_temporal_client")
    @patch("adapter_temporal.activities.asyncio.to_thread")
    async def test_identify_extract_item_starts_child_workflow(
        self, mock_to_thread, mock_get_client, sample_source_content, sample_identified_item_dict, mock_temporal_client
    ):
        """Test child workflow is started with correct data."""
        mock_to_thread.return_value = sample_identified_item_dict
        mock_get_client.return_value = mock_temporal_client
        
        await identify_extract_item(sample_source_content, "testorg", "sandbox", "testwebsite")
        
        # Verify workflow was started
        mock_temporal_client.start_workflow.assert_called_once()
        call_args = mock_temporal_client.start_workflow.call_args
        workflow_data = call_args[0][1]  # Second positional arg
        
        assert isinstance(workflow_data, TransformWorkflowData)
        assert workflow_data.org == "testorg"
        assert workflow_data.env == "sandbox"
        assert workflow_data.website == "testwebsite"
        assert workflow_data.identified_item.ans_id == sample_identified_item_dict["ans_id"]


class TestTransformContentItem:
    """Tests for transform_content_item activity."""

    @pytest.mark.asyncio
    @patch("adapter_temporal.activities.asyncio.to_thread")
    async def test_transform_content_item_story(
        self, mock_to_thread, sample_transform_workflow_data
    ):
        """Test story conversion works."""
        # Mock converter
        mock_converter = MagicMock()
        mock_converter.mc = {"ANS": {"_id": "TEST123"}, "arcAdditionalProperties": {}}
        mock_converter.images_to_convert = []
        mock_to_thread.return_value = mock_converter
        
        result = await transform_content_item(sample_transform_workflow_data)
        
        assert result is not None
        assert result.mc_payload == mock_converter.mc
        assert result.image_sources is None

    @pytest.mark.asyncio
    @patch("adapter_temporal.activities.asyncio.to_thread")
    async def test_transform_content_item_with_images(
        self, mock_to_thread, sample_transform_workflow_data
    ):
        """Test story conversion with images."""
        mock_converter = MagicMock()
        mock_converter.mc = {"ANS": {"_id": "TEST123"}, "arcAdditionalProperties": {}}
        mock_converter.images_to_convert = [{"url": "https://example.com/image.jpg"}]
        mock_to_thread.return_value = mock_converter
        
        result = await transform_content_item(sample_transform_workflow_data)
        
        assert result is not None
        assert result.image_sources == [{"url": "https://example.com/image.jpg"}]

    @pytest.mark.asyncio
    @patch("adapter_temporal.activities.asyncio.to_thread")
    async def test_transform_content_item_returns_none_on_error(
        self, mock_to_thread, sample_transform_workflow_data
    ):
        """Test returns None on conversion error."""
        mock_to_thread.side_effect = Exception("Conversion failed")
        
        result = await transform_content_item(sample_transform_workflow_data)
        
        assert result is None


class TestTransformImageItem:
    """Tests for transform_image_item activity."""

    @pytest.mark.asyncio
    @patch("adapter_temporal.activities.asyncio.to_thread")
    async def test_transform_image_item(
        self, mock_to_thread, sample_image_data
    ):
        """Test image conversion works."""
        mock_converter = MagicMock()
        mock_converter.ans = {"_id": "IMAGE123", "type": "image"}
        mock_to_thread.return_value = mock_converter
        
        result = await transform_image_item(sample_image_data)
        
        assert result["ANS"] == mock_converter.ans
        assert result["arcAdditionalProperties"] == {}

    @pytest.mark.asyncio
    @patch("adapter_temporal.activities.asyncio.to_thread")
    async def test_transform_image_item_error(
        self, mock_to_thread, sample_image_data
    ):
        """Test image conversion error is re-raised."""
        mock_to_thread.side_effect = Exception("Image conversion failed")
        
        with pytest.raises(Exception, match="Image conversion failed"):
            await transform_image_item(sample_image_data)


class TestLoadToArcxp:
    """Tests for load_to_arcxp activity."""

    @pytest.mark.asyncio
    @patch("adapter_temporal.activities.config")
    @patch("adapter_temporal.activities.aiohttp.ClientSession")
    async def test_load_to_arcxp_single_chunk(
        self, mock_session, mock_config, sample_load_workflow_data
    ):
        """Test loading single chunk (≤50 items)."""
        mock_config.return_value = "test-token"
        
        mock_response = AsyncMock()
        mock_response.ok = True
        mock_response.status = 200
        mock_response.json = AsyncMock(return_value={"status": "success"})
        
        mock_post = AsyncMock()
        mock_post.__aenter__ = AsyncMock(return_value=mock_response)
        mock_post.__aexit__ = AsyncMock(return_value=None)
        
        mock_session_instance = AsyncMock()
        mock_session_instance.post = MagicMock(return_value=mock_post)
        mock_session_instance.__aenter__ = AsyncMock(return_value=mock_session_instance)
        mock_session_instance.__aexit__ = AsyncMock(return_value=None)
        mock_session.return_value = mock_session_instance
        
        result = await load_to_arcxp(sample_load_workflow_data)
        
        assert result["status"] == "submitted_to_migration_center"
        assert result["total_payloads"] == 2
        assert result["total_chunks"] == 1
        assert result["successful_chunks"] == 1

    @pytest.mark.asyncio
    @patch("adapter_temporal.activities.config")
    @patch("adapter_temporal.activities.aiohttp.ClientSession")
    async def test_load_to_arcxp_chunks_payloads(
        self, mock_session, mock_config
    ):
        """Test payloads are chunked when >50 items."""
        mock_config.return_value = "test-token"
        
        # Create 75 payloads (should be split into 2 chunks)
        large_load_data = LoadWorkflowData(
            mc_payloads=[{"ANS": {"_id": f"ITEM{i}"}} for i in range(75)],
            org="testorg",
            env="sandbox",
            website="testwebsite",
            story_arc_id="STORY123",
        )
        
        mock_response = AsyncMock()
        mock_response.ok = True
        mock_response.status = 200
        mock_response.json = AsyncMock(return_value={"status": "success"})
        
        mock_post = AsyncMock()
        mock_post.__aenter__ = AsyncMock(return_value=mock_response)
        mock_post.__aexit__ = AsyncMock(return_value=None)
        
        mock_session_instance = AsyncMock()
        mock_session_instance.post = MagicMock(return_value=mock_post)
        mock_session_instance.__aenter__ = AsyncMock(return_value=mock_session_instance)
        mock_session_instance.__aexit__ = AsyncMock(return_value=None)
        mock_session.return_value = mock_session_instance
        
        result = await load_to_arcxp(large_load_data)
        
        assert result["total_payloads"] == 75
        assert result["total_chunks"] == 2
        assert result["successful_chunks"] == 2

    @pytest.mark.asyncio
    @patch("adapter_temporal.activities.config")
    @patch("adapter_temporal.activities.aiohttp.ClientSession")
    async def test_load_to_arcxp_error_handling(
        self, mock_session, mock_config, sample_load_workflow_data
    ):
        """Test error handling per chunk."""
        mock_config.return_value = "test-token"
        
        mock_response = AsyncMock()
        mock_response.ok = False
        mock_response.status = 500
        mock_response.text = AsyncMock(return_value="Server Error")
        
        mock_post = AsyncMock()
        mock_post.__aenter__ = AsyncMock(return_value=mock_response)
        mock_post.__aexit__ = AsyncMock(return_value=None)
        
        mock_session_instance = AsyncMock()
        mock_session_instance.post = MagicMock(return_value=mock_post)
        mock_session_instance.__aenter__ = AsyncMock(return_value=mock_session_instance)
        mock_session_instance.__aexit__ = AsyncMock(return_value=None)
        mock_session.return_value = mock_session_instance
        
        result = await load_to_arcxp(sample_load_workflow_data)
        
        assert result["status"] == "submitted_to_migration_center"
        assert result["successful_chunks"] == 0
        assert len(result["results"]) == 1
        assert result["results"][0]["status"] == "error"

    @pytest.mark.asyncio
    @patch("adapter_temporal.activities.config")
    async def test_load_to_arcxp_missing_token(
        self, mock_config, sample_load_workflow_data
    ):
        """Test missing bearer token raises error."""
        mock_config.return_value = ""
        
        with pytest.raises(ValueError, match="BEARER_TOKEN"):
            await load_to_arcxp(sample_load_workflow_data)

    @pytest.mark.asyncio
    @patch("adapter_temporal.activities.config")
    @patch("adapter_temporal.activities.aiohttp.ClientSession")
    async def test_load_to_arcxp_sandbox_org_formatting(
        self, mock_session, mock_config
    ):
        """Test sandbox org formatting adds prefix."""
        mock_config.return_value = "test-token"
        
        load_data = LoadWorkflowData(
            mc_payloads=[{"ANS": {"_id": "TEST"}}],
            org="testorg",
            env="sandbox",
            website="testwebsite",
            story_arc_id="STORY123",
        )
        
        mock_response = AsyncMock()
        mock_response.ok = True
        mock_response.status = 200
        mock_response.json = AsyncMock(return_value={"status": "success"})
        
        mock_post = AsyncMock()
        mock_post.__aenter__ = AsyncMock(return_value=mock_response)
        mock_post.__aexit__ = AsyncMock(return_value=None)
        
        mock_session_instance = AsyncMock()
        mock_session_instance.post = MagicMock(return_value=mock_post)
        mock_session_instance.__aenter__ = AsyncMock(return_value=mock_session_instance)
        mock_session_instance.__aexit__ = AsyncMock(return_value=None)
        mock_session.return_value = mock_session_instance
        
        await load_to_arcxp(load_data)
        
        # Verify the URL includes sandbox prefix
        call_args = mock_session_instance.post.call_args
        assert "api.sandbox.testorg.arcpublishing.com" in str(call_args)


class TestAddUpdateInventory:
    """Tests for add_update_inventory activity."""

    @pytest.mark.asyncio
    @patch("adapter_temporal.activities.asyncio.to_thread")
    async def test_add_update_inventory(
        self, mock_to_thread, sample_inventory_input
    ):
        """Test inventory update works."""
        mock_to_thread.return_value = None
        
        await add_update_inventory(sample_inventory_input)
        
        mock_to_thread.assert_called_once()
        # The function unpacks InventoryInput: _sync_add_update_inventory(identified_content, env, message)
        call_args = mock_to_thread.call_args[0]
        assert call_args[0] is not None  # Function reference (_sync_add_update_inventory)
        assert isinstance(call_args[1], IdentifiedItem)  # identified_content
        assert call_args[2] == "sandbox"  # env
        assert call_args[3] == "inventoried"  # message

    @pytest.mark.asyncio
    @patch("adapter_temporal.activities.asyncio.to_thread")
    async def test_add_update_inventory_error(
        self, mock_to_thread, sample_inventory_input
    ):
        """Test inventory error is re-raised."""
        mock_to_thread.side_effect = Exception("Database error")
        
        with pytest.raises(Exception, match="Database error"):
            await add_update_inventory(sample_inventory_input)

