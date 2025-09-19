# Additional utility file for saving/loading simulation states
# config.py - Configuration management
"""
Configuration Management
Handles simulation parameters and settings
"""

import json
import os

DEFAULT_CONFIG = {
    "simulation": {
        "grid_size": 20,
        "robots_per_group": 10,
        "initial_gold_bars": 30,
        "auto_mode_speed": 2,
        "random_seed": 42
    },
    "deposits": {
        "group1": {"x": 2, "y": 2},
        "group2": {"x": 17, "y": 17}
    },
    "visualization": {
        "cell_size": 30,
        "window_width": 1200,
        "window_height": 700,
        "show_robot_ids": True,
        "show_direction_indicators": True
    },
    "logging": {
        "save_world_reports": True,
        "save_communication_logs": True,
        "max_history_length": 1000
    }
}

def load_config(config_file="config.json"):
    """Load configuration from file or create default"""
    if os.path.exists(config_file):
        try:
            with open(config_file, 'r') as f:
                config = json.load(f)
            print(f"Configuration loaded from {config_file}")
            return config
        except Exception as e:
            print(f"Error loading config: {e}")
            print("Using default configuration")
    else:
        print("Config file not found, creating default configuration")
        save_config(DEFAULT_CONFIG, config_file)
    
    return DEFAULT_CONFIG.copy()

def save_config(config, config_file="config.json"):
    """Save configuration to file"""
    try:
        with open(config_file, 'w') as f:
            json.dump(config, f, indent=2)
        print(f"Configuration saved to {config_file}")
    except Exception as e:
        print(f"Error saving config: {e}")

def get_default_config():
    """Get default configuration"""
    return DEFAULT_CONFIG.copy()