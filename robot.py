# robot.py - Basic robot class for Milestone 1
"""
Robot Class - Milestone 1 with Distributed Sensing
Each robot only knows what it can see and what teammates communicate
"""

import random

class Robot:
    # Direction constants
    NORTH = 0
    EAST = 1
    SOUTH = 2
    WEST = 3
    
    DIRECTION_NAMES = ['North', 'East', 'South', 'West']
    DIRECTION_VECTORS = [(0, -1), (1, 0), (0, 1), (-1, 0)]  # (dx, dy) for each direction
    
    def __init__(self, robot_id, group, x, y):
        self.id = robot_id
        self.group = group
        self.x = x
        self.y = y
        self.direction = self.NORTH  # Start facing North
        
        # Robot's internal state - NO GLOBAL KNOWLEDGE
        self.last_action = None
        self.spawn_position = (x, y)
        self.history = []  # Robot's own action history
        self.messages_received = []  # Messages from teammates
        
        # Robot's local knowledge from sensing and communication
        self.known_gold_locations = set()  # Gold locations robot has seen
        self.known_teammate_positions = {}  # Last known positions of teammates
        self.current_sensor_data = None  # What robot currently sees
        
        # Decision making state
        self.exploration_target = None
        self.stuck_counter = 0
    
    def update_sensor_data(self, sensor_data, environment):
        """Update robot's sensor data - what it can currently see"""
        self.current_sensor_data = sensor_data
        
        # Update known gold locations from what robot can see
        for gold_info in sensor_data['gold_locations']:
            self.known_gold_locations.add(gold_info['position'])
        
        # Remove gold locations if robot sees they're empty now
        positions_checked = set(sensor_data['positions'])
        current_gold_positions = set(gold_info['position'] for gold_info in sensor_data['gold_locations'])
        
        # Remove known gold that robot can see is no longer there
        for pos in positions_checked:
            if pos in self.known_gold_locations and pos not in current_gold_positions:
                self.known_gold_locations.remove(pos)
    
    def receive_message(self, message):
        """Receive message from teammate - INTRA-GROUP COMMUNICATION ONLY"""
        if message.get('robot_id') != self.id:  # Don't receive own messages
            self.messages_received.append(message)
            
            # Process useful information from teammates
            if message.get('type') == 'POSITION_UPDATE':
                robot_id = message.get('robot_id')
                new_pos = message.get('new_position')
                self.known_teammate_positions[robot_id] = new_pos
            
            elif message.get('type') == 'GOLD_FOUND':
                gold_pos = message.get('position')
                if gold_pos:
                    self.known_gold_locations.add(gold_pos)
            
            elif message.get('type') == 'GOLD_DEPLETED':
                gold_pos = message.get('position')
                if gold_pos in self.known_gold_locations:
                    self.known_gold_locations.remove(gold_pos)
    
    def decide_action(self):
        """
        Robot decides action based ONLY on:
        1. Its current sensor data
        2. Its history  
        3. Messages from teammates
        NO GLOBAL KNOWLEDGE ALLOWED
        """
        # Simple decision logic for Milestone 1
        actions = ['move', 'turn_left', 'turn_right', 'idle']
        
        # If robot has been stuck (same position), try turning
        if self.stuck_counter > 3:
            self.stuck_counter = 0
            return random.choice(['turn_left', 'turn_right'])
        
        # If robot sees gold, report it to teammates and explore towards it
        if self.current_sensor_data and self.current_sensor_data['gold_locations']:
            # This would be expanded in later milestones for coordination
            pass
        
        # Simple exploration behavior
        # 70% chance to move forward, 30% chance to turn
        if random.random() < 0.7:
            return 'move'
        else:
            return random.choice(['turn_left', 'turn_right'])
    
    def add_to_history(self, action, epoch):
        """Add action to robot's personal history"""
        history_entry = {
            'epoch': epoch,
            'action': action,
            'position': (self.x, self.y),
            'direction': self.direction,
            'sensor_data': self.current_sensor_data
        }
        self.history.append(history_entry)
        
        # Keep only last 100 entries to prevent memory issues
        if len(self.history) > 100:
            self.history.pop(0)
        
        # Check if robot is stuck in same position
        if len(self.history) >= 2:
            prev_pos = self.history[-2]['position']
            curr_pos = self.history[-1]['position']
            if prev_pos == curr_pos:
                self.stuck_counter += 1
            else:
                self.stuck_counter = 0
    
    def turn_left(self):
        """Turn 90 degrees counter-clockwise"""
        self.direction = (self.direction - 1) % 4
    
    def turn_right(self):
        """Turn 90 degrees clockwise"""
        self.direction = (self.direction + 1) % 4
    
    def get_direction_name(self):
        """Get human-readable direction name"""
        return self.DIRECTION_NAMES[self.direction]
    
    def get_next_position(self):
        """Calculate position if robot moves forward"""
        dx, dy = self.DIRECTION_VECTORS[self.direction]
        return self.x + dx, self.y + dy
    
    def move_forward(self):
        """Move one step forward in current direction"""
        new_x, new_y = self.get_next_position()
        # Note: Actual movement should be validated by environment
        self.x = new_x
        self.y = new_y
    
    def get_distance_to(self, target_x, target_y):
        """Calculate Manhattan distance to target"""
        return abs(self.x - target_x) + abs(self.y - target_y)
    
    def get_local_knowledge_summary(self):
        """Get summary of what this robot knows (for debugging/reporting)"""
        return {
            'robot_id': self.id,
            'group': self.group,
            'position': (self.x, self.y),
            'direction': self.get_direction_name(),
            'known_gold_locations': list(self.known_gold_locations),
            'known_teammates': dict(self.known_teammate_positions),
            'messages_received_count': len(self.messages_received),
            'history_length': len(self.history)
        }
    
    def to_dict(self):
        """Convert robot to dictionary for serialization"""
        return {
            'id': self.id,
            'group': self.group,
            'x': self.x,
            'y': self.y,
            'direction': self.direction,
            'last_action': self.last_action,
            'spawn_position': self.spawn_position,
            'known_gold_locations': list(self.known_gold_locations),
            'known_teammate_positions': dict(self.known_teammate_positions)
        }
    
    @classmethod
    def from_dict(cls, data):
        """Create robot from dictionary"""
        robot = cls(data['id'], data['group'], data['x'], data['y'])
        robot.direction = data['direction']
        robot.last_action = data.get('last_action')
        robot.spawn_position = data.get('spawn_position', (data['x'], data['y']))
        robot.known_gold_locations = set(data.get('known_gold_locations', []))
        robot.known_teammate_positions = data.get('known_teammate_positions', {})
        return robot
    
    def __str__(self):
        return f"Robot {self.id} (Group {self.group}) at ({self.x}, {self.y}) facing {self.get_direction_name()}"

