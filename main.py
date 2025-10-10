from environment import Environment
from robot import Robot
from visualization import Visualization
import random

class Simulation:
    def __init__(self):
        """Initialize the simulation."""
        # Create environment
        self.environment = Environment(grid_size=20, num_gold=30, num_robots_per_group=10)
        
        # Create robots
        self.robots = []
        self._initialize_robots()
        
        # Create visualization
        self.visualization = Visualization(self.environment, self.robots)
        
        # Simulation state
        self.step_count = 0
        self.running = True
        
        # Track pickup attempts for this epoch
        self.pickup_attempts = {}  # {group: {position: [robot_ids]}}
        
    def _initialize_robots(self):
        """Initialize robots for both groups."""
        grid_size = self.environment.grid_size
        
        # Group 0 robots (start in bottom-left area)
        for i in range(self.environment.num_robots_per_group):
            x = random.randint(0, 4)
            y = random.randint(0, 4)
            direction = random.choice([Robot.NORTH, Robot.EAST, Robot.SOUTH, Robot.WEST])
            robot = Robot(robot_id=i, group=0, x=x, y=y, direction=direction)
            self.robots.append(robot)
        
        # Group 1 robots (start in top-right area)
        for i in range(self.environment.num_robots_per_group):
            x = random.randint(15, 19)
            y = random.randint(15, 19)
            direction = random.choice([Robot.NORTH, Robot.EAST, Robot.SOUTH, Robot.WEST])
            robot = Robot(robot_id=i + 10, group=1, x=x, y=y, direction=direction)
            self.robots.append(robot)
    
    def robot_control(self, robot):
        """
        Control logic for a single robot following the designed algorithm.
        
        Algorithm:
        1. Check group chat API for state updates
        2. If carrying gold (leader), move toward deposit
        3. If carrying gold (follower), follow leader's movements
        4. If waiting at gold and helper arrived, attempt pickup
        5. If asked to help, plan route to helper
        6. Otherwise, search randomly
        7. If gold found, request help from closest robot
        8. Move towards gold
        9. Report position to API
        
        Args:
            robot: Robot object to control
        """
        # Step 1: Check group chat API for state updates
        group_chat_data = self.environment.get_group_chat_data(robot.group)
        
        # Check if this robot's state has been updated by another robot
        robot_id_str = str(robot.id)
        if robot_id_str in group_chat_data:
            api_state = group_chat_data[robot_id_str].get('robot_state') 
            api_help_id = group_chat_data[robot_id_str].get('robot_id_to_help')
            
            # Update robot state if it was asked to help
            if api_state == Robot.STATE_GOING_TO_HELP and api_help_id is not None:
                if robot.state != Robot.STATE_GOING_TO_HELP or robot.robot_id_to_help != api_help_id:
                    robot.state = Robot.STATE_GOING_TO_HELP
                    robot.robot_id_to_help = api_help_id
                    
                    # Find the position of the robot to help
                    helper_id_str = str(api_help_id)
                    if helper_id_str in group_chat_data:
                        helper_pos = group_chat_data[helper_id_str].get('position')
                        if helper_pos:
                            robot.target_position = tuple(helper_pos)
        
        # Step 2: Execute actions based on state
        if robot.state == Robot.STATE_CARRYING_LEADER:
            # Leader carrying gold - move toward deposit
            deposit_pos = self.environment.get_deposit_point(robot.group)
            
            # Check if at deposit point
            if robot.get_position() == deposit_pos:
                # Deposit the gold!
                self.environment.deposit_gold(robot.group)
                print(f"🎉 Group {robot.group} scored! Robot {robot.id} and {robot.partner_id} deposited gold!")
                
                # Both robots drop gold and return to searching
                robot.drop_gold()
                
                # Find partner and make them drop too
                partner = self.get_robot_by_id(robot.partner_id)
                if partner:
                    partner.drop_gold()
            else:
                # Move toward deposit
                robot.move_towards_target(deposit_pos, self.environment.grid_size)
        
        elif robot.state == Robot.STATE_CARRYING_FOLLOWER:
            # Follower carrying gold - follow the leader
            if robot.partner_id is not None:
                leader = self.get_robot_by_id(robot.partner_id)
                if leader and leader.carrying_gold:
                    # Get leader's last move from API
                    leader_id_str = str(robot.partner_id)
                    if leader_id_str in group_chat_data:
                        leader_last_move = group_chat_data[leader_id_str].get('last_move_direction')
                        
                        if leader_last_move is not None:
                            # Follow leader by moving in same direction
                            robot.turn_to_direction(leader_last_move)
                            success = robot.move_forward(self.environment.grid_size)
                            
                            if not success:
                                # Can't follow - drop gold
                                print(f"⚠️ Robot {robot.id} lost sync, dropping gold!")
                                robot.drop_gold()
                                if leader:
                                    leader.drop_gold()
                                    # Drop gold back to environment
                                    self.environment.add_gold(leader.x, leader.y, 1)
                else:
                    # Leader lost the gold, drop it
                    robot.drop_gold()
        
        elif robot.state == Robot.STATE_WAITING_FOR_HELP:
            # Waiting at gold for helper to arrive
            if robot.found_gold_position and robot.robot_id_to_help is not None:
                helper_id_str = str(robot.robot_id_to_help)
                
                # Check if helper has arrived at the gold position
                if helper_id_str in group_chat_data:
                    helper_pos = group_chat_data[helper_id_str].get('position')
                    
                    if helper_pos and tuple(helper_pos) == robot.found_gold_position:
                        # Helper arrived! Both attempt pickup
                        robot.state = Robot.STATE_ATTEMPTING_PICKUP
                        print(f"✋ Robot {robot.id} and helper {robot.robot_id_to_help} attempting pickup at {robot.found_gold_position}")
        
        elif robot.state == Robot.STATE_ATTEMPTING_PICKUP:
            # This state is processed in process_pickup_attempts()
            pass
        
        elif robot.state == Robot.STATE_GOING_TO_HELP:
            # Move towards the robot that needs help
            if robot.robot_id_to_help is not None:
                helper_id_str = str(robot.robot_id_to_help)
                
                if helper_id_str in group_chat_data:
                    helper_data = group_chat_data[helper_id_str]
                    helper_state = helper_data.get('robot_state')
                    
                    # Check if helper is waiting at gold
                    if helper_state == Robot.STATE_WAITING_FOR_HELP:
                        helper = self.get_robot_by_id(robot.robot_id_to_help)
                        if helper and helper.found_gold_position:
                            robot.target_position = helper.found_gold_position
                    
                    # Also update target if helper position changed
                    helper_pos = helper_data.get('position')
                    if helper_pos:
                        # Only update if not at gold position yet
                        if not (helper_state == Robot.STATE_WAITING_FOR_HELP):
                            robot.target_position = tuple(helper_pos)
            
            if robot.target_position:
                robot.move_towards_target(robot.target_position, self.environment.grid_size)
                
                # Check if reached the target
                if robot.get_position() == robot.target_position:
                    # Check if there's gold here
                    if self.environment.get_gold_at(robot.x, robot.y) > 0:
                        # Arrived at gold, attempt pickup
                        robot.state = Robot.STATE_ATTEMPTING_PICKUP
                    else:
                        # No gold, go back to searching
                        robot.state = Robot.STATE_SEARCHING
                        robot.target_position = None
                        robot.robot_id_to_help = None
            else:
                # No target, go back to searching
                robot.state = Robot.STATE_SEARCHING
        
        elif robot.state == Robot.STATE_MOVING_TO_GOLD:
            # Move towards gold
            if robot.found_gold_position:
                robot.move_towards_target(robot.found_gold_position, self.environment.grid_size)
                
                # Check if reached gold
                if robot.get_position() == robot.found_gold_position:
                    robot.state = Robot.STATE_WAITING_FOR_HELP
        
        else:  # STATE_SEARCHING or default
            # Step 3: Search behavior - get vision and look for gold
            vision = robot.visualize_vision(self.environment)
            
            # Step 4: If gold found, request help
            if vision['gold_positions']:
                closest_gold = robot.find_closest_gold(vision)
                
                if closest_gold:
                    # Find closest robot from group chat
                    closest_robot_id = robot.find_closest_robot(group_chat_data)
                    
                    if closest_robot_id is not None:
                        # Request help
                        self.environment.request_help(
                            requester_id=robot.id,
                            helper_id=closest_robot_id,
                            group=robot.group
                        )
                        
                        # Update own state
                        robot.state = Robot.STATE_MOVING_TO_GOLD
                        robot.found_gold_position = closest_gold
                        robot.target_position = closest_gold
                        
                        print(f"💎 Robot {robot.id} (Group {robot.group}) found gold at {closest_gold}, requesting help from Robot {closest_robot_id}")
            
            # Random movement (stroll around)
            action = random.choice(['move', 'turn'])
            
            if action == 'move':
                # Try to move forward, if fail, turn randomly
                if not robot.move_forward(self.environment.grid_size):
                    # Hit boundary, turn to random direction
                    direction = random.choice([Robot.NORTH, Robot.EAST, Robot.SOUTH, Robot.WEST])
                    robot.turn_to_direction(direction)
            else:
                # Turn to random direction
                direction = random.choice([Robot.NORTH, Robot.EAST, Robot.SOUTH, Robot.WEST])
                robot.turn_to_direction(direction)
        
        # Record pickup attempt if in attempting state
        if robot.state == Robot.STATE_ATTEMPTING_PICKUP:
            pos = robot.get_position()
            if robot.group not in self.pickup_attempts:
                self.pickup_attempts[robot.group] = {}
            if pos not in self.pickup_attempts[robot.group]:
                self.pickup_attempts[robot.group][pos] = []
            self.pickup_attempts[robot.group][pos].append(robot.id)
        
        # Step 5: Report position to group chat API
        self.environment.update_robot_in_api(
            robot_id=robot.id,
            group=robot.group,
            x=robot.x,
            y=robot.y,
            robot_state=robot.state,
            robot_id_to_help=robot.robot_id_to_help,
            last_move_direction=robot.last_move_direction
        )
    
    def get_robot_by_id(self, robot_id):
        """Get robot object by ID."""
        for robot in self.robots:
            if robot.id == robot_id:
                return robot
        return None
    
    def process_pickup_attempts(self):
        """
        Process all pickup attempts for this epoch.
        Must be exactly 2 robots from same group at same position.
        """
        for group, positions in self.pickup_attempts.items():
            for pos, robot_ids in positions.items():
                x, y = pos
                gold_count = self.environment.get_gold_at(x, y)
                
                if len(robot_ids) == 2 and gold_count > 0:
                    # Successful pickup!
                    robot1 = self.get_robot_by_id(robot_ids[0])
                    robot2 = self.get_robot_by_id(robot_ids[1])
                    
                    if robot1 and robot2:
                        # Remove gold from environment
                        self.environment.remove_gold(x, y, 1)
                        
                        # Decide who is leader (the one who found it first)
                        if robot1.found_gold_position == pos:
                            leader = robot1
                            follower = robot2
                        else:
                            leader = robot2
                            follower = robot1
                        
                        # Set carrying states
                        leader.set_carrying_leader(follower.id)
                        follower.set_carrying_follower(leader.id)
                        
                        print(f"✅ Pickup successful! Robot {leader.id} (leader) and {follower.id} (follower) are carrying gold!")
                
                elif len(robot_ids) != 2:
                    # Failed pickup - wrong number of robots
                    print(f"❌ Pickup failed at {pos}: {len(robot_ids)} robots attempted (need exactly 2)")
                    
                    # Reset all attempting robots back to searching
                    for rid in robot_ids:
                        robot = self.get_robot_by_id(rid)
                        if robot:
                            robot.state = Robot.STATE_SEARCHING
                            robot.found_gold_position = None
                            robot.robot_id_to_help = None
                
                elif gold_count == 0:
                    # No gold at position
                    print(f"❌ Pickup failed at {pos}: no gold available")
                    for rid in robot_ids:
                        robot = self.get_robot_by_id(rid)
                        if robot:
                            robot.state = Robot.STATE_SEARCHING
                            robot.found_gold_position = None
                            robot.robot_id_to_help = None
        
        # Clear pickup attempts for next epoch
        self.pickup_attempts = {}
    
    def step(self):
        """Execute one simulation step (one epoch)."""
        # All robots perform their actions in this epoch
        for robot in self.robots:
            self.robot_control(robot)
        
        # Process pickup attempts after all robots have acted
        self.process_pickup_attempts()
        
        # Increment epoch after all robots have acted
        self.environment.increment_epoch()
        
        # Increment step count
        self.step_count += 1
        
        # Update visualization
        self.visualization.update(self.step_count)
    
    def reset(self):
        """Reset the simulation."""
        self.environment.reset()
        self.robots.clear()
        self._initialize_robots()
        self.step_count = 0
        self.pickup_attempts = {}
        self.visualization.robots = self.robots
        self.visualization.update(self.step_count)
    
    def run(self):
        """Main simulation loop."""
        # Initial draw
        self.visualization.draw()
        
        # Initialize all robots in API
        for robot in self.robots:
            self.environment.update_robot_in_api(
                robot_id=robot.id,
                group=robot.group,
                x=robot.x,
                y=robot.y,
                robot_state=robot.state
            )
        
        print(f"\nGroup chat API files created:")
        print(f"  Group 0: {self.environment.group_chat_files[0]}")
        print(f"  Group 1: {self.environment.group_chat_files[1]}")
        print(f"Session ID: {self.environment.session_id}\n")
        
        while self.running:
            # Handle events
            event_result = self.visualization.handle_events()
            
            if event_result == False:
                # Quit
                self.running = False
            elif event_result == "step":
                # Manual step
                self.step()
            elif event_result == "reset":
                # Reset simulation
                self.reset()
            else:
                # Normal operation
                if not self.visualization.is_paused():
                    self.step()
            
            # Control frame rate
            self.visualization.tick(10)  # 10 FPS when running
        
        # Clean up
        self.environment.cleanup_api_files()
        self.visualization.quit()

def main():
    """Main entry point."""
    print("=== Cyber Physical Robots Simulation ===")
    print("Controls:")
    print("  SPACE - Pause/Resume simulation")
    print("  RIGHT ARROW - Step forward (when paused)")
    print("  R - Reset simulation")
    print("\nAlgorithm:")
    print("  1. Robots check group chat API for state updates")
    print("  2. If carrying (leader), move toward deposit")
    print("  3. If carrying (follower), follow leader's movements")
    print("  4. If asked to help, move towards requesting robot")
    print("  5. When both at gold, attempt pickup (exactly 2 robots)")
    print("  6. Otherwise, search randomly for gold")
    print("  7. When gold found, request help from closest robot")
    print("  8. Report position and state to group chat API")
    print("\nStarting simulation...")
    
    simulation = Simulation()
    simulation.run()
    
    print("\nSimulation ended.")
    print("API files cleaned up.")

if __name__ == "__main__":
    main()