from dataclasses import dataclass
from enum import Enum

class MachineEventType(str, Enum):
    MANUFACTURE = "Manufacture"

@dataclass
class MachineEntityData:
    position: float
    cycle_time: float
    progress: float
    total_produced: int
    has_product: bool