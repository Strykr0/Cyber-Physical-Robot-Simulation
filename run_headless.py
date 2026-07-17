"""
Headless test harness — runs the simulation without pygame and checks for
deadlocks: any robot stuck in the same non-Finder state at the same position
for STUCK_LIMIT consecutive epochs is reported.

Usage:
    python run_headless.py [epochs] [seeds...]
    python run_headless.py 600 1 2 3 4 5
"""

import sys
from main import Simulation
from robot import Robot

STUCK_LIMIT = 100


def run(seed, epochs, verbose=False):
    sim = Simulation(message_delay=1, use_viz=False, seed=seed, enable_logging=False)
    env = sim.environment
    initial_gold = int(env.gold_grid.sum())

    stuck_counter = {r.id: 0 for r in sim.robots}
    last_sig = {r.id: None for r in sim.robots}
    deadlocks = []

    for _ in range(epochs):
        sim.step()
        if sim.game_over:
            break

        # Deadlock detector
        for r in sim.robots:
            sig = (r.state, r.get_position(), r.carrying_gold)
            if r.state != Robot.STATE_FINDER and sig == last_sig[r.id]:
                stuck_counter[r.id] += 1
                if stuck_counter[r.id] == STUCK_LIMIT:
                    deadlocks.append((env.current_epoch, r.id, sig))
                    print(f"  🔴 DEADLOCK? robot {r.id} stuck {STUCK_LIMIT} epochs in {sig}")
            else:
                stuck_counter[r.id] = 0
            last_sig[r.id] = sig

        if verbose and env.current_epoch % 100 == 0:
            states = {}
            for r in sim.robots:
                states[r.state] = states.get(r.state, 0) + 1
            print(f"  epoch {env.current_epoch:4d}  scores={env.scores}  "
                  f"gold_left={int(env.gold_grid.sum())}  states={states}")

    remaining = int(env.gold_grid.sum())
    collected = env.scores[0] + env.scores[1]
    print(f"\nSeed {seed}: {sim.step_count} epochs | scores G0={env.scores[0]} G1={env.scores[1]} "
          f"| collected {collected}/{initial_gold} | gold left {remaining} "
          f"| deadlocks: {len(deadlocks)}")
    final_states = {}
    for r in sim.robots:
        final_states[r.state] = final_states.get(r.state, 0) + 1
    print(f"  final states: {final_states}")
    return env.scores, deadlocks


def main():
    epochs = int(sys.argv[1]) if len(sys.argv) > 1 else 600
    seeds = [int(s) for s in sys.argv[2:]] or [1, 2, 3]

    total_deadlocks = 0
    total_score = 0
    for seed in seeds:
        print(f"\n===== Seed {seed} =====")
        scores, deadlocks = run(seed, epochs, verbose=True)
        total_deadlocks += len(deadlocks)
        total_score += scores[0] + scores[1]

    print(f"\n{'='*60}")
    print(f"TOTAL: {total_score} gold deposited across {len(seeds)} runs, "
          f"{total_deadlocks} suspected deadlocks")
    print('=' * 60)


if __name__ == "__main__":
    main()
