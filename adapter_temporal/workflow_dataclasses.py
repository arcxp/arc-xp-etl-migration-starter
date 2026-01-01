from dataclasses import dataclass
from typing import List, Optional


@dataclass
class TransformedPayloads:
    mc_payload: dict
    image_sources: Optional[List] = None


@dataclass
class IdentifiedItem:
    ans_id: str
    arc_xp_type: str
    converter_name: str
    content: dict


@dataclass
class TransformWorkflowData:
    org: str
    env: str
    website: str
    identified_item: IdentifiedItem


@dataclass
class ImageData:
    org: str
    env: str
    url: str


@dataclass
class LoadWorkflowData:
    mc_payloads: List[dict]
    org: str
    env: str
    website: str
    story_arc_id: str


@dataclass
class InventoryInput:
    identified_content: IdentifiedItem
    env: str
    message: str

