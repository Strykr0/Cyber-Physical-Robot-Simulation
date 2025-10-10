import math

class Robot:
    # Direction constants
    NORTH = 0
    EAST = 1
    SOUTH = 2
    WEST = 3
    
    # State constants
    STATE_SEARCHING = "searching"
    STATE_GOING_TO_HELP = "going_to_help"
    STATE_MOVING_TO_GOLD = "moving_to_gold"
    STATE_WAITING_FOR_HELP = "waiting_for_help"
    STATE_CARRYING = "carrying"
    STATE_ATTEMPTING_PICKUP = "attempting_pickup"
    STATE_CARRYING_LEADER = "carrying_leader"
    STATE_CARRYING_FOLLOWER = "carrying_follower"
    
    def __init__(self, robot_id, group, x, y, direction=NORTH):
        """
        Initialize a robot.
        
        Args:
            robot_id: Unique identifier for this robot
            group: Group number (0 or 1)
            x, y: Initial position
            direction: Initial facing direction (NORTH, EAST, SOUTH, WEST)
        """
        self.id = robot_id
        self.group = group
        self.x = x
        self.y = y
        self.direction = direction
        self.carrying_gold = False
        self.partner_id = None  # ID of robot carrying gold together
        self.state = self.STATE_SEARCHING
        self.target_position = None  # Target position to move to
        self.robot_id_to_help = None  # ID of robot this robot is helping
        self.found_gold_position = None  # Position of gold found
        self.last_move_direction = None  # Last direction moved (for follower to sync)
        self.is_leader = False  # True if this robot is leading the carry
        
    def get_position(self):
        """Get current position as tuple (x, y)."""
        return (self.x, self.y)
    
    def get_direction(self):
        """Get current direction."""
        return self.direction
    
    def turn_north(self):
        """Turn to face north."""
        self.direction = self.NORTH
    
    def turn_east(self):
        """Turn to face east."""
        self.direction = self.EAST
    
    def turn_south(self):
        """Turn to face south."""
        self.direction = self.SOUTH
    
    def turn_west(self):
        """Turn to face west."""
        self.direction = self.WEST
    
    def turn_to_direction(self, direction):
        """Turn to a specific direction."""
        self.direction = direction
    
    def move_forward(self, grid_size):
        """
        Move one step forward in the current direction.
        
        Args:
            grid_size: Size of the grid (to check bounds)
            
        Returns:
            True if move was successful, False if out of bounds
        """
        new_x, new_y = self.x, self.y
        
        if self.direction == self.NORTH:
            new_y += 1
        elif self.direction == self.SOUTH:
            new_y -= 1
        elif self.direction == self.EAST:
            new_x += 1
        elif self.direction == self.WEST:
            new_x -= 1
        
        # Check bounds
        if 0 <= new_x < grid_size and 0 <= new_y < grid_size:
            self.x = new_x
            self.y = new_y
            self.last_move_direction = self.direction
            return True
        return False
    
    def get_vision_positions(self):
        """
        Get the 8 positions the robot can see based on its direction.
        Returns list of (x, y) tuples for visible positions.
        
        Vision pattern (for NORTH):
        Row 2: (x-2,y+2) (x-1,y+2) (x,y+2) (x+1,y+2) (x+2,y+2)
        Row 1: (x-1,y+1) (x,y+1) (x+1,y+1)
        """
        positions = []
        
        if self.direction == self.NORTH:
            # First row (3 positions)
            for dx in [-1, 0, 1]:
                positions.append((self.x + dx, self.y + 1))
            # Second row (5 positions)
            for dx in [-2, -1, 0, 1, 2]:
                positions.append((self.x + dx, self.y + 2))
                
        elif self.direction == self.SOUTH:
            # First row (3 positions)
            for dx in [-1, 0, 1]:
                positions.append((self.x + dx, self.y - 1))
            # Second row (5 positions)
            for dx in [-2, -1, 0, 1, 2]:
                positions.append((self.x + dx, self.y - 2))
                
        elif self.direction == self.EAST:
            # First row (3 positions)
            for dy in [-1, 0, 1]:
                positions.append((self.x + 1, self.y + dy))
            # Second row (5 positions)
            for dy in [-2, -1, 0, 1, 2]:
                positions.append((self.x + 2, self.y + dy))
                
        elif self.direction == self.WEST:
            # First row (3 positions)
            for dy in [-1, 0, 1]:
                positions.append((self.x - 1, self.y + dy))
            # Second row (5 positions)
            for dy in [-2, -1, 0, 1, 2]:
                positions.append((self.x - 2, self.y + dy))
        
        return positions
    
    def visualize_vision(self, environment):
        """
        Get what the robot can see in its vision range.
        
        Args:
            environment: The Environment object
            
        Returns:
            Dictionary with visible information:
            - 'positions': list of (x, y) positions
            - 'gold_positions': list of (x, y) where gold is visible
            - 'gold_counts': dict of {(x, y): count} for positions with gold
        """
        vision_positions = self.get_vision_positions()
        gold_positions = []
        gold_counts = {}
        
        for pos in vision_positions:
            x, y = pos
            # Check if position is within grid bounds
            if 0 <= x < environment.grid_size and 0 <= y < environment.grid_size:
                gold_count = environment.get_gold_at(x, y)
                if gold_count > 0:
                    gold_positions.append(pos)
                    gold_counts[pos] = gold_count
        
        return {
            'positions': vision_positions,
            'gold_positions': gold_positions,
            'gold_counts': gold_counts,
            'my_position': (self.x, self.y),
            'direction': self.direction
        }
    
    def find_closest_gold(self, vision_data):
        """
        Find the closest gold position from vision data.
        
        Args:
            vision_data: Dictionary from visualize_vision()
            
        Returns:
            Tuple (x, y) of closest gold position, or None if no gold visible
        """
        if not vision_data['gold_positions']:
            return None
        
        min_distance = float('inf')
        closest_gold = None
        
        for gold_pos in vision_data['gold_positions']:
            distance = self.calculate_distance(self.get_position(), gold_pos)
            if distance < min_distance:
                min_distance = distance
                closest_gold = gold_pos
        
        return closest_gold
    
    def calculate_distance(self, pos1, pos2):
        """Calculate Manhattan distance between two positions."""
        return abs(pos1[0] - pos2[0]) + abs(pos1[1] - pos2[1])
    
    def find_closest_robot(self, group_chat_data):
        """
        Find the closest robot from group chat data.
        
        Args:
            group_chat_data: Dictionary from environment.get_group_chat_data()
            
        Returns:
            Robot ID of closest robot, or None if no robots found
        """
        min_distance = float('inf')
        closest_robot_id = None
        
        for robot_id_str, robot_data in group_chat_data.items():
            robot_id = int(robot_id_str)
            
            # Don't consider self
            if robot_id == self.id:
                continue
            
            # Check if robot has position data
            if robot_data.get('position') is None:
                continue
            
            robot_pos = tuple(robot_data['position'])
            distance = self.calculate_distance(self.get_position(), robot_pos)
            
            if distance < min_distance:
                min_distance = distance
                closest_robot_id = robot_id
        
        return closest_robot_id
    
    def move_towards_target(self, target_pos, grid_size):
        """
        Move one step towards a target position.
        
        Args:
            target_pos: Tuple (x, y) of target position
            grid_size: Size of the grid
            
        Returns:
            True if moved, False otherwise
        """
        if target_pos is None:
            return False
        
        tx, ty = target_pos
        
        # Determine best direction to move
        dx = tx - self.x
        dy = ty - self.y
        
        # Prioritize larger difference
        if abs(dx) > abs(dy):
            # Move horizontally
            if dx > 0:
                self.turn_to_direction(self.EAST)
            else:
                self.turn_to_direction(self.WEST)
        else:
            # Move vertically
            if dy > 0:
                self.turn_to_direction(self.NORTH)
            else:
                self.turn_to_direction(self.SOUTH)
        
        # Try to move forward
        return self.move_forward(grid_size)
    
    def pick_up_gold(self):
        """Mark robot as attempting to pick up gold."""
        # This is a request that will be processed by the simulation
        pass
    
    def drop_gold(self):
        """Drop carried gold."""
        self.carrying_gold = False
        self.partner_id = None
        self.is_leader = False
        self.state = self.STATE_SEARCHING
    
    def attempt_pickup(self):
        """Mark that robot is attempting to pick up gold this turn."""
        return self.state == self.STATE_ATTEMPTING_PICKUP
    
    def set_carrying_leader(self, partner_id):
        """Set this robot as the leader carrying gold."""
        self.carrying_gold = True
        self.partner_id = partner_id
        self.state = self.STATE_CARRYING_LEADER
        self.is_leader = True
    
    def set_carrying_follower(self, partner_id):
        """Set this robot as the follower carrying gold."""
        self.carrying_gold = True
        self.partner_id = partner_id
        self.state = self.STATE_CARRYING_FOLLOWER
        self.is_leader = False
    
    def __repr__(self):
        """String representation of robot."""
        dir_str = ['N', 'E', 'S', 'W'][self.direction]
        return f"Robot(id={self.id}, group={self.group}, pos=({self.x},{self.y}), dir={dir_str}, state={self.state})"