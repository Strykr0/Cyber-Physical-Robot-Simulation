"""
Robot control logic — 5-state distributed design.

States:
    Finder   : searching (lawnmower seeded by spawn), answers help_requests
               with 'available', joins pairs on 'confirm_pair'.
    S_help   : just found gold; broadcast 'help_request', resolve tug-of-war
               (multiple claimants of the same gold) by ID comparison.
    W_gold   : sole claimant; waits ON the gold, picks a helper from
               'available' replies, confirms it, waits for 'joining'.
    W_paired : waiter half of a pair; aligns and picks up on partner's
               'ready', then carries to deposit.
    H_paired : helper half; travels to the gold, aligns, sends 'ready',
               picks up in sync, then carries to deposit.

Every message is broadcast to the whole group; targeted messages carry a
'to' field and are ignored by everyone else. Every state except Finder
answers 'help_request' with 'busy'. All waiting states time out back to
Finder (with the gold put on a temporary ignore list) so no robot can be
stranded — this is what guarantees deadlock-freedom.

Carrying pairs never desync because both halves run the same deterministic
movement function (prefer turn-left > forward > turn-right) from an
identical (position, orientation) state.
"""

import random


class Robot:
    # --- Directions ---
    NORTH = (0, 1)
    SOUTH = (0, -1)
    EAST = (1, 0)
    WEST = (-1, 0)

    # --- Actions ---
    ACTION_MOVE_FORWARD = "move_forward"
    ACTION_TURN_NORTH = "turn_north"
    ACTION_TURN_SOUTH = "turn_south"
    ACTION_TURN_EAST = "turn_east"
    ACTION_TURN_WEST = "turn_west"
    ACTION_PICKUP = "pickup"
    ACTION_DROP = "drop"
    ACTION_WAIT = "wait"

    # --- States ---
    STATE_FINDER = "finder"
    STATE_S_HELP = "s_help"
    STATE_W_GOLD = "w_gold"
    STATE_W_PAIRED = "w_paired"
    STATE_H_PAIRED = "h_paired"

    # --- Message types ---
    MSG_LIST_GOLD = "List_Gold"
    MSG_HELP = "help_request"
    MSG_AVAILABLE = "available"
    MSG_CONFIRM = "confirm_pair"
    MSG_JOINING = "joining"
    MSG_BUSY = "busy"
    MSG_READY = "ready"

    # --- Tuning (all in epochs) ---
    TUG_WINDOW = 4          # how long S_help collects rival help_requests
    HELP_MEMORY = 10        # how long a remembered help_request counts as a claim
    CONFIRM_PATIENCE = 6    # how long W_gold waits for 'joining' after confirming
    REBROADCAST_EVERY = 8   # W_gold re-broadcasts help_request while unpaired
    MAX_REJECTIONS = 3      # busy/failed candidates before W_gold gives up
    S_HELP_TIMEOUT = 40
    W_GOLD_TIMEOUT = 60
    PAIR_TIMEOUT = 80       # W_paired / H_paired safety net
    IGNORE_TTL = 50         # how long an abandoned gold stays on the ignore list

    def __init__(self, robot_id, group, x, y, direction, group_size=10):
        self.id = robot_id
        self.group = group
        self.group_size = group_size
        self.x = x
        self.y = y
        self.direction = direction

        self.state = self.STATE_FINDER
        self.carrying_gold = False
        self.target_gold = None
        self.partner_id = None

        # Clocks / timers
        self.epoch = 0
        self.timer = 0

        # Knowledge
        self.known_gold = set()     # from List_Gold broadcasts
        self.ignored = {}           # loc -> epoch at which the ban expires
        self.help_seen = {}         # loc -> {sender_id: epoch} (claim memory)

        # Negotiation (S_help / W_gold)
        self.reserves = []          # robots that answered 'available'
        self.busy_senders = set()
        self.candidate_id = None
        self.candidate_epoch = None
        self.rejections = 0
        self.last_request_epoch = None

        # Pickup sync (H_paired)
        self.ready_sent = None

        # Lawnmower search, seeded by spawn location
        self.lawnmower_state = "sweep"
        self.sweep_dir = self.EAST if x < 10 else self.WEST
        self.hop_dir = self.NORTH if group == 0 else self.SOUTH
        self.vertical_steps = 0

        self.inbox = []
        self.outbox = []

        # Per-epoch flags (filled by _process_inbox_common)
        self._joining_sender = None
        self._flag_claimed_busy = False
        self._ready_msgs = []
        self._confirm_msgs = []

    # ------------------------------------------------------------------
    # API used by main.py
    # ------------------------------------------------------------------
    def get_position(self):
        return (self.x, self.y)

    def get_direction_name(self):
        return {self.NORTH: "NORTH", self.SOUTH: "SOUTH",
                self.EAST: "EAST", self.WEST: "WEST"}.get(self.direction, "?")

    def receive_messages(self, messages):
        self.inbox.extend(messages)

    def sense_environment(self, env):
        """PDF-correct vision: 3 cells one step ahead, 5 cells two steps
        ahead (perpendicular spread), plus the robot's own cell."""
        vision = {}
        dx, dy = self.direction
        px, py = -dy, dx  # perpendicular
        cells = [(self.x, self.y)]
        for k in (-1, 0, 1):
            cells.append((self.x + dx + k * px, self.y + dy + k * py))
        for k in (-2, -1, 0, 1, 2):
            cells.append((self.x + 2 * dx + k * px, self.y + 2 * dy + k * py))
        for (vx, vy) in cells:
            if 0 <= vx < env.grid_size and 0 <= vy < env.grid_size:
                vision[(vx, vy)] = env.get_gold_at(vx, vy)
        return vision

    def apply_action(self, action, grid_size):
        if action == self.ACTION_MOVE_FORWARD:
            nx, ny = self.x + self.direction[0], self.y + self.direction[1]
            if 0 <= nx < grid_size and 0 <= ny < grid_size:
                self.x, self.y = nx, ny
                return True
            return False
        elif action == self.ACTION_TURN_NORTH:
            self.direction = self.NORTH
        elif action == self.ACTION_TURN_SOUTH:
            self.direction = self.SOUTH
        elif action == self.ACTION_TURN_EAST:
            self.direction = self.EAST
        elif action == self.ACTION_TURN_WEST:
            self.direction = self.WEST
        return True

    # Arbitration callbacks (simulation resolves pickups/deposits globally)
    def on_pickup_success(self, partner_id):
        self.carrying_gold = True
        self.partner_id = partner_id

    def on_deposit(self):
        self._reset_to_finder()

    def on_forced_drop(self):
        self._reset_to_finder()

    # ------------------------------------------------------------------
    # Main decision entry point
    # ------------------------------------------------------------------
    def decide_action(self, vision, env):
        self.outbox = []
        self.epoch += 1
        self._prune_memory()
        self._process_inbox_common()

        handler = {
            self.STATE_FINDER: self._logic_finder,
            self.STATE_S_HELP: self._logic_s_help,
            self.STATE_W_GOLD: self._logic_w_gold,
            self.STATE_W_PAIRED: self._logic_w_paired,
            self.STATE_H_PAIRED: self._logic_h_paired,
        }[self.state]
        action = handler(vision, env)

        self.inbox = []
        return action, self.outbox

    # ------------------------------------------------------------------
    # Common inbox processing (runs every epoch, before state logic)
    # ------------------------------------------------------------------
    def _process_inbox_common(self):
        self._joining_sender = None
        self._flag_claimed_busy = False
        self._ready_msgs = []
        self._confirm_msgs = []
        incoming_help = []

        for msg in self.inbox:
            c = msg.content
            if not isinstance(c, dict):
                continue
            mtype = c.get('type')
            sender = msg.sender_id
            to = c.get('to')

            if mtype == self.MSG_HELP:
                loc = tuple(c['loc'])
                if to is None:
                    # Broadcast help = a claim on that gold. Remember it.
                    self.help_seen.setdefault(loc, {})[sender] = self.epoch
                if to is None or to == self.id:
                    incoming_help.append((sender, loc))

            elif mtype == self.MSG_LIST_GOLD:
                for loc in c.get('locs', []):
                    loc = tuple(loc)
                    if not self._is_ignored(loc):
                        self.known_gold.add(loc)

            elif mtype == self.MSG_AVAILABLE and to == self.id:
                if sender not in self.reserves:
                    self.reserves.append(sender)

            elif mtype == self.MSG_BUSY and to == self.id:
                self.busy_senders.add(sender)
                if (c.get('claimed') and self.target_gold is not None
                        and tuple(c.get('req_loc', ())) == self.target_gold):
                    # Someone already owns the gold I'm claiming.
                    self._flag_claimed_busy = True

            elif mtype == self.MSG_JOINING and to == self.id:
                self._joining_sender = sender

            elif mtype == self.MSG_READY and to == self.id:
                self._ready_msgs.append((sender, c))

            elif mtype == self.MSG_CONFIRM and to == self.id:
                self._confirm_msgs.append((sender, c))

        # Mandatory replies to help_requests
        for sender, loc in incoming_help:
            if self.state == self.STATE_FINDER:
                self._broadcast(self.MSG_AVAILABLE, to=sender)
            elif self.state == self.STATE_S_HELP and loc == self.target_gold:
                pass  # rival claimant, not a request to answer — tug-of-war input
            else:
                claimed = (self.target_gold is not None and loc == self.target_gold)
                self._broadcast(self.MSG_BUSY, to=sender, req_loc=loc, claimed=claimed)

    # ------------------------------------------------------------------
    # State: FINDER
    # ------------------------------------------------------------------
    def _logic_finder(self, vision, env):
        # 1. A waiter confirmed me as its helper -> join it.
        if self._confirm_msgs:
            sender, c = self._confirm_msgs[0]
            self.partner_id = sender
            self.target_gold = tuple(c['loc'])
            self.ready_sent = None
            self._broadcast(self.MSG_JOINING, to=sender, loc=self.target_gold)
            self._enter_state(self.STATE_H_PAIRED)
            return self.ACTION_WAIT

        # 2. Gold in vision -> claim the closest, share the rest, go S_help.
        golds = [p for p, n in vision.items() if n > 0 and not self._is_ignored(p)]
        if golds:
            golds.sort(key=lambda p: (self._dist(p), p))
            closest, extra = golds[0], golds[1:]
            if extra:
                self._broadcast(self.MSG_LIST_GOLD, locs=extra)
            self.target_gold = closest
            self.known_gold.discard(closest)
            self._enter_state(self.STATE_S_HELP)
            self._clear_negotiation()
            self._broadcast(self.MSG_HELP, loc=closest)
            self.help_seen.setdefault(closest, {})[self.id] = self.epoch
            self.last_request_epoch = self.epoch
            return self._move_towards(closest)

        # 3. Head for gold known from the communication log.
        self.known_gold = {p for p in self.known_gold if not self._is_ignored(p)}
        if self.known_gold:
            tgt = min(self.known_gold, key=lambda p: (self._dist(p), p))
            if (self.x, self.y) == tgt and vision.get(tgt, 0) == 0:
                self.known_gold.discard(tgt)  # stale entry, gold is gone
            else:
                return self._move_towards(tgt)

        # 4. Systematic sweep.
        return self._lawnmower_step(env.grid_size)

    # ------------------------------------------------------------------
    # State: S_HELP  (claim sent, resolving ownership)
    # ------------------------------------------------------------------
    def _logic_s_help(self, vision, env):
        self.timer += 1

        # Someone already owns this gold (W_gold/W_paired answered 'busy'
        # with a claimed flag) -> back off.
        if self._flag_claimed_busy:
            return self._abandon_target()

        if self.timer >= self.TUG_WINDOW:
            claims = self.help_seen.get(self.target_gold, {})
            claimants = sorted({self.id} | {
                s for s, e in claims.items()
                if self.epoch - e <= self.HELP_MEMORY and s != self.id
            })
            if len(claimants) == 1:
                # Sole claimant -> wait on the gold for helpers.
                self._enter_state(self.STATE_W_GOLD)
                return self._goto_or_wait(self.target_gold)

            lo, hi = claimants[0], claimants[-1]
            if self.id == lo:
                # Lowest ID waits, paired with the highest ID.
                self.partner_id = hi
                self._enter_state(self.STATE_W_PAIRED)
                return self._goto_or_wait(self.target_gold)
            elif self.id == hi:
                # Highest ID becomes the helper of the lowest ID.
                self.partner_id = lo
                self.ready_sent = None
                self._enter_state(self.STATE_H_PAIRED)
                return self._goto_or_wait(self.target_gold)
            else:
                # Somewhere in between -> back to Finder.
                return self._abandon_target()

        if self.timer > self.S_HELP_TIMEOUT:
            return self._abandon_target()
        return self._goto_or_wait(self.target_gold)

    # ------------------------------------------------------------------
    # State: W_GOLD  (sole claimant, recruiting a helper)
    # ------------------------------------------------------------------
    def _logic_w_gold(self, vision, env):
        self.timer += 1

        if self._flag_claimed_busy or self._target_gone(vision):
            return self._abandon_target()

        # Helper committed -> paired.
        if self._joining_sender is not None:
            self.partner_id = self._joining_sender
            self._enter_state(self.STATE_W_PAIRED)
            return self._goto_or_wait(self.target_gold)

        # Candidate went busy or never answered 'joining' -> rejection.
        if self.candidate_id is not None:
            if (self.candidate_id in self.busy_senders
                    or self.epoch - self.candidate_epoch > self.CONFIRM_PATIENCE):
                self.rejections += 1
                self.candidate_id = None

        # Pick the next robot in reserve and confirm it.
        while self.candidate_id is None and self.reserves:
            cand = self.reserves.pop(0)
            if cand in self.busy_senders:
                continue
            self.candidate_id = cand
            self.candidate_epoch = self.epoch
            self._broadcast(self.MSG_CONFIRM, to=cand, loc=self.target_gold)

        # Nobody in reserve -> periodically re-broadcast the help request
        # (catches teammates that returned to Finder since the last round).
        if (self.candidate_id is None
                and self.epoch - self.last_request_epoch >= self.REBROADCAST_EVERY):
            self._broadcast(self.MSG_HELP, loc=self.target_gold)
            self.last_request_epoch = self.epoch
            self.busy_senders = set()  # fresh round

        # Give up: too many rejections, or the whole team said busy, or timeout.
        if (self.rejections >= self.MAX_REJECTIONS
                or len(self.busy_senders) >= self.group_size - 1
                or self.timer > self.W_GOLD_TIMEOUT):
            return self._abandon_target()

        return self._goto_or_wait(self.target_gold)

    # ------------------------------------------------------------------
    # State: W_PAIRED  (waiter half of a pair)
    # ------------------------------------------------------------------
    def _logic_w_paired(self, vision, env):
        self.timer += 1

        if self.carrying_gold:
            return self._carry_step(env)

        if self._target_gone(vision):
            return self._abandon_target()

        if (self.x, self.y) != self.target_gold:
            return self._move_towards(self.target_gold)

        # Pre-align to the agreed carry direction while waiting.
        adir = self._align_direction(env)
        if self.direction != adir:
            return self._turn_to(adir)

        # Two-way ready handshake: partner tagged ready (same position,
        # same orientation) -> ack with our own 'ready', then lift exactly
        # message_delay epochs later (when the partner reads the ack).
        d = max(1, env.message_delay)
        if self.ready_sent is not None and self.epoch == self.ready_sent + d:
            return self.ACTION_PICKUP
        for sender, c in self._ready_msgs:
            if (sender == self.partner_id
                    and tuple(c.get('pos', ())) == (self.x, self.y)
                    and tuple(c.get('dir', ())) == self.direction):
                self._broadcast(self.MSG_READY, to=self.partner_id,
                                pos=(self.x, self.y), dir=self.direction)
                self.ready_sent = self.epoch
                break

        if self.timer > self.PAIR_TIMEOUT:
            return self._abandon_target()
        return self.ACTION_WAIT

    # ------------------------------------------------------------------
    # State: H_PAIRED  (helper half of a pair)
    # ------------------------------------------------------------------
    def _logic_h_paired(self, vision, env):
        self.timer += 1

        if self.carrying_gold:
            return self._carry_step(env)

        if self.timer > self.PAIR_TIMEOUT or self._target_gone(vision):
            return self._abandon_target()

        if (self.x, self.y) != self.target_gold:
            return self._move_towards(self.target_gold)

        # Align to the same carry direction as the waiter.
        adir = self._align_direction(env)
        if self.direction != adir:
            return self._turn_to(adir)

        # Ready/pickup synchronization (two-way):
        #   epoch E      : H sends 'ready'          (arrives at W at E+d)
        #   epoch E+d    : W acks with its 'ready'  (arrives at H at E+2d)
        #   epoch E+2d   : H reads the ack and lifts; W lifts d epochs
        #                  after acking -> both lift on the same epoch.
        d = max(1, env.message_delay)
        for sender, c in self._ready_msgs:
            if (sender == self.partner_id
                    and tuple(c.get('pos', ())) == (self.x, self.y)
                    and tuple(c.get('dir', ())) == self.direction):
                return self.ACTION_PICKUP
        if self.ready_sent is None or self.epoch > self.ready_sent + 2 * d + 2:
            # (Re-)send ready — covers a lost/unsynchronized round.
            self._broadcast(self.MSG_READY, to=self.partner_id,
                            pos=(self.x, self.y), dir=self.direction)
            self.ready_sent = self.epoch
        return self.ACTION_WAIT

    # ------------------------------------------------------------------
    # Carrying: identical deterministic movement for both halves.
    # Preference: turn LEFT > go FORWARD > turn RIGHT (> turn back).
    # ------------------------------------------------------------------
    def _carry_step(self, env):
        dep = env.get_deposit_point(self.group)
        if (self.x, self.y) == dep:
            return self.ACTION_DROP

        cur = self.direction
        options = [self._left(cur), cur, self._right(cur), self._back(cur)]
        here = abs(dep[0] - self.x) + abs(dep[1] - self.y)
        for d in options:
            nx, ny = self.x + d[0], self.y + d[1]
            if not (0 <= nx < env.grid_size and 0 <= ny < env.grid_size):
                continue
            if abs(dep[0] - nx) + abs(dep[1] - ny) < here:
                if d == cur:
                    return self.ACTION_MOVE_FORWARD
                return self._turn_to(d)
        return self._turn_to(options[0])  # unreachable on an open grid

    def _align_direction(self, env):
        """Carry direction both halves agree on (x-axis first, then y)."""
        dep = env.get_deposit_point(self.group)
        dx, dy = dep[0] - self.x, dep[1] - self.y
        if dx > 0:
            return self.EAST
        if dx < 0:
            return self.WEST
        if dy > 0:
            return self.NORTH
        if dy < 0:
            return self.SOUTH
        return self.NORTH

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _enter_state(self, state):
        self.state = state
        self.timer = 0
        self.ready_sent = None

    def _clear_negotiation(self):
        self.reserves = []
        self.busy_senders = set()
        self.candidate_id = None
        self.candidate_epoch = None
        self.rejections = 0

    def _reset_to_finder(self):
        self.state = self.STATE_FINDER
        self.carrying_gold = False
        self.target_gold = None
        self.partner_id = None
        self.timer = 0
        self.ready_sent = None
        self._clear_negotiation()

    def _abandon_target(self):
        """Give up on the current gold: ban it briefly, return to Finder,
        and step away so we don't instantly re-claim it."""
        if self.target_gold is not None:
            self.ignored[self.target_gold] = self.epoch + self.IGNORE_TTL
            self.known_gold.discard(self.target_gold)
        self._reset_to_finder()
        return self._wander()

    def _is_ignored(self, loc):
        return self.ignored.get(loc, 0) > self.epoch

    def _target_gone(self, vision):
        """Standing on the target cell and sensing no gold there — the bar
        was taken by someone else. (Only valid when not yet carrying.)"""
        return (not self.carrying_gold
                and self.target_gold is not None
                and (self.x, self.y) == self.target_gold
                and vision.get(self.target_gold, 1) == 0)

    def _prune_memory(self):
        self.ignored = {p: e for p, e in self.ignored.items() if e > self.epoch}
        for loc in list(self.help_seen):
            self.help_seen[loc] = {
                s: e for s, e in self.help_seen[loc].items()
                if self.epoch - e <= self.HELP_MEMORY
            }
            if not self.help_seen[loc]:
                del self.help_seen[loc]

    def _dist(self, p):
        return abs(p[0] - self.x) + abs(p[1] - self.y)

    @staticmethod
    def _left(d):
        return (-d[1], d[0])

    @staticmethod
    def _right(d):
        return (d[1], -d[0])

    @staticmethod
    def _back(d):
        return (-d[0], -d[1])

    def _turn_to(self, d):
        return {self.NORTH: self.ACTION_TURN_NORTH,
                self.SOUTH: self.ACTION_TURN_SOUTH,
                self.EAST: self.ACTION_TURN_EAST,
                self.WEST: self.ACTION_TURN_WEST}[d]

    # --- Messaging (everything is a broadcast to the whole group) ---
    def _broadcast(self, msg_type, **fields):
        content = {'type': msg_type}
        content.update(fields)
        content.setdefault('to', None)
        base = self.group * self.group_size
        for tid in range(base, base + self.group_size):
            if tid != self.id:
                self.outbox.append({'receiver_id': tid, 'content': dict(content)})

    # --- Movement ---
    def _move_towards(self, target):
        if target is None or (self.x, self.y) == target:
            return self.ACTION_WAIT
        dx, dy = target[0] - self.x, target[1] - self.y
        if abs(dx) >= abs(dy) and dx != 0:
            wanted = self.EAST if dx > 0 else self.WEST
        else:
            wanted = self.NORTH if dy > 0 else self.SOUTH
        if self.direction != wanted:
            return self._turn_to(wanted)
        return self.ACTION_MOVE_FORWARD

    def _goto_or_wait(self, target):
        if target is not None and (self.x, self.y) != target:
            return self._move_towards(target)
        return self.ACTION_WAIT

    def _wander(self):
        return random.choice([self.ACTION_TURN_NORTH, self.ACTION_TURN_SOUTH,
                              self.ACTION_TURN_EAST, self.ACTION_TURN_WEST])

    # --- Search pattern: horizontal sweep with 4-row hops. Vision spans
    #     5 cells perpendicular two steps ahead, so a 4-row hop gives
    #     near-full coverage. Group 0 works upward, group 1 downward. ---
    def _lawnmower_step(self, grid_size):
        if self.lawnmower_state == "sweep":
            if self.direction not in (self.EAST, self.WEST):
                return self._turn_to(self.sweep_dir)
            nx = self.x + self.direction[0]
            if 0 <= nx < grid_size:
                return self.ACTION_MOVE_FORWARD
            # Hit a wall: reverse sweep and hop vertically.
            self.sweep_dir = self.WEST if self.direction == self.EAST else self.EAST
            self.lawnmower_state = "hop"
            self.vertical_steps = 4
            return self._turn_to(self.hop_dir)

        # hop
        if self.direction != self.hop_dir:
            return self._turn_to(self.hop_dir)
        if self.vertical_steps > 0:
            ny = self.y + self.direction[1]
            if 0 <= ny < grid_size:
                self.vertical_steps -= 1
                return self.ACTION_MOVE_FORWARD
            # Reached top/bottom: ping-pong.
            self.hop_dir = self.SOUTH if self.hop_dir == self.NORTH else self.NORTH
            self.vertical_steps = 0
        self.lawnmower_state = "sweep"
        return self._turn_to(self.sweep_dir)
