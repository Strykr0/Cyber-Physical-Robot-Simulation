# main.py - Main simulation runner for Milestone 1
"""
Cyber Physical Robots Simulation - Milestone 1
Environment Design and Basic Functionality
"""

import pygame
import sys
import time
import json
from environment import Environment
from robot import Robot
from visualization import Visualizer
from communication_logger import CommunicationLogger

class CPRSimulationMilestone1:
    def __init__(self):
        # Initialize pygame
        pygame.init()
        
        # Simulation parameters
        self.GRID_SIZE = 20
        self.ROBOTS_PER_GROUP = 10
        self.INITIAL_GOLD_BARS = 30
        
        # Initialize core components
        self.environment = Environment(self.GRID_SIZE)
        self.visualizer = Visualizer(self.GRID_SIZE)
        self.comm_logger = CommunicationLogger()
        
        # Simulation state
        self.running = False
        self.current_epoch = 0
        self.auto_mode = False
        self.simulation_history = []  # Store each epoch state
        self.history_index = -1  # Current position in history for manual navigation
        
        # Initialize environment
        self.setup_environment()
        
        print("=== CPR Simulation Milestone 1 ===")
        print("Focus: Environment Design & Epoch Management")
        print(f"Grid: {self.GRID_SIZE}x{self.GRID_SIZE}")
        print(f"Robots: {self.ROBOTS_PER_GROUP} per group")
        print(f"Gold bars: {self.INITIAL_GOLD_BARS}")
        print("=" * 40)
    
    def setup_environment(self):
        """Initialize the simulation environment"""
        # Set up deposit points
        self.environment.place_deposit(2, 2, 1)    # Group 1 deposit (top-left area)
        self.environment.place_deposit(17, 17, 2)  # Group 2 deposit (bottom-right area)
        
        # Spawn robots for both groups
        self.spawn_robots()
        
        # Place gold bars randomly
        self.environment.place_gold_randomly(self.INITIAL_GOLD_BARS)
        
        # Save initial state
        self.save_current_state()
        
        print("Environment initialized:")
        print(f"- Group 1 deposit at (2,2)")
        print(f"- Group 2 deposit at (17,17)")
        print(f"- {len(self.environment.robots)} robots spawned")
        print(f"- {self.environment.count_total_gold()} gold bars placed")
    
    def spawn_robots(self):
        """Spawn robots for both groups in their designated areas"""
        robot_id = 0
        
        # Group 1 robots - spawn in upper half (y: 0-9)
        for i in range(self.ROBOTS_PER_GROUP):
            while True:
                x = self.environment.random_generator.randint(0, self.GRID_SIZE - 1)
                y = self.environment.random_generator.randint(0, 9)  # Upper half
                if not self.environment.is_position_occupied_by_robot(x, y):
                    robot = Robot(robot_id, 1, x, y)
                    self.environment.add_robot(robot)
                    robot_id += 1
                    break
        
        # Group 2 robots - spawn in lower half (y: 10-19)
        for i in range(self.ROBOTS_PER_GROUP):
            while True:
                x = self.environment.random_generator.randint(0, self.GRID_SIZE - 1)
                y = self.environment.random_generator.randint(10, self.GRID_SIZE - 1)  # Lower half
                if not self.environment.is_position_occupied_by_robot(x, y):
                    robot = Robot(robot_id, 2, x, y)
                    self.environment.add_robot(robot)
                    robot_id += 1
                    break
        
        # Log robot spawning
        self.comm_logger.log_event("SPAWN", "All robots spawned", self.current_epoch)
        for robot in self.environment.robots:
            self.comm_logger.log_robot_communication(
                robot.group, f"Robot {robot.id} spawned at ({robot.x}, {robot.y})", 
                self.current_epoch
            )
    
    def simulate_epoch(self):
        """Simulate one epoch (step) of the environment"""
        self.current_epoch += 1
        
        # For Milestone 1, robots perform basic random actions
        self.simulate_basic_robot_actions()
        
        # Update environment
        self.environment.update_epoch()
        
        # Log communication for this epoch
        self.log_epoch_communication()
        
        # Save current state to history
        self.save_current_state()
        
        # Update history index to current position
        self.history_index = len(self.simulation_history) - 1
        
        print(f"Epoch {self.current_epoch} completed")
    
    def simulate_basic_robot_actions(self):
        """Basic robot simulation for Milestone 1 - DISTRIBUTED APPROACH"""
        import random
        
        for robot in self.environment.robots:
            # STEP 1: Robot gets its local sensor data (8-position vision)
            visible_positions = self.environment.get_robot_vision(robot.x, robot.y, robot.direction)
            
            # STEP 2: Robot processes what it can see (NO GLOBAL KNOWLEDGE)
            robot.update_sensor_data(visible_positions, self.environment)
            
            # STEP 3: Robot makes decision based ONLY on:
            # - Its own state
            # - What it can currently see
            # - Its history
            # - Messages from teammates
            action = robot.decide_action()
            
            # STEP 4: Execute action
            if action == 'move':
                new_x, new_y = robot.get_next_position()
                if self.environment.is_valid_position(new_x, new_y):
                    old_pos = (robot.x, robot.y)
                    robot.x = new_x
                    robot.y = new_y
                    
                    # Robot broadcasts its movement to teammates
                    self.broadcast_to_group(robot.group, {
                        'type': 'POSITION_UPDATE',
                        'robot_id': robot.id,
                        'old_position': old_pos,
                        'new_position': (robot.x, robot.y),
                        'epoch': self.current_epoch
                    })
            
            elif action == 'turn_left':
                old_direction = robot.direction
                robot.turn_left()
                
                # Robot broadcasts its orientation change
                self.broadcast_to_group(robot.group, {
                    'type': 'ORIENTATION_UPDATE',
                    'robot_id': robot.id,
                    'old_direction': old_direction,
                    'new_direction': robot.direction,
                    'epoch': self.current_epoch
                })
            
            elif action == 'turn_right':
                old_direction = robot.direction
                robot.turn_right()
                
                # Robot broadcasts its orientation change
                self.broadcast_to_group(robot.group, {
                    'type': 'ORIENTATION_UPDATE',
                    'robot_id': robot.id,
                    'old_direction': old_direction,
                    'new_direction': robot.direction,
                    'epoch': self.current_epoch
                })
            
            # Update robot's internal state
            robot.last_action = action
            robot.add_to_history(action, self.current_epoch)

    def broadcast_to_group(self, group, message):
        """Send message to all robots in a group (simulating wireless communication)"""
        for robot in self.environment.robots:
            if robot.group == group and robot.id != message.get('robot_id'):
                robot.receive_message(message)
        
        # Log the communication
        self.comm_logger.log_robot_communication(
            group, 
            f"Robot {message.get('robot_id')} broadcast: {message['type']}", 
            self.current_epoch
        )
    
    def log_epoch_communication(self):
        """Log communication activities for current epoch"""
        # Simulate some group communications
        if self.current_epoch % 5 == 0:  # Every 5 epochs
            self.comm_logger.log_robot_communication(
                1, f"Group 1 status report: {len([r for r in self.environment.robots if r.group == 1])} active robots", 
                self.current_epoch
            )
            self.comm_logger.log_robot_communication(
                2, f"Group 2 status report: {len([r for r in self.environment.robots if r.group == 2])} active robots", 
                self.current_epoch
            )
        
        # Log environment state
        gold_count = self.environment.count_total_gold()
        self.comm_logger.log_event(
            "ENVIRONMENT", 
            f"Gold remaining: {gold_count}, Active robots: {len(self.environment.robots)}", 
            self.current_epoch
        )
    
    def save_current_state(self):
        """Save current simulation state to history"""
        state = {
            'epoch': self.current_epoch,
            'robots': [robot.to_dict() for robot in self.environment.robots],
            'gold_positions': self.environment.get_gold_positions(),
            'deposits': self.environment.get_deposit_positions(),
            'scores': self.environment.get_scores(),
            'timestamp': time.time()
        }
        self.simulation_history.append(state)
    
    def load_state_from_history(self, index):
        """Load a specific state from history"""
        if 0 <= index < len(self.simulation_history):
            state = self.simulation_history[index]
            self.current_epoch = state['epoch']
            
            # Reconstruct robots
            self.environment.robots = []
            for robot_data in state['robots']:
                robot = Robot.from_dict(robot_data)
                self.environment.robots.append(robot)
            
            # Reconstruct gold positions
            self.environment.restore_gold_positions(state['gold_positions'])
            
            # Restore scores
            self.environment.scores = state['scores'].copy()
            
            self.history_index = index
            print(f"Loaded state from epoch {self.current_epoch}")
            return True
        return False
    
    def navigate_history_forward(self):
        """Navigate forward in history"""
        if self.history_index < len(self.simulation_history) - 1:
            self.history_index += 1
            self.load_state_from_history(self.history_index)
            return True
        return False
    
    def navigate_history_backward(self):
        """Navigate backward in history"""
        if self.history_index > 0:
            self.history_index -= 1
            self.load_state_from_history(self.history_index)
            return True
        return False
    
    def generate_world_report(self):
        """Generate comprehensive world report"""
        report = {
            'simulation_info': {
                'current_epoch': self.current_epoch,
                'total_epochs_simulated': len(self.simulation_history),
                'grid_size': self.GRID_SIZE,
                'robots_per_group': self.ROBOTS_PER_GROUP
            },
            'current_state': {
                'scores': self.environment.get_scores(),
                'gold_remaining': self.environment.count_total_gold(),
                'active_robots': len(self.environment.robots),
                'group1_robots': len([r for r in self.environment.robots if r.group == 1]),
                'group2_robots': len([r for r in self.environment.robots if r.group == 2])
            },
            'communication_log': self.comm_logger.get_communication_report(),
            'robot_positions': {
                'group1': [(r.x, r.y, r.direction, r.get_direction_name()) 
                          for r in self.environment.robots if r.group == 1],
                'group2': [(r.x, r.y, r.direction, r.get_direction_name()) 
                          for r in self.environment.robots if r.group == 2]
            }
        }
        
        # Save report to file
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        filename = f"world_report_epoch_{self.current_epoch}_{timestamp}.json"
        with open(filename, 'w') as f:
            json.dump(report, f, indent=2)
        
        print(f"World report saved to: {filename}")
        return report
    
    def reset_simulation(self):
        """Reset simulation to initial state"""
        self.current_epoch = 0
        self.simulation_history = []
        self.history_index = -1
        self.auto_mode = False
        
        # Reset environment
        self.environment.reset()
        
        # Reinitialize
        self.setup_environment()
        
        # Reset communication logger
        self.comm_logger.reset()
        
        print("Simulation reset to initial state")
    
    def run(self):
        """Main simulation loop"""
        clock = pygame.time.Clock()
        self.running = True
        
        print("\n=== Controls ===")
        print("SPACE: Toggle auto mode")
        print("RIGHT ARROW: Forward one epoch (manual)")
        print("LEFT ARROW: Backward one epoch (manual)")
        print("S: Single epoch step")
        print("R: Reset simulation")
        print("W: Generate world report")
        print("ESC/Q: Quit")
        print("================\n")
        
        while self.running:
            # Handle events
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE or event.key == pygame.K_q:
                        self.running = False
                    
                    elif event.key == pygame.K_SPACE:
                        self.auto_mode = not self.auto_mode
                        print(f"Auto mode: {'ON' if self.auto_mode else 'OFF'}")
                    
                    elif event.key == pygame.K_s and not self.auto_mode:
                        self.simulate_epoch()
                    
                    elif event.key == pygame.K_RIGHT and not self.auto_mode:
                        if not self.navigate_history_forward():
                            # If at end of history, simulate new epoch
                            self.simulate_epoch()
                    
                    elif event.key == pygame.K_LEFT and not self.auto_mode:
                        self.navigate_history_backward()
                    
                    elif event.key == pygame.K_r:
                        self.reset_simulation()
                    
                    elif event.key == pygame.K_w:
                        self.generate_world_report()
            
            # Auto mode simulation
            if self.auto_mode:
                self.simulate_epoch()
            
            # Render visualization
            self.visualizer.render(
                self.environment, 
                self.current_epoch, 
                self.auto_mode,
                len(self.simulation_history),
                self.history_index + 1
            )
            
            # Control simulation speed
            if self.auto_mode:
                clock.tick(2)  # 2 epochs per second in auto mode
            else:
                clock.tick(30)  # 30 FPS for smooth interaction in manual mode
        
        # Generate final report before exit
        print("\nGenerating final world report...")
        self.generate_world_report()
        
        pygame.quit()
        sys.exit()


if __name__ == "__main__":
    simulation = CPRSimulationMilestone1()
    simulation.run()

