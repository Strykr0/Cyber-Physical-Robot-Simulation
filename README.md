# Cyber Physical Robots — Term Project Simulation

A distributed multi-robot simulation for the **Cyber Physical Robots** course. Two groups of 10 robots search a 20×20 grid world for gold bars, coordinate in pairs through intra-group broadcast messages only, and carry bars to their group's deposit point. Every robot runs the **same control code**; there is no central coordinator and no shared global state.

## How to Run

```bash
pip install -r requirements.txt
python main.py            # pygame visualization (SPACE pause, RIGHT step, R reset)
python run_headless.py    # headless verification: python run_headless.py [epochs] [seeds...]
```

## Project Rules Implemented (per the project description)

* 20×20 grid, 2 groups × 10 robots, communication strictly intra-group.
* **Directional 8-cell vision**: 3 cells one step ahead, 5 cells two steps ahead, relative to facing (plus the robot's own cell).
* One action per epoch: turn, move forward, or act on the current cell.
* A gold bar is picked up **iff exactly two robots of the same group** on the cell perform *pick up* in the same epoch. The 4-robot case (a pair from each group) succeeds for both only if ≥ 2 bars are present; with 1 bar, both fail.
* A carrying pair must move in the same direction every epoch or the bar drops.
* Depositing at the group's deposit point (Group 0: (2,2), Group 1: (17,17)) scores a point.
* Formal epoch model: deliver messages → sense → decide (independently) → apply all actions simultaneously → next epoch. Messages travel with a configurable delay (default 1 epoch).

## Robot Algorithm — 5-State Design

Every robot runs the same state machine (`robot.py`):

**Finder** — starting state. Sweeps the grid in a lawnmower pattern seeded by spawn location (4-row hops matched to vision width; group 0 works upward, group 1 downward), and also heads to gold learned from `List_Gold` broadcasts. On seeing gold: claims the closest bar, broadcasts `List_Gold` with any excess coordinates, and enters **S_help**. While empty-handed it answers any `help_request` with `available`, and on `confirm_pair` it replies `joining` and becomes **H_paired**.

**S_help** — broadcasts `help_request` with the gold coordinate and walks to the bar. If other robots claim the same bar (tug-of-war), it is resolved deterministically by ID: the **lowest** claimant becomes **W_paired** with the **highest** claimant as its partner (who becomes **H_paired**); everyone in between returns to Finder with that bar temporarily ignored. A sole claimant becomes **W_gold**.

**W_gold** — waits on the bar and recruits: picks a robot from the `available` replies, sends `confirm_pair`, and pairs on `joining`. Busy or unresponsive candidates count as rejections; after 3 rejections (or the whole team answering `busy`) it abandons the bar and returns to Finder. While unpaired it re-broadcasts `help_request` every 8 epochs so teammates who have since freed up can answer.

**W_paired** — waits on the bar, pre-aligned to the agreed carry direction. On the partner's matching `ready` tag it acks with its own `ready` and both lift on the same epoch.

**H_paired** — travels to the partner's bar, aligns to the same carry direction, sends `ready` (position + orientation), and lifts in sync once the ack arrives.

Rules that keep the system live:

* Every state except Finder answers `help_request` with `busy`; a robot that owns the requested bar marks its reply *claimed*, telling late claimants to back off immediately.
* Every waiting state has a timeout back to Finder, with the abandoned bar ignored for ~50 epochs — no robot can be stranded (**deadlock freedom**).
* A robot standing on its target that senses no gold there abandons instantly (the bar was taken).
* Carrying pairs never desynchronize: both halves run the same deterministic movement function (prefer **turn left > forward > turn right**) from an identical position and orientation, so they always emit the same action.

All messages are broadcasts to the whole group; targeted messages carry a `to` field and are ignored by everyone else.

### Pickup synchronization (two-way ready handshake)

With message delay *d*: H sends `ready` at epoch E → W receives it at E+d, acks with its own `ready` → H reads the ack at E+2d and lifts, while W lifts d epochs after acking — both perform *pick up* on the **same epoch**, satisfying the exactly-two rule for any delay.

## Endgame

When the grid is empty and no pair is carrying, the simulation announces the winner (console + banner in the visualization): higher score wins, equal scores draw. The game stops stepping; R starts a rematch.

## Verification

`run_headless.py` runs seeded games without pygame and flags any robot stuck in the same non-Finder state and position for 100+ epochs. Current results: across 10 seeded runs (delays 1 and 2), **300/300 bars collected, 0 failed pickups, 0 pair desyncs, 0 deadlocks**; typical game length ~200 epochs.

## Files

| File | Purpose |
|---|---|
| `robot.py` | Per-robot control logic — the 5-state machine, messaging, search, carry movement |
| `environment.py` | Grid world, gold, deposits, scores, message transit/delivery, session logging |
| `main.py` | Simulation loop: formal epoch model, pickup/drop/desync arbitration, endgame |
| `visualization.py` | Pygame rendering: grid, robots, gold, score panel, winner banner |
| `run_headless.py` | Headless multi-seed test harness with deadlock detector |
| `group_chat_api/` | Per-session JSON logs of robot states and actions per epoch |
| `docs/report.md` | Milestone report notes |
