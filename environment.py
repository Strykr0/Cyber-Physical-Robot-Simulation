# environment.py - Core environment management
"""
Environment Class - Milestone 1
Manages the grid world, robots, gold, and deposits
"""

import random
from typing import List, Tuple, Dict, Any

class GridCell:
    def __init__(self):
        self.gold_count = 0
        self.is_deposit = False
        self.deposit_group = 0
    
    def add_gold(self, amount=1):
        self.gold_count += amount
    
    def remove_gold(self, amount=1):
        removed = min(self.gold_count, amount)
        self.gold_count -= removed
        return removed
    
    def set_deposit(self, group):
        self.is_deposit = True
        self.deposit_group = group

class Environment:
    def __init__(self, grid_size=20):
        self.grid_size = grid_size
        self.grid = [[GridCell() for _ in range(grid_size)] for _ in range(grid_size)]
        self.robots = []
        self.scores = [0, 0]  # Group 1 and Group 2 scores
        self.epoch_count = 0
        
        # Initialize random number generator with seed for reproducibility
        self.random_generator = random.Random(42)
    
    def reset(self):
        """Reset environment to initial empty state"""
        self.grid = [[GridCell() for _ in range(self.grid_size)] for _ in range(self.grid_size)]
        self.robots = []
        self.scores = [0, 0]
        self.epoch_count = 0
    
    def is_valid_position(self, x, y):
        """Check if coordinates are within grid bounds"""
        return 0 <= x < self.grid_size and 0 <= y < self.grid_size
    
    def get_cell(self, x, y):
        """Get cell at specific coordinates"""
        if self.is_valid_position(x, y):
            return self.grid[y][x]
        return None
    
    def place_deposit(self, x, y, group):
        """Place a deposit point for a specific group"""
        if self.is_valid_position(x, y):
            self.grid[y][x].set_deposit(group)
            print(f"Deposit for group {group} placed at ({x}, {y})")
    
    def place_gold_randomly(self, num_gold_bars):
        """Randomly place gold bars across the grid"""
        placed = 0
        attempts = 0
        max_attempts = num_gold_bars * 10  # Prevent infinite loop
        
        while placed < num_gold_bars and attempts < max_attempts:
            x = self.random_generator.randint(0, self.grid_size - 1)
            y = self.random_generator.randint(0, self.grid_size - 1)
            
            # Don't place gold on deposit points
            cell = self.get_cell(x, y)
            if cell and not cell.is_deposit:
                cell.add_gold()
                placed += 1
            
            attempts += 1
        
        print(f"Placed {placed} gold bars randomly across the grid")
    
    def add_robot(self, robot):
        """Add a robot to the environment"""
        self.robots.append(robot)
    
    # Need to remove Global positioning systems!

    def is_position_occupied_by_robot(self, x, y):
        """Check if position is occupied by any robot"""
        return any(robot.x == x and robot.y == y for robot in self.robots)
    
    def get_robots_at_position(self, x, y):
        """Get all robots at a specific position"""
        return [robot for robot in self.robots if robot.x == x and robot.y == y]
    
    def count_total_gold(self):
        """Count total gold bars in the environment"""
        total = 0
        for row in self.grid:
            for cell in row:
                total += cell.gold_count
        return total
    
    def get_gold_positions(self):
        """Get all positions with gold and their counts"""
        gold_positions = []
        for y in range(self.grid_size):
            for x in range(self.grid_size):
                if self.grid[y][x].gold_count > 0:
                    gold_positions.append({
                        'x': x, 
                        'y': y, 
                        'count': self.grid[y][x].gold_count
                    })
        return gold_positions
    
    def restore_gold_positions(self, gold_positions):
        """Restore gold positions from saved state"""
        # Clear existing gold
        for row in self.grid:
            for cell in row:
                cell.gold_count = 0
        
        # Restore gold from positions
        for gold_pos in gold_positions:
            if self.is_valid_position(gold_pos['x'], gold_pos['y']):
                self.grid[gold_pos['y']][gold_pos['x']].gold_count = gold_pos['count']
    
    def get_deposit_positions(self):
        """Get all deposit positions"""
        deposits = []
        for y in range(self.grid_size):
            for x in range(self.grid_size):
                cell = self.grid[y][x]
                if cell.is_deposit:
                    deposits.append({
                        'x': x, 
                        'y': y, 
                        'group': cell.deposit_group
                    })
        return deposits
    
    def get_scores(self):
        """Get current scores for both groups"""
        return self.scores.copy()
    
    def update_epoch(self):
        """Update environment state for new epoch"""
        self.epoch_count += 1
        # In Milestone 1, this is mainly for tracking

    def get_robot_vision(self, x, y, direction):
        """
        Get what a robot can see from its position - DISTRIBUTED SENSING
        Returns only what the robot can observe within its 8-position vision
        """
        visible_data = {
            'positions': [],
            'gold_locations': [],
            'visible_robots': [],
            'deposits_seen': []
        }
        
        # Get the 8 positions this robot can see
        visible_positions = self.get_visible_positions_for_robot(x, y, direction)
        
        for pos_x, pos_y in visible_positions:
            visible_data['positions'].append((pos_x, pos_y))
            
            # Check for gold at this position
            cell = self.get_cell(pos_x, pos_y)
            if cell and cell.gold_count > 0:
                visible_data['gold_locations'].append({
                    'position': (pos_x, pos_y),
                    'count': cell.gold_count
                })
            
            # Check for deposits
            if cell and cell.is_deposit:
                visible_data['deposits_seen'].append({
                    'position': (pos_x, pos_y),
                    'group': cell.deposit_group
                })
            
            # Check for other robots at this position
            for other_robot in self.robots:
                if other_robot.x == pos_x and other_robot.y == pos_y:
                    visible_data['visible_robots'].append({
                        'robot_id': other_robot.id,
                        'group': other_robot.group,
                        'position': (pos_x, pos_y),
                        'direction': other_robot.direction
                    })
        
        return visible_data
    
    def get_visible_positions_for_robot(self, x, y, direction):
        """
        Calculate the 8 positions a robot can see based on direction
        This implements the exact vision system from project requirements
        """
        visible_positions = []
        
        # Direction vectors: North(0,-1), East(1,0), South(0,1), West(-1,0)
        direction_vectors = [(0, -1), (1, 0), (0, 1), (-1, 0)]
        dx, dy = direction_vectors[direction]
        
        # First row: 3 positions directly in front
        for i in range(-1, 2):  # -1, 0, 1
            if direction in [0, 2]:  # North/South - vary x
                vis_x, vis_y = x + i, y + dy
            else:  # East/West - vary y  
                vis_x, vis_y = x + dx, y + i
                
            if self.is_valid_position(vis_x, vis_y):
                visible_positions.append((vis_x, vis_y))
        
        # Second row: 5 positions further out
        for i in range(-2, 3):  # -2, -1, 0, 1, 2
            if direction in [0, 2]:  # North/South - vary x
                vis_x, vis_y = x + i, y + 2 * dy
            else:  # East/West - vary y
                vis_x, vis_y = x + 2 * dx, y + i
                
            if self.is_valid_position(vis_x, vis_y):
                visible_positions.append((vis_x, vis_y))
        
        return visible_positions

    def get_environment_summary(self):
        """Get summary of current environment state"""
        return {
            'epoch': self.epoch_count,
            'grid_size': self.grid_size,
            'total_robots': len(self.robots),
            'group1_robots': len([r for r in self.robots if r.group == 1]),
            'group2_robots': len([r for r in self.robots if r.group == 2]),
            'total_gold': self.count_total_gold(),
            'scores': self.get_scores()
        }
