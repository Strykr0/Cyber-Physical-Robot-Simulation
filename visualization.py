import pygame
import sys

class Visualization:
    # Colors
    WHITE = (255, 255, 255)
    BLACK = (0, 0, 0)
    GRAY = (200, 200, 200)
    DARK_GRAY = (100, 100, 100)
    GOLD = (255, 215, 0)
    RED = (255, 100, 100)
    BLUE = (100, 100, 255)
    DARK_RED = (180, 0, 0)
    DARK_BLUE = (0, 0, 180)
    GREEN = (0, 255, 0)
    LIGHT_GREEN = (200, 255, 200)
    LIGHT_RED = (255, 200, 200)
    LIGHT_BLUE = (200, 200, 255)
    
    def __init__(self, environment, robots, cell_size=35):
        """
        Initialize the visualization.
        
        Args:
            environment: Environment object
            robots: List of Robot objects
            cell_size: Size of each grid cell in pixels
        """
        pygame.init()
        
        self.environment = environment
        self.robots = robots
        self.cell_size = cell_size
        self.grid_size = environment.grid_size
        
        # Calculate window size
        self.grid_width = self.grid_size * cell_size
        self.grid_height = self.grid_size * cell_size
        self.info_panel_width = 250
        self.window_width = self.grid_width + self.info_panel_width
        self.window_height = self.grid_height
        
        # Create window
        self.screen = pygame.display.set_mode((self.window_width, self.window_height))
        pygame.display.set_caption("Cyber Physical Robots Simulation")
        
        # Font
        self.font = pygame.font.Font(None, 24)
        self.small_font = pygame.font.Font(None, 18)
        
        # Simulation state
        self.paused = True
        self.step_count = 0
        self.game_over = None  # None, or (winner, score0, score1)
        
        # Clock for controlling frame rate
        self.clock = pygame.time.Clock()
        
    def handle_events(self):
        """
        Handle pygame events.
        
        Returns:
            False if should quit, True otherwise
        """
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE:
                    # Toggle pause
                    self.paused = not self.paused
                elif event.key == pygame.K_RIGHT:
                    # Step forward (only when paused)
                    if self.paused:
                        return "step"
                elif event.key == pygame.K_r:
                    # Reset
                    return "reset"
        return True
    
    def draw_grid(self):
        """Draw the grid lines."""
        for x in range(self.grid_size + 1):
            pygame.draw.line(self.screen, self.GRAY, 
                           (x * self.cell_size, 0), 
                           (x * self.cell_size, self.grid_height), 1)
        for y in range(self.grid_size + 1):
            pygame.draw.line(self.screen, self.GRAY, 
                           (0, y * self.cell_size), 
                           (self.grid_width, y * self.cell_size), 1)
    
    def draw_deposit_points(self):
        """Draw deposit points for each group."""
        for group, (x, y) in self.environment.deposit_points.items():
            color = self.LIGHT_RED if group == 0 else self.LIGHT_BLUE
            rect = pygame.Rect(x * self.cell_size, 
                             (self.grid_size - 1 - y) * self.cell_size, 
                             self.cell_size, self.cell_size)
            pygame.draw.rect(self.screen, color, rect)
            
            # Draw D for deposit
            text = self.small_font.render('D', True, self.BLACK)
            text_rect = text.get_rect(center=rect.center)
            self.screen.blit(text, text_rect)
    
    def draw_gold(self):
        """Draw gold bars on the grid."""
        for y in range(self.grid_size):
            for x in range(self.grid_size):
                gold_count = self.environment.get_gold_at(x, y)
                if gold_count > 0:
                    # Convert y to screen coordinates (flip y-axis)
                    screen_y = (self.grid_size - 1 - y) * self.cell_size
                    center_x = x * self.cell_size + self.cell_size // 2
                    center_y = screen_y + self.cell_size // 2
                    
                    # Draw gold circle
                    pygame.draw.circle(self.screen, self.GOLD, 
                                     (center_x, center_y), self.cell_size // 4)
                    
                    # Draw count if more than 1
                    if gold_count > 1:
                        text = self.small_font.render(str(gold_count), True, self.BLACK)
                        text_rect = text.get_rect(center=(center_x, center_y))
                        self.screen.blit(text, text_rect)
    
    def draw_robots(self):
        """Draw all robots on the grid."""
        # Group robots by position for better visualization
        position_robots = {}
        for robot in self.robots:
            pos = (robot.x, robot.y)
            if pos not in position_robots:
                position_robots[pos] = []
            position_robots[pos].append(robot)
        
        # Draw robots
        for pos, robots_at_pos in position_robots.items():
            x, y = pos
            screen_y = (self.grid_size - 1 - y) * self.cell_size
            
            # Calculate positions for multiple robots at same location
            num_robots = len(robots_at_pos)
            for i, robot in enumerate(robots_at_pos):
                # Offset position if multiple robots
                offset_x = (i % 2) * (self.cell_size // 4) + self.cell_size // 4
                offset_y = (i // 2) * (self.cell_size // 4) + self.cell_size // 4
                
                center_x = x * self.cell_size + offset_x
                center_y = screen_y + offset_y
                
                # Choose color based on group
                color = self.RED if robot.group == 0 else self.BLUE
                
                # Draw robot as circle
                radius = self.cell_size // 6
                pygame.draw.circle(self.screen, color, (center_x, center_y), radius)
                
                # Draw direction indicator
                dir_length = self.cell_size // 4
                if robot.direction == robot.NORTH:
                    end_pos = (center_x, center_y - dir_length)
                elif robot.direction == robot.SOUTH:
                    end_pos = (center_x, center_y + dir_length)
                elif robot.direction == robot.EAST:
                    end_pos = (center_x + dir_length, center_y)
                elif robot.direction == robot.WEST:
                    end_pos = (center_x - dir_length, center_y)
                
                pygame.draw.line(self.screen, self.BLACK, 
                               (center_x, center_y), end_pos, 2)
                
                # Draw small indicator if carrying gold
                if robot.carrying_gold:
                    pygame.draw.circle(self.screen, self.GOLD, 
                                     (center_x, center_y), radius // 2)
    
    def draw_info_panel(self):
        """Draw information panel on the right side."""
        panel_x = self.grid_width
        
        # Background
        pygame.draw.rect(self.screen, self.DARK_GRAY, 
                        (panel_x, 0, self.info_panel_width, self.window_height))
        
        # Title
        y_offset = 20
        title = self.font.render("Simulation Info", True, self.WHITE)
        self.screen.blit(title, (panel_x + 10, y_offset))
        y_offset += 40
        
        # Step count
        step_text = self.small_font.render(f"Step: {self.step_count}", True, self.WHITE)
        self.screen.blit(step_text, (panel_x + 10, y_offset))
        y_offset += 25
        
        # Pause state
        state_text = "PAUSED" if self.paused else "RUNNING"
        state_color = self.GOLD if self.paused else self.GREEN
        state = self.small_font.render(f"State: {state_text}", True, state_color)
        self.screen.blit(state, (panel_x + 10, y_offset))
        y_offset += 35
        
        # Scores
        score_title = self.font.render("Scores:", True, self.WHITE)
        self.screen.blit(score_title, (panel_x + 10, y_offset))
        y_offset += 25
        
        group0_score = self.small_font.render(
            f"Group 0 (Red): {self.environment.get_score(0)}", 
            True, self.RED
        )
        self.screen.blit(group0_score, (panel_x + 10, y_offset))
        y_offset += 25
        
        group1_score = self.small_font.render(
            f"Group 1 (Blue): {self.environment.get_score(1)}", 
            True, self.BLUE
        )
        self.screen.blit(group1_score, (panel_x + 10, y_offset))
        y_offset += 35
        
        # Gold remaining
        total_gold = self.environment.gold_grid.sum()
        gold_text = self.small_font.render(f"Gold remaining: {total_gold}", True, self.GOLD)
        self.screen.blit(gold_text, (panel_x + 10, y_offset))
        y_offset += 35
        
        # Controls
        controls_title = self.font.render("Controls:", True, self.WHITE)
        self.screen.blit(controls_title, (panel_x + 10, y_offset))
        y_offset += 25
        
        controls = [
            "SPACE - Pause/Resume",
            "RIGHT - Step Forward",
            "R - Reset"
        ]
        
        for control in controls:
            text = self.small_font.render(control, True, self.WHITE)
            self.screen.blit(text, (panel_x + 10, y_offset))
            y_offset += 20
    
    def set_game_over(self, winner, score0=0, score1=0):
        """winner: 0, 1, 'draw', or None to clear."""
        self.game_over = None if winner is None else (winner, score0, score1)

    def draw_game_over(self):
        """Banner across the grid once all gold has been deposited."""
        if self.game_over is None:
            return
        winner, s0, s1 = self.game_over
        if winner == 0:
            text, color = f"GROUP 0 (RED) WINS  {s0} : {s1}", self.DARK_RED
        elif winner == 1:
            text, color = f"GROUP 1 (BLUE) WINS  {s1} : {s0}", self.DARK_BLUE
        else:
            text, color = f"DRAW  {s0} : {s1}", self.BLACK

        banner_h = 80
        banner = pygame.Rect(0, self.grid_height // 2 - banner_h // 2,
                             self.grid_width, banner_h)
        overlay = pygame.Surface((banner.width, banner.height))
        overlay.fill(self.WHITE)
        overlay.set_alpha(230)
        self.screen.blit(overlay, banner.topleft)
        pygame.draw.rect(self.screen, color, banner, 3)

        title = self.font.render("ALL GOLD DEPOSITED", True, self.BLACK)
        verdict = self.font.render(text, True, color)
        self.screen.blit(title, title.get_rect(center=(banner.centerx, banner.centery - 16)))
        self.screen.blit(verdict, verdict.get_rect(center=(banner.centerx, banner.centery + 16)))

    def draw(self):
        """Draw everything."""
        # Clear screen
        self.screen.fill(self.WHITE)

        # Draw components
        self.draw_deposit_points()
        self.draw_gold()
        self.draw_grid()
        self.draw_robots()
        self.draw_info_panel()
        self.draw_game_over()

        # Update display
        pygame.display.flip()
    
    def update(self, step_count):
        """Update the visualization with new step count."""
        self.step_count = step_count
        self.draw()
    
    def is_paused(self):
        """Check if simulation is paused."""
        return self.paused
    
    def tick(self, fps=60):
        """Tick the clock to control frame rate."""
        self.clock.tick(fps)
    
    def quit(self):
        """Clean up and quit pygame."""
        pygame.quit()