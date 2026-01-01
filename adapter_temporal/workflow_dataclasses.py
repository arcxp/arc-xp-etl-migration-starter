from dataclasses import dataclass
from typing import List, Optional


@dataclass
class TransformedPayloads:
    mc_payload: dict
    image_sources: Optional[List] = None


@dataclass
class TransformWorkflowData:
    org: str
    env: str
    website: str
    identified_item: dict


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

