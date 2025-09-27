from .robot import RobotEntity
from .robot_types import RobotEntityData, RobotEventType
from .machine import MachineEntity
from .machine_types import MachineEntityData, MachineEventType

from minides import SimulationEngine, SubscriptionConfig

from typing import List

class ProductionLineSimulator:
    """
    A high-level simulator for a production line scenario.
    
    This class sets up the simulation engine, creates the robot and machine
    entities, establishes their interactions (subscriptions), and provides
    methods to run and control the simulation.
    """

    def __init__(self,
                 robot_speed: float,
                 robot_load_material_time: float,
                 robot_unload_material_time: float,
                 robot_tray_slots_num: int,
                 machine_cycle_times: List[float],
                 machine_positions: List[float]):
        self.engine = SimulationEngine()
        
        self.robot = RobotEntity(
            id="robot",
            data=RobotEntityData(
                needing_material_machines=[],
                position=0.0,
                progress=0.0,
                speed=robot_speed,
                load_material_time=robot_load_material_time,
                unload_material_time=robot_unload_material_time,
                tray=[None for _ in range(robot_tray_slots_num)]
            ),
            engine=self.engine
        )

        self.machines = [
            MachineEntity(
                id=f"machine-{i+1}",
                data=MachineEntityData(
                    position=machine_positions[i],
                    cycle_time=machine_cycle_times[i],
                    has_product=False,
                    progress=0.0,
                    total_produced=0
                ),
                engine=self.engine
            ) for i in range(len(machine_cycle_times))
        ]

        self._initialize()

    def _initialize(self) -> None:
        """
        Sets up subscriptions and initial state for the simulation.
        """
        for machine in self.machines:
            # Robot subscribes to machine's "Manufacture" events
            self.engine.subscribe(
                self.robot.id, 
                machine.id, 
                SubscriptionConfig(
                    event_types=[MachineEventType.MANUFACTURE],
                    event_statuses=["Finished"]
                )
            )
            # Machine subscribes to robot's "UnloadMaterial" events
            self.engine.subscribe(
                machine.id, 
                self.robot.id, 
                SubscriptionConfig(
                    event_types=[RobotEventType.UNLOAD_MATERIAL],
                    event_statuses=["Finished"]
                )
            )

            # Initially, all machines need materials
            self.robot.data.needing_material_machines.append(machine.id)

        self.robot.make_decision()

    def advance(self, elapsed_time: float)->None:
        """
        Advances the simulation by a specified amount of time.

        Args:
            elapsed_time (float): The time duration to advance.
        """
        self.engine.advance(elapsed_time)

    def update_speed_config(self,
                            robot_speed: float,
                            robot_load_material_time: float,
                            robot_unload_material_time: float,
                            machine_cycle_times: List[float]) -> None:
        """
        Updates the operational speeds of the robot and all machines.
        """

        self.robot.update_speed(
            robot_speed,
            robot_load_material_time,
            robot_unload_material_time
        )
        for i, cycle_time in enumerate(machine_cycle_times):
            self.machines[i].update_speed(cycle_time)
