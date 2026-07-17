import random
import numpy as np
import json
import uuid
import os

class Message:
    """Represents a radio message between robots."""
    def __init__(self, sender_id, receiver_id, content, delay=1):
        """
        Create a message.
        
        Args:
            sender_id: ID of sending robot
            receiver_id: ID of receiving robot
            content: Dictionary containing message data
            delay: Number of epochs before delivery
        """
        self.sender_id = sender_id
        self.receiver_id = receiver_id
        self.content = content
        self.delay = delay
        self.sent_epoch = None
    
    def to_dict(self):
        """Convert message to dictionary."""
        return {
            'sender_id': self.sender_id,
            'receiver_id': self.receiver_id,
            'content': self.content,
            'delay': self.delay,
            'sent_epoch': self.sent_epoch
        }

class Environment:
    def __init__(self, grid_size=20, num_gold=30, num_robots_per_group=10, message_delay=1, enable_logging=True):
        """
        Initialize the environment for the robot simulation.
        
        Args:
            grid_size: Size of the square grid (default 20x20)
            num_gold: Number of gold bars to randomly distribute
            num_robots_per_group: Number of robots per group
            message_delay: Default delay in epochs for message delivery
        """
        self.grid_size = grid_size
        self.num_gold = num_gold
        self.num_robots_per_group = num_robots_per_group
        self.message_delay = message_delay
        self.enable_logging = enable_logging
        
        # Grid to store gold bars (number of gold at each position)
        self.gold_grid = np.zeros((grid_size, grid_size), dtype=int)
        
        # Deposit points for each group (group 0 and group 1)
        self.deposit_points = {
            0: (2, 2),      # Group 0 deposit point
            1: (17, 17)     # Group 1 deposit point
        }
        
        # Scores for each group
        self.scores = {0: 0, 1: 0}
        
        # Initialize gold bars randomly
        self._initialize_gold()
        
        # Generate unique session ID
        self.session_id = str(uuid.uuid4())
        
        # Current epoch
        self.current_epoch = 0
        
        # Message system
        self.pending_messages = []  # Messages in transit
        self.robot_inboxes = {}     # {robot_id: [messages]}
        self.robot_outboxes = {}    # {robot_id: [messages]}
        
        # API directory for logging
        self.api_dir = "group_chat_api"
        self._initialize_api_dir()
        
    def _initialize_gold(self):
        """Randomly distribute gold bars across the grid."""
        available_positions = []
        
        # Get all positions except deposit points
        for x in range(self.grid_size):
            for y in range(self.grid_size):
                if (x, y) not in self.deposit_points.values():
                    available_positions.append((x, y))
        
        # Randomly select positions for gold
        gold_positions = random.sample(available_positions, min(self.num_gold, len(available_positions)))
        
        for pos in gold_positions:
            self.gold_grid[pos[1], pos[0]] = 1  # Note: numpy uses (row, col) = (y, x)
    
    def _initialize_api_dir(self):
        """Initialize API directory for logging."""
        if not self.enable_logging:
            self.log_file = None
            return
        if not os.path.exists(self.api_dir):
            os.makedirs(self.api_dir)
        
        # Create log file for this session
        self.log_file = f"{self.api_dir}/session_{self.session_id}.json"
        log_data = {
            "session_id": self.session_id,
            "message_delay": self.message_delay,
            "epochs": {}
        }
        with open(self.log_file, 'w') as f:
            json.dump(log_data, f, indent=2)
    
    def register_robot(self, robot_id):
        """Register a robot in the message system."""
        if robot_id not in self.robot_inboxes:
            self.robot_inboxes[robot_id] = []
        if robot_id not in self.robot_outboxes:
            self.robot_outboxes[robot_id] = []
    
    def send_message(self, sender_id, receiver_id, content, delay=None):
        """
        Send a message from one robot to another.
        
        Args:
            sender_id: ID of sending robot
            receiver_id: ID of receiving robot
            content: Dictionary with message content
            delay: Number of epochs before delivery (default: self.message_delay)
        """
        if delay is None:
            delay = self.message_delay
        
        message = Message(sender_id, receiver_id, content, delay)
        message.sent_epoch = self.current_epoch
        
        # Add to sender's outbox
        if sender_id in self.robot_outboxes:
            self.robot_outboxes[sender_id].append(message)
        
        # Add to pending messages
        self.pending_messages.append(message)
    
    def deliver_messages(self):
        """
        Deliver all messages that have reached their delay time.
        This is step 1 of each epoch.
        """
        messages_to_deliver = []
        remaining_messages = []
        
        for message in self.pending_messages:
            epochs_in_transit = self.current_epoch - message.sent_epoch
            
            if epochs_in_transit >= message.delay:
                # Time to deliver
                messages_to_deliver.append(message)
            else:
                # Still in transit
                remaining_messages.append(message)
        
        # Deliver messages to inboxes
        for message in messages_to_deliver:
            if message.receiver_id in self.robot_inboxes:
                self.robot_inboxes[message.receiver_id].append(message)
        
        # Update pending messages
        self.pending_messages = remaining_messages
        
        return len(messages_to_deliver)
    
    def get_inbox(self, robot_id):
        """
        Get all messages in robot's inbox.
        
        Args:
            robot_id: ID of robot
            
        Returns:
            List of Message objects
        """
        return self.robot_inboxes.get(robot_id, [])
    
    def clear_inbox(self, robot_id):
        """Clear robot's inbox after reading."""
        if robot_id in self.robot_inboxes:
            self.robot_inboxes[robot_id] = []
    
    def clear_outbox(self, robot_id):
        """Clear robot's outbox after sending."""
        if robot_id in self.robot_outboxes:
            self.robot_outboxes[robot_id] = []
    
    def log_epoch(self, robot_states, actions):
        """
        Log the current epoch state to file.
        
        Args:
            robot_states: Dictionary of robot states
            actions: Dictionary of robot actions
        """
        if not self.enable_logging:
            return
        try:
            with open(self.log_file, 'r') as f:
                log_data = json.load(f)
            
            epoch_key = str(self.current_epoch)
            log_data["epochs"][epoch_key] = {
                "robot_states": robot_states,
                "actions": actions,
                "messages_delivered": len([m for m in self.pending_messages if self.current_epoch - m.sent_epoch >= m.delay]),
                "scores": self.scores.copy()
            }
            
            with open(self.log_file, 'w') as f:
                json.dump(log_data, f, indent=2)
        except Exception as e:
            print(f"Warning: Could not log epoch: {e}")
    
    def increment_epoch(self):
        """Move to next epoch."""
        self.current_epoch += 1
    
    def get_gold_at(self, x, y):
        """Get number of gold bars at position (x, y)."""
        if 0 <= x < self.grid_size and 0 <= y < self.grid_size:
            return self.gold_grid[y, x]
        return 0
    
    def add_gold(self, x, y, amount=1):
        """Add gold at position (x, y)."""
        if 0 <= x < self.grid_size and 0 <= y < self.grid_size:
            self.gold_grid[y, x] += amount
    
    def remove_gold(self, x, y, amount=1):
        """Remove gold from position (x, y). Returns True if successful."""
        if 0 <= x < self.grid_size and 0 <= y < self.grid_size:
            if self.gold_grid[y, x] >= amount:
                self.gold_grid[y, x] -= amount
                return True
        return False
    
    def is_deposit_point(self, x, y, group=None):
        """Check if position is a deposit point, optionally for a specific group."""
        if group is not None:
            return self.deposit_points.get(group) == (x, y)
        return (x, y) in self.deposit_points.values()
    
    def get_deposit_point(self, group):
        """Get the deposit point coordinates for a group."""
        return self.deposit_points.get(group)
    
    def deposit_gold(self, group):
        """Deposit gold for a group and increment score."""
        self.scores[group] += 1
    
    def get_score(self, group):
        """Get the current score for a group."""
        return self.scores.get(group, 0)
    
    def reset(self):
        """Reset the environment to initial state."""
        self.gold_grid = np.zeros((self.grid_size, self.grid_size), dtype=int)
        self.scores = {0: 0, 1: 0}
        self._initialize_gold()
        self.current_epoch = 0
        
        # Reset message system
        self.pending_messages = []
        self.robot_inboxes = {}
        self.robot_outboxes = {}
        
        # Generate new session ID and reinitialize logging
        self.session_id = str(uuid.uuid4())
        self._initialize_api_dir()
    
    def cleanup_api_files(self):
        """Clean up API files."""
        try:
            if os.path.exists(self.log_file):
                pass  # Keep log file for analysis
        except:
            pass