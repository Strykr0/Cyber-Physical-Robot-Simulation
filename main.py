from environment import Environment
from robot import Robot
import random


class Simulation:
    def __init__(self, message_delay=1, use_viz=True, num_gold=30,
                 num_robots_per_group=10, seed=None, enable_logging=True):
        """
        Args:
            message_delay: epochs a message spends in transit
            use_viz: attach the pygame visualization (False = headless)
            seed: optional RNG seed for reproducible runs
        """
        if seed is not None:
            random.seed(seed)

        self.environment = Environment(
            grid_size=20,
            num_gold=num_gold,
            num_robots_per_group=num_robots_per_group,
            message_delay=message_delay,
            enable_logging=enable_logging
        )

        self.robots = []
        self._initialize_robots()

        self.visualization = None
        if use_viz:
            from visualization import Visualization  # lazy: needs pygame
            self.visualization = Visualization(self.environment, self.robots)

        self.step_count = 0
        self.running = True
        self.game_over = False
        self.winner = None  # 0, 1, or 'draw'

    def _initialize_robots(self):
        n = self.environment.num_robots_per_group

        # Group 0 (deposit 2,2) spawns in the bottom band
        for i in range(n):
            x = random.randint(0, 19)
            y = random.randint(0, 4)
            direction = random.choice([Robot.NORTH, Robot.EAST, Robot.SOUTH, Robot.WEST])
            robot = Robot(robot_id=i, group=0, x=x, y=y, direction=direction, group_size=n)
            self.robots.append(robot)
            self.environment.register_robot(robot.id)

        # Group 1 (deposit 17,17) spawns in the top band
        for i in range(n):
            x = random.randint(0, 19)
            y = random.randint(15, 19)
            direction = random.choice([Robot.NORTH, Robot.EAST, Robot.SOUTH, Robot.WEST])
            robot = Robot(robot_id=i + n, group=1, x=x, y=y, direction=direction, group_size=n)
            self.robots.append(robot)
            self.environment.register_robot(robot.id)

    # ------------------------------------------------------------------
    # One epoch of the formal distributed model
    # ------------------------------------------------------------------
    def step(self):
        """
        1. Deliver all messages scheduled for this epoch
        2. Each robot senses its local surroundings
        3. Each robot decides on an action (independently)
        4. Apply all actions simultaneously (with global arbitration)
        5. Proceed to next epoch
        """
        env = self.environment

        # ===== 1. Deliver messages =====
        env.deliver_messages()
        for robot in self.robots:
            robot.receive_messages(env.get_inbox(robot.id))

        # ===== 2. Sense =====
        sensed = {r.id: r.sense_environment(env) for r in self.robots}

        # ===== 3. Decide =====
        planned = {}
        for robot in self.robots:
            action, outbox = robot.decide_action(sensed[robot.id], env)
            planned[robot.id] = action
            for m in outbox:
                env.send_message(robot.id, m['receiver_id'], m['content'])
        for robot in self.robots:
            env.clear_inbox(robot.id)

        # ===== 4. Apply simultaneously =====
        self._process_pickups(planned)
        self._process_drops(planned)
        self._process_movement(planned)

        # Log epoch state
        robot_states = {
            r.id: {'position': list(r.get_position()),
                   'direction': r.get_direction_name(),
                   'state': r.state,
                   'carrying': r.carrying_gold}
            for r in self.robots
        }
        env.log_epoch(robot_states, planned)

        # ===== 5. Next epoch =====
        env.increment_epoch()
        self.step_count += 1
        self._check_endgame()
        if self.visualization:
            self.visualization.update(self.step_count)

    def _check_endgame(self):
        """All gold off the grid and nobody carrying -> announce the winner."""
        env = self.environment
        if (self.game_over
                or env.gold_grid.sum() > 0
                or any(r.carrying_gold for r in self.robots)):
            return
        self.game_over = True
        s0, s1 = env.get_score(0), env.get_score(1)
        if s0 > s1:
            self.winner = 0
            verdict = f"GROUP 0 (RED) WINS  {s0} : {s1}"
        elif s1 > s0:
            self.winner = 1
            verdict = f"GROUP 1 (BLUE) WINS  {s1} : {s0}"
        else:
            self.winner = 'draw'
            verdict = f"DRAW  {s0} : {s1}"
        banner = f"🏁 ALL GOLD DEPOSITED after {self.step_count} epochs — {verdict}"
        print(f"\n{'='*60}\n{banner}\n{'='*60}\n")
        if self.visualization:
            self.visualization.set_game_over(self.winner, s0, s1)

    # ------------------------------------------------------------------
    def _process_pickups(self, planned):
        """PDF rules: exactly 2 robots of the same group on the cell must
        perform pick up. If both groups have an exact pair on the same
        cell, each pair gets a bar only if there are >= 2 bars there."""
        env = self.environment
        attempts = {}  # pos -> [robots]
        for r in self.robots:
            if planned[r.id] == Robot.ACTION_PICKUP:
                attempts.setdefault(r.get_position(), []).append(r)

        for pos, rs in attempts.items():
            by_group = {}
            for r in rs:
                by_group.setdefault(r.group, []).append(r)

            eligible = [g for g, lst in by_group.items()
                        if len(lst) == 2 and not any(x.carrying_gold for x in lst)]
            for g, lst in by_group.items():
                if g not in eligible:
                    print(f"[Epoch {env.current_epoch}] ❌ Pickup failed at {pos}: "
                          f"group {g} had {len(lst)} robot(s) (need exactly 2)")

            gold_here = env.get_gold_at(*pos)
            if len(eligible) == 2 and gold_here < 2:
                # 4 robots, 1 bar: both groups fail.
                print(f"[Epoch {env.current_epoch}] ❌ Pickup failed at {pos}: "
                      f"two pairs, only {gold_here} bar(s)")
                continue

            for g in eligible:
                if env.get_gold_at(*pos) < 1:
                    print(f"[Epoch {env.current_epoch}] ❌ Pickup failed at {pos}: no gold")
                    continue
                env.remove_gold(*pos, 1)
                a, b = by_group[g]
                a.on_pickup_success(b.id)
                b.on_pickup_success(a.id)
                print(f"[Epoch {env.current_epoch}] ✅ Robots {a.id} & {b.id} "
                      f"(group {g}) picked up gold at {pos}")

    def _process_drops(self, planned):
        """A carrying pair performing 'drop' together: at their deposit it
        scores; anywhere else the bar falls back onto the grid."""
        env = self.environment
        for r in self.robots:
            if planned[r.id] != Robot.ACTION_DROP or not r.carrying_gold:
                continue
            partner = self._get_robot_by_id(r.partner_id)
            if partner is None or r.id > partner.id:
                continue  # process each pair once
            if planned.get(partner.id) != Robot.ACTION_DROP:
                continue  # not synchronized this epoch; keep holding
            if (env.is_deposit_point(r.x, r.y, r.group)
                    and partner.get_position() == r.get_position()):
                env.deposit_gold(r.group)
                print(f"[Epoch {env.current_epoch}] 🎉 Group {r.group} scored! "
                      f"Robots {r.id} & {partner.id} deposited gold. "
                      f"Score: {env.get_score(r.group)}")
                r.on_deposit()
                partner.on_deposit()
            else:
                env.add_gold(r.x, r.y, 1)
                print(f"[Epoch {env.current_epoch}] ⚠️ Robots {r.id} & {partner.id} "
                      f"dropped gold at {r.get_position()}")
                r.on_forced_drop()
                partner.on_forced_drop()

    def _process_movement(self, planned):
        """Apply turns/moves; a carrying pair that ends up on different
        cells has desynchronized -> the bar is dropped (PDF rule)."""
        env = self.environment
        old_pos = {r.id: r.get_position() for r in self.robots}

        move_actions = (Robot.ACTION_MOVE_FORWARD, Robot.ACTION_TURN_NORTH,
                        Robot.ACTION_TURN_SOUTH, Robot.ACTION_TURN_EAST,
                        Robot.ACTION_TURN_WEST)
        for r in self.robots:
            if planned[r.id] in move_actions:
                r.apply_action(planned[r.id], env.grid_size)

        handled = set()
        for r in self.robots:
            if not r.carrying_gold or r.id in handled:
                continue
            partner = self._get_robot_by_id(r.partner_id)
            if partner is None:
                continue
            handled.add(partner.id)
            if r.get_position() != partner.get_position():
                env.add_gold(*old_pos[r.id], 1)
                print(f"[Epoch {env.current_epoch}] ⚠️ Pair {r.id}/{partner.id} "
                      f"desynchronized — gold dropped at {old_pos[r.id]}")
                r.on_forced_drop()
                partner.on_forced_drop()

    # ------------------------------------------------------------------
    def _get_robot_by_id(self, robot_id):
        for robot in self.robots:
            if robot.id == robot_id:
                return robot
        return None

    def reset(self):
        self.environment.reset()
        self.robots.clear()
        self._initialize_robots()
        self.step_count = 0
        self.game_over = False
        self.winner = None
        if self.visualization:
            self.visualization.set_game_over(None)
            self.visualization.robots = self.robots
            self.visualization.update(self.step_count)

    def run(self):
        self.visualization.draw()
        print(f"\n{'='*60}")
        print(f"Session ID: {self.environment.session_id}")
        print(f"Message Delay: {self.environment.message_delay} epoch(s)")
        print(f"{'='*60}\n")

        while self.running:
            event_result = self.visualization.handle_events()
            if event_result is False:
                self.running = False
            elif event_result == "step":
                self.step()
            elif event_result == "reset":
                self.reset()
            elif not self.visualization.is_paused() and not self.game_over:
                self.step()
            self.visualization.tick(10)

        self.environment.cleanup_api_files()
        self.visualization.quit()


def main():
    print("=" * 60)
    print("  CYBER PHYSICAL ROBOTS SIMULATION")
    print("  5-state design: Finder / S_help / W_gold / W_paired / H_paired")
    print("=" * 60)
    print("\nControls:")
    print("  SPACE       - Pause/Resume simulation")
    print("  RIGHT ARROW - Step forward (when paused)")
    print("  R           - Reset simulation")
    print("\nStarting simulation...\n")

    simulation = Simulation(message_delay=1)
    simulation.run()

    print("\nSimulation ended.")


if __name__ == "__main__":
    main()
