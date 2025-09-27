from .machine_types import MachineEntityData, MachineEventType
from .robot_types import RobotEventType, UnloadMaterialEventData

from minides import SimulationEntity, SimulationEvent

from typing import Any, cast

class MachineEntity(SimulationEntity[MachineEntityData]):
    """
    Represents a manufacturing machine on the production line.
    
    It consumes raw materials and produces products after a certain cycle time.
    """

    def handle_event(self, event: SimulationEvent[Any]) -> None:
        """Handles events specific to the machine."""

        if event.type == MachineEventType.MANUFACTURE:
            self.data.progress = 1.0
            self.data.total_produced += 1
            self.data.has_product = True

    def on_event_received(self, event: SimulationEvent[Any]) -> None:
        """Reacts to events from other entities, primarily the robot."""
        if event.status != "Finished":
            return
        
        # If robot unloaded raw material to this machine, start manufacturing.
        if event.type == RobotEventType.UNLOAD_MATERIAL:
            event_data = cast(UnloadMaterialEventData, event.data)
            if event_data.to_entity == self.id:
                end_time = self.current_time + self.data.cycle_time
                self.schedule_event(
                    type=MachineEventType.MANUFACTURE,
                    end_time=end_time,
                    data=None
                )
                self.data.progress = 0.0

        

    def interpolate(self) -> None:
        """Calculates the manufacturing progress for smooth animation."""
        for event in self.events:
            event_type = cast(MachineEventType, event.type)
            if event_type == "Manufacture":
                duration = event.end_time - event.start_time
                if duration > 0:
                    self.data.progress = (self.current_time - event.start_time) / duration
                else:
                    self.data.progress = 1.0

    def update_speed(self, cycle_time: float)->None:
        """
        Updates the machine's cycle time and reschedules the active
        manufacturing event if necessary.
        
        Args:
            cycle_time (float): The new manufacturing cycle time.
        """

        old_cycle_time = self.data.cycle_time
        if old_cycle_time == cycle_time:
            return
        
        for event in self.events:
            if event.type == MachineEventType.MANUFACTURE:
                remaining_time = event.end_time - self.current_time
                if remaining_time <= 0:
                    continue

                self.cancel_event(event)

                updated_end_time = self.current_time + cycle_time * (remaining_time / old_cycle_time)
                self.schedule_event(
                    type=MachineEventType.MANUFACTURE,
                    end_time=updated_end_time,
                    data=event.data,
                    start_time=event.start_time
                )
        self.data.cycle_time = cycle_time
