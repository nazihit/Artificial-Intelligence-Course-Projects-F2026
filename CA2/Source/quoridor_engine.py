import random
from math import inf
from collections import deque
from contextlib import contextmanager

MAX, MIN = 1, -1
DIRS4 = [(-1, 0), (1, 0), (0, -1), (0, 1)]
WIN = 1000

BOARD_WALLS = {5: 4, 7: 7, 9: 10}
BOARD_MAX_PLIES = {5: 60, 7: 120, 9: 200}


class S:
    nodes = 0


class State:
    __slots__ = ("n", "pos", "walls", "edges", "left", "max_plies")

    def __init__(self, n, pos, walls, edges, left, max_plies):
        self.n, self.pos, self.walls, self.edges, self.left, self.max_plies = n, pos, walls, edges, left, max_plies

    def key(self):
        return (self.pos, self.walls, self.left)

    def __repr__(self):
        return f"State(n={self.n}, pos={self.pos}, walls={sorted(self.walls)}, left={self.left})"


def idx(player):
    return 0 if player == MAX else 1


def goal_row(n, player):
    return 0 if player == MAX else n - 1


def initial_state(n=5, walls=None, max_plies=None):
    walls = BOARD_WALLS.get(n, 4) if walls is None else walls
    max_plies = BOARD_MAX_PLIES.get(n, 100) if max_plies is None else max_plies
    return State(n, ((n - 1, n // 2), (0, n // 2)), frozenset(), frozenset(), (walls, walls), max_plies)


def wall_edges(w):
    o, r, c = w
    if o == "H":
        a = [((r, c), (r + 1, c)), ((r, c + 1), (r + 1, c + 1))]
    else:
        a = [((r, c), (r, c + 1)), ((r + 1, c), (r + 1, c + 1))]
    return a + [(y, x) for x, y in a]


def add_wall(s, w, player):
    left = list(s.left)
    left[idx(player)] -= 1
    return State(s.n, s.pos, s.walls | {w}, s.edges | frozenset(wall_edges(w)), tuple(left), s.max_plies)


def step_ok(s, r, c, nr, nc):
    return 0 <= nr < s.n and 0 <= nc < s.n and ((r, c), (nr, nc)) not in s.edges


def make_state(max_pos, min_pos, walls=(), left=None, n=5, max_plies=None):
    base = initial_state(n, max_plies=max_plies)
    left = base.left if left is None else left
    s = State(n, (max_pos, min_pos), frozenset(), frozenset(), left, base.max_plies)
    for w in walls:
        s = State(n, s.pos, s.walls | {w}, s.edges | frozenset(wall_edges(w)), left, s.max_plies)
    return s


def shortest_path_length(s, player):
    start, goal = s.pos[idx(player)], goal_row(s.n, player)
    if start[0] == goal:
        return 0
    seen, q = {start}, deque([(start, 0)])
    while q:
        (r, c), d = q.popleft()
        for dr, dc in DIRS4:
            nr, nc = r + dr, c + dc
            if (nr, nc) in seen or not step_ok(s, r, c, nr, nc):
                continue
            if nr == goal:
                return d + 1
            seen.add((nr, nc))
            q.append(((nr, nc), d + 1))
    return inf


def shortest_path(s, player):
    start, goal = s.pos[idx(player)], goal_row(s.n, player)
    if start[0] == goal:
        return [start]
    parent, q = {start: None}, deque([start])
    while q:
        cur = q.popleft()
        r, c = cur
        for dr, dc in DIRS4:
            nxt = (r + dr, c + dc)
            if nxt in parent or not step_ok(s, r, c, nxt[0], nxt[1]):
                continue
            parent[nxt] = cur
            if nxt[0] == goal:
                path = [nxt]
                while parent[path[-1]] is not None:
                    path.append(parent[path[-1]])
                return path[::-1]
            q.append(nxt)
    return None


def pawn_moves(s, player):
    r, c = s.pos[idx(player)]
    orr, oc = s.pos[1 - idx(player)]
    out = []
    for dr, dc in DIRS4:
        nr, nc = r + dr, c + dc
        if not step_ok(s, r, c, nr, nc):
            continue
        if (nr, nc) != (orr, oc):
            out.append(("move", nr, nc))
        elif step_ok(s, nr, nc, nr + dr, nc + dc):
            out.append(("move", nr + dr, nc + dc))
        else:
            for pr, pc in ((dc, dr), (-dc, -dr)):
                if step_ok(s, nr, nc, nr + pr, nc + pc):
                    out.append(("move", nr + pr, nc + pc))
    return out


def wall_reason(s, w, player):
    o, r, c = w
    if o not in ("H", "V") or not (0 <= r <= s.n - 2 and 0 <= c <= s.n - 2):
        return "outside the board"
    if s.left[idx(player)] <= 0:
        return "no walls left"
    if w in s.walls:
        return "there is already a wall here"
    if o == "H":
        if ("H", r, c - 1) in s.walls or ("H", r, c + 1) in s.walls:
            return "walls may not overlap"
        if ("V", r, c) in s.walls:
            return "walls may not cross"
    else:
        if ("V", r - 1, c) in s.walls or ("V", r + 1, c) in s.walls:
            return "walls may not overlap"
        if ("H", r, c) in s.walls:
            return "walls may not cross"
    t = add_wall(s, w, player)
    if shortest_path_length(t, MAX) == inf or shortest_path_length(t, MIN) == inf:
        return "a player would be blocked completely"
    return None


def wall_is_legal(s, w, player):
    return wall_reason(s, w, player) is None


def move_error(s, move, player):
    if move == ("pass",):
        if get_possible_moves(s, player, prune=False) == [("pass",)]:
            return None
        return "pass is only allowed when no other move exists"
    if not isinstance(move, (tuple, list)) or len(move) != 3:
        return f"{move!r} is not a move (expected ('move', r, c), ('H', r, c) or ('V', r, c))"
    move = tuple(move)
    if move[0] == "move":
        return None if move in pawn_moves(s, player) else "illegal pawn move"
    if move[0] in ("H", "V"):
        return wall_reason(s, move, player)
    return f"unknown move type {move[0]!r}"


def apply_move(s, m, player):
    if m[0] == "pass":
        return s
    if m[0] == "move":
        pos = list(s.pos)
        pos[idx(player)] = (m[1], m[2])
        return State(s.n, tuple(pos), s.walls, s.edges, s.left, s.max_plies)
    return add_wall(s, m, player)


_PRUNE = [False]


@contextmanager
def wall_pruning(on=True):
    old, _PRUNE[0] = _PRUNE[0], on
    try:
        yield
    finally:
        _PRUNE[0] = old


def candidate_walls(s, player):
    if s.left[idx(player)] <= 0:
        return []
    path = shortest_path(s, -player)
    cands = []
    for (r, c), (nr, nc) in zip(path, path[1:]):
        if nr != r:
            rr = min(r, nr)
            cands += [("H", rr, c), ("H", rr, c - 1)]
        else:
            cc = min(c, nc)
            cands += [("V", r, cc), ("V", r - 1, cc)]
    seen, out = set(), []
    for w in cands:
        if w not in seen:
            seen.add(w)
            if wall_is_legal(s, w, player):
                out.append(w)
    return out


def get_possible_moves(s, player, prune=None):
    prune = _PRUNE[0] if prune is None else prune
    moves = []
    if prune:
        moves += candidate_walls(s, player)
    elif s.left[idx(player)] > 0:
        for o in ("H", "V"):
            for r in range(s.n - 1):
                for c in range(s.n - 1):
                    if wall_is_legal(s, (o, r, c), player):
                        moves.append((o, r, c))
    moves += pawn_moves(s, player)
    return moves or [("pass",)]


def winner(s):
    if s.pos[0][0] == 0:
        return MAX
    if s.pos[1][0] == s.n - 1:
        return MIN
    return 0


def game_over(s, ply):
    return winner(s) != 0 or ply >= s.max_plies


def terminal_value(s, ply):
    return winner(s) * (WIN - ply)


def random_agent(s, ply, player):
    return random.choice(get_possible_moves(s, player, prune=False))


def greedy_agent(s, ply, player):
    moves = pawn_moves(s, player)
    random.shuffle(moves)
    best, best_len = None, inf
    for m in moves:
        d = shortest_path_length(apply_move(s, m, player), player)
        if best is None or d < best_len:
            best, best_len = m, d
    return best if best is not None else ("pass",)
