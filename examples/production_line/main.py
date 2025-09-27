from .simulator import ProductionLineSimulator
from .robot_types import RobotEventType, MoveEventData, LoadMaterialEventData, UnloadMaterialEventData

from typing import cast
import time
import threading
import os

# --- Simulation Parameters ---
FRAME_RATE = 10  # Frames per real-world second for display
SIMULATION_STEP = 1.0 / FRAME_RATE  # How much time simulation world advances each frame
MAX_SIMULATION_TIME = 300.0  # Time limit in seconds of simulation world (not real-world)

def get_robot_status(simulator: ProductionLineSimulator) -> str:
    """Generates a status string for the robot."""
    robot = simulator.robot
    if not robot.events:
        return f"Idle @ position {robot.data.position:.1f}"
    
    event = robot.events[0]
    progress_pct = robot.data.progress * 100
    
    if event.type == RobotEventType.MOVE:
        event_data = cast(MoveEventData, event.data)
        return (f"Moving to {event_data.to_pos:.1f} "
                f"({robot.data.position:.1f}) [{progress_pct:3.0f}%]")

    elif event.type == RobotEventType.LOAD_MATERIAL:
        event_data = cast(LoadMaterialEventData, event.data)
        return f"Loading {event_data.material_type.value} from {event_data.from_entity} [{progress_pct:3.0f}%]"

    elif event.type == RobotEventType.UNLOAD_MATERIAL:
        event_data = cast(UnloadMaterialEventData, event.data)
        return f"Unloading {event_data.material_type.value} to {event_data.to_entity} [{progress_pct:3.0f}%]"
    
    return "Unknown action"

def print_status(simulator: ProductionLineSimulator) -> None:
    """Prints the current status of the simulation."""

    os.system("cls" if os.name == "nt" else "clear")
    
    print("--- Production Line Simulation ---")
    print(f"Time in Simulation World: {simulator.engine.current_time:6.2f}s")
    print("-" * 32)
    
    print(f"Robot    | Status: {get_robot_status(simulator)}")
    
    for machine in simulator.machines:
        progress = machine.data.progress
        progress_bar = "#" * int(progress * 10) + "-" * (10 - int(progress * 10))
        status = "Idle"
        if machine.events:
            status = "Working"
        elif machine.data.has_product:
            status = "Awaiting Pickup"
        
        print(f"{machine.id:9}| Total Produced: {machine.data.total_produced:3d} | [{progress_bar}] {status}")
        
    print("-" * 32)

def schedule_speed_update(simulator: ProductionLineSimulator, delay: float) -> None:
    """
    A function to be run in a separate thread to update speeds after a delay.
    """
    time.sleep(delay)
    print(f"\n>>> SPEED CHANGE INITIATED AT {simulator.engine.current_time:.2f}s <<<\n")
    
    # Faster speed
    simulator.update_speed_config(
        robot_speed=30.0,
        robot_load_material_time=1.0,
        robot_unload_material_time=1.0,
        machine_cycle_times=[3.0, 4.5, 6.0]
    )

def main():
    """Main function to run the simulation."""
    
    simulator = ProductionLineSimulator(
        robot_speed=10.0,
        robot_load_material_time=2.0,
        robot_unload_material_time=2.0,
        robot_tray_slots_num=4,
        machine_cycle_times=[5.0, 7.0, 9.0],
        machine_positions=[20.0, 40.0, 60.0]
    )
    
    # --- Schedule a mid-simulation speed change ---
    speed_change_thread = threading.Thread(
        target=schedule_speed_update, 
        args=(simulator, 20.0),
        daemon=True
    )
    speed_change_thread.start()

    # --- Main Simulation Loop ---
    try:
        while simulator.engine.current_time < MAX_SIMULATION_TIME:
            print_status(simulator)
            
            simulator.advance(SIMULATION_STEP)
            
            time.sleep(1 / FRAME_RATE)
    finally:
        print("Simulation finished.")

if __name__ == "__main__":
    main()