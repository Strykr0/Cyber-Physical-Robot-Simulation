# Cyber Physical Robots - Milestone 1: Environment Design

## Overview
This milestone focuses on the foundational environment design for the Cyber Physical Robots simulation, implementing basic world management, robot spawning, and epoch-based simulation control.

## Features Implemented

### ✅ Core Environment
- **20×20 Grid World**: Complete grid-based environment with cell management
- **Deposit Points**: Two deposit locations for robot groups (Group 1: 2,2 | Group 2: 17,17)
- **Random Gold Distribution**: Configurable random placement of gold bars
- **World State Management**: Complete state tracking and serialization

### ✅ Robot Management
- **Dual Group Spawning**: 10 robots per group with area-based initialization
  - Group 1: Upper half of grid (y: 0-9)
  - Group 2: Lower half of grid (y: 10-19)
- **Basic Robot Behavior**: Simple movement and turning actions
- **Position Tracking**: Real-time robot position and direction monitoring

### ✅ Epoch System
- **Auto Mode**: Continuous simulation with configurable speed
- **Manual Control**: Step-by-step epoch advancement
- **History Navigation**: Forward/backward navigation through simulation history
- **State Persistence**: Complete state saving and restoration

### ✅ Communication Logging
- **Intra-Group Communication**: Simulated communication within robot groups
- **Event Logging**: Comprehensive logging of all simulation events
- **World Reports**: Detailed JSON reports of simulation state
- **Real-time Communication Display**: Live communication tracking

### ✅ Visualization
- **Real-time Rendering**: Pygame-based visualization with 30 FPS
- **Multi-element Display**: Robots, gold, deposits, and grid overlay
- **Information Panel**: Live statistics and robot status
- **Interactive Controls**: Keyboard-based simulation control

## File Structure
```
├── main.py                    # Main simulation runner
├── environment.py             # Grid world and state management
├── robot.py                   # Basic robot class
├── communication_logger.py    # Communication tracking
├── visualization.py           # Pygame rendering system
├── config.py                  # Configuration management
├── run_milestone1.py          # Convenient launcher
└── README_Milestone1.md       # This file
```

## Installation & Running

### Requirements
```bash
pip install pygame>=2.0.0
```

### Running the Simulation
```bash
python main.py
# OR
python run_milestone1.py
```

## Controls
- **SPACE**: Toggle Auto/Manual mode
- **S**: Single epoch step (manual mode)
- **→**: Forward in history
- **←**: Backward in history  
- **R**: Reset simulation
- **W**: Generate world report
- **ESC/Q**: Quit simulation

## Mathematical Formalisms

### Environment State Space
The environment state at epoch `t` is defined as:
```
E(t) = {G(t), R(t), D, S(t)}
```
Where:
- `G(t)`: Gold distribution matrix (20×20)
- `R(t)`: Robot position and state vectors
- `D`: Static deposit point locations
- `S(t)`: Score vector for both groups

### Robot State Vector
Each robot `i` has state:
```
r_i(t) = (x_i(t), y_i(t), θ_i(t), g_i, a_i(t-1))
```
Where:
- `(x_i, y_i)`: Position coordinates
- `θ_i`: Direction (0=North, 1=East, 2=South, 3=West)
- `g_i`: Group membership {1, 2}
- `a_i(t-1)`: Previous action taken

### Communication Model
Intra-group communication follows:
```
C_g(t) = {m_1, m_2, ..., m_k} where g ∈ {1, 2}
```
Messages `m_i` are broadcast to all robots within the same group `g`.

## Output Files
- `world_report_epoch_N_TIMESTAMP.json`: Complete world state report
- `config.json`: Simulation configuration parameters
- Console output: Real-time communication and event logging

## Next Steps (Future Milestones)
1. **Advanced Robot AI**: Implement pathfinding and coordination algorithms
2. **Gold Collection Mechanics**: Two-robot coordination for pickup
3. **Distributed Decision Making**: Consensus algorithms for group coordination
4. **Performance Optimization**: Enhanced simulation speed and efficiency

## Academic Use
This simulation provides a foundation for studying:
- **Distributed Systems**: Multi-agent coordination
- **Communication Protocols**: Intra-group message passing
- **State Space Analysis**: Environment and robot state evolution
- **Emergent Behavior**: Group dynamics and coordination patterns

The modular design allows for easy extension and modification for research purposes.