
from dataclasses import dataclass
from typing import List, Optional
from enum import Enum

MATERIAL_STAGING_AREA = "MaterialStagingArea"

class RobotEventType(str, Enum):
    UNLOAD_MATERIAL = "UnloadMaterial"
    LOAD_MATERIAL = "LoadMaterial"
    MOVE = "Move"

class MaterialType(str, Enum):
    RAW = "Raw"
    PRODUCT = "Product"

@dataclass
class TraySlot:
    material_type: MaterialType
    from_entity: str
    to_entity: str

@dataclass
class RobotEntityData:
    needing_material_machines: List[str]
    position: float
    progress: float
    speed: float
    load_material_time: float
    unload_material_time: float
    tray: List[Optional[TraySlot]]

@dataclass
class UnloadMaterialEventData:
    slot_id: int
    from_entity: str
    to_entity: str
    material_type: MaterialType

@dataclass
class LoadMaterialEventData:
    slot_id: int
    from_entity: str
    to_entity: str
    material_type: MaterialType

@dataclass
class MoveEventData:
    from_pos: float
    to_pos: float
