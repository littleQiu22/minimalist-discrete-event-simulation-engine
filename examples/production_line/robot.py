from .robot_types import (
    RobotEventType, MaterialType,  MATERIAL_STAGING_AREA, TraySlot,
    RobotEntityData, LoadMaterialEventData, UnloadMaterialEventData, MoveEventData
)
from .machine_types import MachineEntityData, MachineEventType

from minides import SimulationEntity, SimulationEvent

from typing import Any, cast, List, Optional



class RobotEntity(SimulationEntity[RobotEntityData]):
    """
    Represents a transport robot that moves materials between a staging area
    and various machines.
    
    It makes decisions on its own about which machine to serve next based on demand.
    """

    def handle_event(self, event: SimulationEvent[Any]) -> None:
        if event.type == RobotEventType.UNLOAD_MATERIAL:
            # Empty associated tray slot
            event_data = cast(UnloadMaterialEventData, event.data)
            slot_id: int = event_data.slot_id
            tray_slot = self.data.tray[slot_id]
            if tray_slot is not None and tray_slot.to_entity != MATERIAL_STAGING_AREA:
                # Unload raw material to a machine, so we remove the machine from task queue
                self.data.needing_material_machines = [
                    m_id for m_id in self.data.needing_material_machines if m_id != tray_slot.to_entity
                ]
            self.data.tray[slot_id] = None
            self.data.progress = 0.0

        elif event.type == RobotEventType.LOAD_MATERIAL:
            # Set associated tray slot
            event_data = cast(LoadMaterialEventData, event.data)
            slot_id: int = event_data.slot_id
            self.data.tray[slot_id] = TraySlot(
                material_type=event_data.material_type,
                from_entity=event_data.from_entity,
                to_entity=event_data.to_entity
            )
            self.data.progress = 0.0

            if event_data.from_entity != MATERIAL_STAGING_AREA:
                # Load product from a machine, reset the 'has_product' flag of the machine
                machine = self.get_entity(event_data.from_entity)
                if machine is not None:
                    machine_data = cast(MachineEntityData, machine.data)
                    machine_data.has_product = False

        elif event.type == RobotEventType.MOVE:
            event_data = cast(MoveEventData, event.data)
            self.data.position = event_data.to_pos

        # Decide next to do
        self.make_decision()

    def make_decision(self) -> None:
        """The core logic for the robot to decide its next action."""
        if self.event_size > 0:
            return

        if self.data.position == 0:
            self._unload_at_material_staging_area()
            if self.event_size > 0: return
            self._load_at_material_staging_area()
            if self.event_size > 0: return

        self._serve_machine()

    def _unload_at_material_staging_area(self) -> None:
        for slot_id, tray_slot in enumerate(self.data.tray):
            if tray_slot is None:
                continue
            if tray_slot.material_type == MaterialType.PRODUCT:
                end_time = self.current_time + self.data.unload_material_time
                self.schedule_event(
                    type=RobotEventType.UNLOAD_MATERIAL,
                    end_time=end_time,
                    data=UnloadMaterialEventData(
                        slot_id=slot_id,
                        from_entity=tray_slot.from_entity,
                        to_entity=tray_slot.to_entity,
                        material_type=MaterialType.PRODUCT
                    )
                )
                return
            
    def _load_at_material_staging_area(self) -> None:
        free_slot_ids = self._find_free_slots()
        if len(free_slot_ids) <= 1:
            return  # Always keep one empty slot for swapping

        for machine_id in self.data.needing_material_machines:
            if self._find_tray_slot_to_machine(machine_id) is None:
                end_time = self.current_time + self.data.load_material_time
                self.schedule_event(
                    type=RobotEventType.LOAD_MATERIAL,
                    end_time=end_time,
                    data=LoadMaterialEventData(
                        slot_id=free_slot_ids[0],
                        from_entity=MATERIAL_STAGING_AREA,
                        to_entity=machine_id,
                        material_type=MaterialType.RAW
                    )
                )
                return
            
    def _serve_machine(self) -> None:
        if not self.data.needing_material_machines:
            if self.data.position != 0:
                # Robot is idle. Go back to staging area and wait
                end_time = self.current_time + self.data.position / self.data.speed
                self.schedule_event(type=RobotEventType.MOVE, end_time=end_time, data=MoveEventData(from_pos=self.data.position, to_pos=0))
            return

        # Serve machine in first-in-first-out fashion
        machine_id = self.data.needing_material_machines[0]
        raw_material_slot_id = self._find_tray_slot_to_machine(machine_id)

        if raw_material_slot_id is None:
            # No enough raw material in tray
            if self.data.position != 0:
                # Go back to staging area and then load raw material
                end_time = self.current_time + self.data.position / self.data.speed
                self.schedule_event(type=RobotEventType.MOVE, end_time=end_time, data=MoveEventData(from_pos=self.data.position, to_pos=0))
            return
        
        # Go to the position where machine is located
        machine_entity = self.get_entity(machine_id)
        if machine_entity is None: 
            return
        
        machine_entity_data = cast(MachineEntityData, machine_entity.data)
        machine_position = machine_entity_data.position

        if self.data.position != machine_position:
            end_time = self.current_time + abs(machine_position - self.data.position) / self.data.speed
            self.schedule_event(
                type=RobotEventType.MOVE, 
                end_time=end_time, 
                data=MoveEventData(from_pos=self.data.position, to_pos=machine_position)
            )
            return

        if machine_entity_data.has_product:
            # Load finished product from the machine
            free_slot_ids = self._find_free_slots()
            if not free_slot_ids:
                raise RuntimeError("No free slot for material exchange, this should not happen.")
            
            end_time = self.current_time + self.data.load_material_time
            self.schedule_event(
                type=RobotEventType.LOAD_MATERIAL,
                end_time=end_time,
                data=LoadMaterialEventData(
                    slot_id=free_slot_ids[0],
                    from_entity=machine_id,
                    to_entity=MATERIAL_STAGING_AREA,
                    material_type=MaterialType.PRODUCT
                )
            )
            return

        end_time = self.current_time + self.data.unload_material_time
        self.schedule_event(
            type=RobotEventType.UNLOAD_MATERIAL,
            end_time=end_time,
            data=UnloadMaterialEventData(
                slot_id=raw_material_slot_id,
                from_entity=MATERIAL_STAGING_AREA,
                to_entity=machine_id,
                material_type=MaterialType.RAW
            )
        )
            
    def _find_tray_slot_to_machine(self, machine_id: str) -> Optional[int]:
        for i, slot in enumerate(self.data.tray):
            if slot is None:
                continue
            if slot.material_type == MaterialType.RAW and slot.to_entity == machine_id:
                return i
        return None

    def _find_free_slots(self) -> List[int]:
        return [i for i, slot in enumerate(self.data.tray) if slot is None]
    
    def update_speed(self, new_speed: float, new_load_time: float, new_unload_time: float) -> None:
        """Updates robot's speed and material handling times, rescheduling active events."""
        current_speed = self.data.speed
        current_load_time = self.data.load_material_time
        current_unload_time = self.data.unload_material_time

        for event in self.events:
            remaining_time = event.end_time - self.current_time
            if remaining_time <= 0:
                continue

            self.cancel_event(event)

            updated_end_time = self.current_time
            if event.type == RobotEventType.MOVE and new_speed != current_speed:
                updated_end_time += (remaining_time * current_speed) / new_speed
            elif event.type == RobotEventType.LOAD_MATERIAL and new_load_time != current_load_time:
                updated_end_time += (remaining_time / current_load_time) * new_load_time
            elif event.type == RobotEventType.UNLOAD_MATERIAL and new_unload_time != current_unload_time:
                updated_end_time += (remaining_time / current_unload_time) * new_unload_time
            else:
                 updated_end_time = event.end_time
            
            self.schedule_event(
                type=event.type,
                end_time=updated_end_time,
                data=event.data,
                start_time=event.start_time
            )

        self.data.speed = new_speed
        self.data.load_material_time = new_load_time
        self.data.unload_material_time = new_unload_time

    def interpolate(self) -> None:
        """Calculates the robot's current position or action progress for animation."""
        for event in self.events:
            if event.type == RobotEventType.MOVE:
                event_data = cast(MoveEventData, event.data)
                self.data.progress = (self.current_time - event.start_time) / (event.end_time - event.start_time)
                self.data.position = event_data.from_pos + (event_data.to_pos - event_data.from_pos) * self.data.progress
            elif event.type in [RobotEventType.LOAD_MATERIAL, RobotEventType.UNLOAD_MATERIAL]:
                self.data.progress = (self.current_time - event.start_time) / (event.end_time - event.start_time)

    def on_event_received(self, event: SimulationEvent[Any]) -> None:
        """Reacts to events from machines, specifically when they finish manufacturing."""
        if event.status != "Finished":
            return
        
        if event.type == MachineEventType.MANUFACTURE:
            self.data.needing_material_machines.append(event.entity.id)
            self.make_decision()