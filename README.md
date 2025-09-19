# Cyber Physical Robots Simulation

## Overview

This project implements a simulation for the **Cyber Physical Robots** subject. It demonstrates distributed robot coordination in a grid world environment, focusing on group communication, gold collection, and intra-team cooperation.

The simulation environment was built with the help of Claude.ai and reviewed against the project’s requirements. Robots interact **only through group communication APIs**—no global positioning data is shared, ensuring compliance with the project rules and fostering a truly distributed system.

---

## Features Implemented

### ✅ Core Environment

* **20×20 Grid World** with full cell state management
* **Deposit Points**: Two static locations (Group 1: 2,2 | Group 2: 17,17)
* **Random Gold Distribution** with configurable density
* **Epoch-Based Control**: Manual or automated step progression

### ✅ Robot Management

* Dual group spawning (10 robots per group)
* Basic robot movement and orientation tracking
* Group-based communication (intra-group only)

### ✅ Communication & Coordination

* Robots broadcast discoveries via **group API**
* Communication logging with real-time display
* Event reporting and JSON world state export

### ✅ Visualization

* Pygame-based **real-time rendering** (30 FPS)
* Robots, gold, deposits, and statistics panel
* Interactive keyboard controls

---

## Robot Algorithm

1. **Searching State**
   Robots move randomly across the grid, scanning for gold.

2. **Gold Detection**
   When gold is detected, the robot switches to the *occupied* state, reports coordinates to the group API, and waits at the location.

3. **Helper Selection**

   * Available teammates calculate their displacement to the gold.
   * Displacements and IDs are reported to the group API.
   * The closest robot self-selects as the helper and moves to assist.

4. **Gold Collection & Scoring**
   Once two robots collect the gold, they update the score via the API and return to the *searching* state.

---

## Known Issues

* In extended simulations, a **tug-of-war effect** can occur: robots from different teams may repeatedly contest the same gold, leading to endless loops.
* This issue requires further refinement and will be addressed in the next milestone.

---

## File Structure

```
├── main.py                    # Main simulation runner
├── environment.py             # Grid world and state management
├── robot.py                   # Robot class and behavior
├── communication_logger.py    # Communication tracking
├── visualization.py           # Pygame rendering system
├── config.py                  # Configuration management
├── run_milestone1.py          # Launcher script
├── docs/                      # Reports and write-ups
│   └── report.md              # Short academic report
└── README.md                  # This file
```

---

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

---

## Controls

* **SPACE**: Toggle Auto/Manual mode
* **S**: Single epoch step (manual mode)
* **→**: Step forward in history
* **←**: Step backward in history
* **R**: Reset simulation
* **W**: Generate world report
* **ESC / Q**: Quit simulation

---

## Output Files

* `world_report_epoch_N_TIMESTAMP.json` – Complete simulation snapshot
* `config.json` – Configuration parameters
* Console log – Real-time communication and events

---

## Academic Use

This project provides a foundation for studying:

* **Distributed Systems** – Multi-agent coordination without centralized control
* **Communication Protocols** – Intra-group messaging and decision making
* **State Space Analysis** – Evolution of robots and environment over time
* **Emergent Behavior** – Group dynamics in resource competition

The modular design enables extension into pathfinding, consensus algorithms, and advanced coordination in future milestones.

---

## Repository

Repository link: https://github.com/Strykr0/Cyber-Physical-Robot-Simulation.git
