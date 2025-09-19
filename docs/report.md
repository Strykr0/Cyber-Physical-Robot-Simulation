# Cyber Physical Robots – Milestone 1 Proposal Report

## Abstract

This report outlines the first milestone in the development of a Cyber Physical Robots simulation. The project aims to study distributed coordination among robot teams in a grid world environment. This milestone established the simulation foundation, implemented intra-group communication, and designed a simple state-based robot algorithm. While initial behaviors are functional, limitations remain that will be addressed in subsequent milestones.

## 1. Introduction

Cyber Physical Systems (CPS) often require distributed agents to cooperate under resource constraints and communication limits. In this project, two robot teams compete to collect gold in a shared environment. The project is divided into milestones, with Milestone 1 focused on establishing the environment, implementing group communication, and validating a basic robot algorithm. Future milestones will introduce advanced decision-making, conflict resolution, and optimization techniques.

## 2. Simulation Environment

The environment consists of a **20×20 grid world** with the following features:

* Two **deposit points**, one for each team.
* **Random gold distribution** across the grid.
* **Team initialization**: 10 robots per group, starting in opposite halves.
* **Epoch-based simulation**, supporting both manual and automatic progression.
* **Real-time visualization** using Pygame for monitoring robot behaviors.

This environment provides a modular base for testing distributed robot behaviors under controlled conditions.

## 3. Communication Design

Robots communicate only through their **group communication API**, ensuring no global positioning data is shared. This aligns with project constraints and enforces distributed system behavior. All coordination relies on message exchanges within teams, without centralized control.

## 4. Robot Algorithm

Robots operate on a **state-based algorithm**:

1. **Searching**: Robots move randomly until gold is detected.
2. **Gold Detection**: The robot switches to an *occupied* state, reports coordinates, and waits.
3. **Helper Selection**:

   * Available robots calculate displacement using **Manhattan distance**.
   * The robot with the smallest distance is selected as helper.
   * **Tie-breaking rule**: If multiple candidates have equal distance, the first message received is accepted and the rest are rejected.
4. **Gold Collection**: Two robots collect the gold, update their score, and return to *searching*.
5. **Simplifications**: Multiple gold resources at the same coordinate are ignored for now and will be addressed in future development.

## 5. Current Limitations

* **Tug-of-war effect**: Robots from different teams can contest the same gold, leading to potential endless loops.
* **Simplified assumptions**: Multiple gold at a single location is disregarded in this milestone.
* **Efficiency**: Current robot behavior relies on random search without optimized exploration.

These limitations highlight areas for development in upcoming milestones.

## 6. Future Development (Next Milestones)

Planned improvements include:

1. **Conflict Resolution** – Mechanisms to prevent endless tug-of-war loops between teams.
2. **Multiple Resource Handling** – Correct management of simultaneous gold at a single coordinate.
3. **Advanced Exploration** – Pathfinding algorithms (e.g., BFS, A\*) to replace random search.
4. **Distributed Decision-Making** – Consensus algorithms for fairer task allocation.
5. **Performance Optimization** – Scaling the simulation to larger environments and more agents.
6. **Extended Scenarios** – Testing heterogeneous teams, dynamic obstacles, and variable communication delays.

## 7. Conclusion

Milestone 1 has delivered the essential foundation for the project, including a functional environment, compliant communication design, and a basic cooperative algorithm. While the current system exhibits limitations, it sets the stage for iterative refinement. Future milestones will expand functionality, improve robustness, and address key challenges, gradually developing the simulation into a more realistic and academically valuable platform.

## Repository

The source code and documentation are available at:
https://github.com/Strykr0/Cyber-Physical-Robot-Simulation.git
