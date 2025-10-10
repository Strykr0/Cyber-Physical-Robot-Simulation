import random
import numpy as np
import json
import uuid
import os

class Environment:
    def __init__(self, grid_size=20, num_gold=30, num_robots_per_group=10):
        """
        Initialize the environment for the robot simulation.
        
        Args:
            grid_size: Size of the square grid (default 20x20)
            num_gold: Number of gold bars to randomly distribute
            num_robots_per_group: Number of robots per group
        """
        self.grid_size = grid_size
        self.num_gold = num_gold
        self.num_robots_per_group = num_robots_per_group
        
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
        
        # Group chat API files
        self.api_dir = "group_chat_api"
        self.group_chat_files = {
            0: f"{self.api_dir}/group_0_{self.session_id}.json",
            1: f"{self.api_dir}/group_1_{self.session_id}.json"
        }
        
        # Initialize group chat API
        self._initialize_group_chat_api()
        
        # Current epoch
        self.current_epoch = 0
        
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
    
    def _initialize_group_chat_api(self):
        """Initialize group chat API JSON files."""
        # Create API directory if it doesn't exist
        if not os.path.exists(self.api_dir):
            os.makedirs(self.api_dir)
        
        # Initialize API for both groups
        for group in [0, 1]:
            api_data = {
                "session_id": self.session_id,
                "group": group,
                "epochs": {}
            }
            self._write_group_chat(group, api_data)
    
    def _write_group_chat(self, group, data):
        """Write data to group chat API file."""
        with open(self.group_chat_files[group], 'w') as f:
            json.dump(data, f, indent=2)
    
    def _read_group_chat(self, group):
        """Read data from group chat API file."""
        try:
            with open(self.group_chat_files[group], 'r') as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return {"session_id": self.session_id, "group": group, "epochs": {}}
    
    def update_robot_in_api(self, robot_id, group, x, y, robot_state=None, robot_id_to_help=None, last_move_direction=None):
        """
        Update robot information in the group chat API.
        
        Args:
            robot_id: ID of the robot
            group: Group number (0 or 1)
            x, y: Robot position
            robot_state: State of the robot (e.g., "searching", "going_to_help", "carrying")
            robot_id_to_help: If helping someone, the ID of the robot to help
            last_move_direction: Last direction the robot moved (for follower sync)
        """
        data = self._read_group_chat(group)
        
        # Get current epoch
        epoch_key = str(self.current_epoch)
        
        # Initialize epoch if not exists
        if epoch_key not in data["epochs"]:
            data["epochs"][epoch_key] = {}
        
        # Create robot entry
        robot_entry = {
            "position": [x, y],
            "robot_state": robot_state if robot_state else "searching",
            "robot_id_to_help": robot_id_to_help,
            "last_move_direction": last_move_direction
        }
        
        # Update robot data
        data["epochs"][epoch_key][str(robot_id)] = robot_entry
        
        # Write back to file
        self._write_group_chat(group, data)
    
    def get_group_chat_data(self, group, epoch=None):
        """
        Get group chat data for a specific epoch.
        
        Args:
            group: Group number (0 or 1)
            epoch: Epoch number (default: current epoch)
            
        Returns:
            Dictionary of robot data for the epoch
        """
        data = self._read_group_chat(group)
        
        if epoch is None:
            epoch = self.current_epoch
        
        epoch_key = str(epoch)
        
        if epoch_key in data["epochs"]:
            return data["epochs"][epoch_key]
        return {}
    
    def request_help(self, requester_id, helper_id, group):
        """
        Robot requests help from another robot.
        
        Args:
            requester_id: ID of robot requesting help
            helper_id: ID of robot to help
            group: Group number
        """
        data = self._read_group_chat(group)
        epoch_key = str(self.current_epoch)
        
        if epoch_key not in data["epochs"]:
            data["epochs"][epoch_key] = {}
        
        # Update helper robot's state
        if str(helper_id) in data["epochs"][epoch_key]:
            data["epochs"][epoch_key][str(helper_id)]["robot_state"] = "going_to_help"
            data["epochs"][epoch_key][str(helper_id)]["robot_id_to_help"] = requester_id
        else:
            # Create entry for helper if doesn't exist
            data["epochs"][epoch_key][str(helper_id)] = {
                "position": None,  # Will be updated when robot reports
                "robot_state": "going_to_help",
                "robot_id_to_help": requester_id
            }
        
        self._write_group_chat(group, data)
    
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
        
        # Generate new session ID and reinitialize API
        self.session_id = str(uuid.uuid4())
        self.group_chat_files = {
            0: f"{self.api_dir}/group_0_{self.session_id}.json",
            1: f"{self.api_dir}/group_1_{self.session_id}.json"
        }
        self._initialize_group_chat_api()
    
    def cleanup_api_files(self):
        """Clean up API files."""
        for group in [0, 1]:
            try:
                if os.path.exists(self.group_chat_files[group]):
                    os.remove(self.group_chat_files[group])
            except:
                pass