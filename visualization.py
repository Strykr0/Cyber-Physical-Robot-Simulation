# visualization.py - Pygame visualization for Milestone 1
"""
Visualization System - Milestone 1
Renders the simulation environment with focus on basic components
"""

import pygame
import math

class Colors:
    WHITE = (255, 255, 255)
    BLACK = (0, 0, 0)
    GRAY = (128, 128, 128)
    LIGHT_GRAY = (192, 192, 192)
    DARK_GRAY = (64, 64, 64)
    
    # Robot colors
    GROUP1_ROBOT = (255, 100, 100)  # Red
    GROUP2_ROBOT = (100, 255, 255)  # Cyan
    
    # Environment colors
    GOLD = (255, 215, 0)
    DEPOSIT1 = (255, 180, 180)  # Light red
    DEPOSIT2 = (180, 255, 255)  # Light cyan
    
    # UI colors
    UI_BACKGROUND = (245, 245, 245)
    TEXT_COLOR = (50, 50, 50)
    HIGHLIGHT = (100, 150, 255)

class Visualizer:
    def __init__(self, grid_size=20):
        self.grid_size = grid_size
        self.cell_size = 30  # Larger cells for better visibility
        self.grid_width = grid_size * self.cell_size
        self.grid_height = grid_size * self.cell_size
        
        # UI dimensions
        self.ui_width = 350
        self.window_width = self.grid_width + self.ui_width + 30
        self.window_height = max(self.grid_height + 120, 700)
        
        # Initialize display
        self.screen = pygame.display.set_mode((self.window_width, self.window_height))
        pygame.display.set_caption("CPR Simulation - Milestone 1: Environment Design")
        
        # Initialize fonts
        pygame.font.init()
        self.title_font = pygame.font.Font(None, 28)
        self.font = pygame.font.Font(None, 22)
        self.small_font = pygame.font.Font(None, 18)
        
        # Layout positions
        self.grid_x = 15
        self.grid_y = 80
        self.ui_x = self.grid_width + 30
        self.ui_y = 80
    
    def render(self, environment, epoch, auto_mode, total_history, current_history_pos):
        """Main rendering function"""
        self.screen.fill(Colors.WHITE)
        
        # Draw title and status
        self.draw_header(epoch, auto_mode, total_history, current_history_pos)
        
        # Draw main grid
        self.draw_grid(environment)
        
        # Draw UI panel
        self.draw_ui_panel(environment, epoch)
        
        # Update display
        pygame.display.flip()
    
    def draw_header(self, epoch, auto_mode, total_history, current_history_pos):
        """Draw title and status information"""
        # Main title
        title = self.title_font.render("Cyber Physical Robots - Milestone 1", True, Colors.TEXT_COLOR)
        self.screen.blit(title, (15, 15))
        
        # Subtitle
        subtitle = self.font.render("Environment Design & Epoch Management", True, Colors.DARK_GRAY)
        self.screen.blit(subtitle, (15, 40))
        
        # Status information
        mode_text = "AUTO MODE" if auto_mode else "MANUAL MODE"
        mode_color = Colors.HIGHLIGHT if auto_mode else Colors.DARK_GRAY
        status = self.font.render(f"Epoch: {epoch} | {mode_text} | History: {current_history_pos}/{total_history}", 
                                True, mode_color)
        self.screen.blit(status, (15, 60))
    
    def draw_grid(self, environment):
        """Draw the main simulation grid with all components"""
        # Draw grid background
        grid_rect = pygame.Rect(self.grid_x, self.grid_y, self.grid_width, self.grid_height)
        pygame.draw.rect(self.screen, Colors.LIGHT_GRAY, grid_rect)
        pygame.draw.rect(self.screen, Colors.BLACK, grid_rect, 2)
        
        # Draw individual cells
        for y in range(self.grid_size):
            for x in range(self.grid_size):
                self.draw_cell(environment, x, y)
        
        # Draw grid lines
        for i in range(self.grid_size + 1):
            # Vertical lines
            start_x = self.grid_x + i * self.cell_size
            pygame.draw.line(self.screen, Colors.GRAY, 
                           (start_x, self.grid_y), 
                           (start_x, self.grid_y + self.grid_height))
            
            # Horizontal lines
            start_y = self.grid_y + i * self.cell_size
            pygame.draw.line(self.screen, Colors.GRAY, 
                           (self.grid_x, start_y), 
                           (self.grid_x + self.grid_width, start_y))
    
    def draw_cell(self, environment, x, y):
        """Draw a single grid cell with its contents"""
        cell_x = self.grid_x + x * self.cell_size
        cell_y = self.grid_y + y * self.cell_size
        cell_rect = pygame.Rect(cell_x, cell_y, self.cell_size, self.cell_size)
        
        # Draw cell background
        pygame.draw.rect(self.screen, Colors.WHITE, cell_rect)
        
        # Get cell from environment
        cell = environment.get_cell(x, y)
        if not cell:
            return
        
        center_x = cell_x + self.cell_size // 2
        center_y = cell_y + self.cell_size // 2
        
        # Draw deposit points first (as background)
        if cell.is_deposit:
            deposit_color = Colors.DEPOSIT1 if cell.deposit_group == 1 else Colors.DEPOSIT2
            pygame.draw.rect(self.screen, deposit_color, 
                           (cell_x + 2, cell_y + 2, self.cell_size - 4, self.cell_size - 4))
            
            # Draw deposit label
            label = self.small_font.render(f"D{cell.deposit_group}", True, Colors.BLACK)
            label_rect = label.get_rect(center=(center_x, center_y + 10))
            self.screen.blit(label, label_rect)
        
        # Draw gold bars
        if cell.gold_count > 0:
            gold_radius = min(8, self.cell_size // 4)
            pygame.draw.circle(self.screen, Colors.GOLD, (center_x, center_y - 5), gold_radius)
            pygame.draw.circle(self.screen, Colors.BLACK, (center_x, center_y - 5), gold_radius, 1)
            
            # Show count if more than 1
            if cell.gold_count > 1:
                count_text = self.small_font.render(str(cell.gold_count), True, Colors.BLACK)
                count_rect = count_text.get_rect(center=(center_x, center_y - 5))
                self.screen.blit(count_text, count_rect)
        
        # Draw robots at this position
        robots_here = environment.get_robots_at_position(x, y)
        if robots_here:
            self.draw_robots_at_cell(robots_here, center_x, center_y)
    
    def draw_robots_at_cell(self, robots, center_x, center_y):
        """Draw robots at a specific cell"""
        if len(robots) == 1:
            self.draw_single_robot(robots[0], center_x, center_y)
        else:
            self.draw_multiple_robots(robots, center_x, center_y)
    
    def draw_single_robot(self, robot, center_x, center_y):
        """Draw a single robot with direction indicator"""
        # Choose color based on group
        robot_color = Colors.GROUP1_ROBOT if robot.group == 1 else Colors.GROUP2_ROBOT
        
        # Draw robot body
        robot_radius = min(10, self.cell_size // 3)
        pygame.draw.circle(self.screen, robot_color, (center_x, center_y + 5), robot_radius)
        pygame.draw.circle(self.screen, Colors.BLACK, (center_x, center_y + 5), robot_radius, 2)
        
        # Draw direction indicator
        direction_length = robot_radius + 3
        direction_vectors = [(0, -direction_length), (direction_length, 0), 
                           (0, direction_length), (-direction_length, 0)]
        dx, dy = direction_vectors[robot.direction]
        
        end_x = center_x + dx
        end_y = center_y + 5 + dy
        pygame.draw.line(self.screen, Colors.BLACK, 
                        (center_x, center_y + 5), (end_x, end_y), 2)
        
        # Draw robot ID
        id_text = self.small_font.render(str(robot.id), True, Colors.BLACK)
        id_rect = id_text.get_rect(center=(center_x, center_y + 5))
        self.screen.blit(id_text, id_rect)
    
    def draw_multiple_robots(self, robots, center_x, center_y):
        """Draw multiple robots at the same position"""
        # Group by robot group
        group1_count = len([r for r in robots if r.group == 1])
        group2_count = len([r for r in robots if r.group == 2])
        
        # Draw stacked representation
        total_radius = min(12, self.cell_size // 3)
        
        # Draw background circle
        pygame.draw.circle(self.screen, Colors.LIGHT_GRAY, 
                         (center_x, center_y + 5), total_radius + 2)
        pygame.draw.circle(self.screen, Colors.BLACK, 
                         (center_x, center_y + 5), total_radius + 2, 2)
        
        # Draw group indicators as semi-circles
        if group1_count > 0:
            pygame.draw.arc(self.screen, Colors.GROUP1_ROBOT,
                          (center_x - total_radius, center_y + 5 - total_radius,
                           2 * total_radius, 2 * total_radius),
                          0, math.pi, 3)
        
        if group2_count > 0:
            pygame.draw.arc(self.screen, Colors.GROUP2_ROBOT,
                          (center_x - total_radius, center_y + 5 - total_radius,
                           2 * total_radius, 2 * total_radius),
                          math.pi, 2 * math.pi, 3)
        
        # Draw count
        count_text = self.small_font.render(str(len(robots)), True, Colors.BLACK)
        count_rect = count_text.get_rect(center=(center_x, center_y + 5))
        self.screen.blit(count_text, count_rect)
    
    def draw_ui_panel(self, environment, epoch):
        """Draw the information panel"""
        # Background
        ui_rect = pygame.Rect(self.ui_x, self.ui_y, self.ui_width - 20, self.window_height - 100)
        pygame.draw.rect(self.screen, Colors.UI_BACKGROUND, ui_rect)
        pygame.draw.rect(self.screen, Colors.GRAY, ui_rect, 2)
        
        current_y = self.ui_y + 15
        
        # Environment Statistics
        current_y = self.draw_section_title("Environment Statistics", current_y)
        
        env_summary = environment.get_environment_summary()
        stats_text = [
            f"Current Epoch: {epoch}",
            f"Grid Size: {env_summary['grid_size']}×{env_summary['grid_size']}",
            f"Total Gold: {env_summary['total_gold']}",
            f"Group 1 Score: {env_summary['scores'][0]}",
            f"Group 2 Score: {env_summary['scores'][1]}"
        ]
        
        for stat in stats_text:
            current_y = self.draw_text_line(stat, current_y)
        
        current_y += 20
        
        # Robot Status
        current_y = self.draw_section_title("Robot Status", current_y)
        
        robot_stats = [
            f"Total Robots: {env_summary['total_robots']}",
            f"Group 1 Robots: {env_summary['group1_robots']}",
            f"Group 2 Robots: {env_summary['group2_robots']}"
        ]
        
        for stat in robot_stats:
            current_y = self.draw_text_line(stat, current_y)
        
        current_y += 20
        
        # Robot Positions
        current_y = self.draw_section_title("Robot Positions (Sample)", current_y)
        
        # Show first 5 robots from each group
        group1_robots = [r for r in environment.robots if r.group == 1][:5]
        group2_robots = [r for r in environment.robots if r.group == 2][:5]
        
        current_y = self.draw_text_line("Group 1:", current_y, Colors.GROUP1_ROBOT)
        for robot in group1_robots:
            robot_info = f"  R{robot.id}: ({robot.x},{robot.y}) {robot.get_direction_name()}"
            current_y = self.draw_text_line(robot_info, current_y, size='small')
        
        current_y += 10
        current_y = self.draw_text_line("Group 2:", current_y, Colors.GROUP2_ROBOT)
        for robot in group2_robots:
            robot_info = f"  R{robot.id}: ({robot.x},{robot.y}) {robot.get_direction_name()}"
            current_y = self.draw_text_line(robot_info, current_y, size='small')
        
        current_y += 30
        
        # Controls
        current_y = self.draw_section_title("Controls", current_y)
        
        controls = [
            "SPACE - Toggle Auto/Manual",
            "S - Single Step",
            "→ - Forward in History",
            "← - Backward in History", 
            "R - Reset Simulation",
            "W - Generate World Report",
            "ESC/Q - Quit"
        ]
        
        for control in controls:
            current_y = self.draw_text_line(control, current_y, size='small')
        
        current_y += 20
        
        # Legend
        current_y = self.draw_section_title("Legend", current_y)
        self.draw_legend(current_y)
    
    def draw_section_title(self, title, y_pos):
        """Draw a section title"""
        title_surface = self.font.render(title, True, Colors.TEXT_COLOR)
        self.screen.blit(title_surface, (self.ui_x + 10, y_pos))
        
        # Draw underline
        pygame.draw.line(self.screen, Colors.GRAY, 
                        (self.ui_x + 10, y_pos + 20), 
                        (self.ui_x + 200, y_pos + 20))
        
        return y_pos + 30
    
    def draw_text_line(self, text, y_pos, color=None, size='normal'):
        """Draw a line of text"""
        if color is None:
            color = Colors.TEXT_COLOR
        
        font = self.small_font if size == 'small' else self.font
        text_surface = font.render(text, True, color)
        self.screen.blit(text_surface, (self.ui_x + 15, y_pos))
        
        return y_pos + (16 if size == 'small' else 20)
    
    def draw_legend(self, y_pos):
        """Draw legend for visual elements"""
        legend_items = [
            ("Group 1 Robots", Colors.GROUP1_ROBOT),
            ("Group 2 Robots", Colors.GROUP2_ROBOT),
            ("Gold Bars", Colors.GOLD),
            ("Group 1 Deposit", Colors.DEPOSIT1),
            ("Group 2 Deposit", Colors.DEPOSIT2)
        ]
        
        for item_name, color in legend_items:
            # Draw color indicator
            pygame.draw.circle(self.screen, color, (self.ui_x + 20, y_pos + 8), 8)
            pygame.draw.circle(self.screen, Colors.BLACK, (self.ui_x + 20, y_pos + 8), 8, 1)
            
            # Draw label
            label = self.small_font.render(item_name, True, Colors.TEXT_COLOR)
            self.screen.blit(label, (self.ui_x + 35, y_pos))
            
            y_pos += 18