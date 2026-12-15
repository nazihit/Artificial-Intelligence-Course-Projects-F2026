import time
import random

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle

from quoridor_engine import (MAX, MIN, S, idx, goal_row, initial_state, apply_move, game_over, winner,
                             get_possible_moves, move_error)

SILVER, GOLD, WALLCOL = "#7f8fa9", "#e0a100", "#8d4b2b"


class IllegalMoveError(Exception):
    pass


def draw_state(s, ax=None, title=None, hilite=None):
    n = s.n
    if ax is None:
        _, ax = plt.subplots(figsize=(4, 4))
    ax.set_xlim(-0.6, n - 0.4); ax.set_ylim(n - 0.4, -0.6)
    ax.set_aspect("equal"); ax.set_xticks([]); ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(False)
    for r in range(n):
        for c in range(n):
            col = "#e6ecf5" if r == goal_row(n, MAX) else "#fbf0cf" if r == goal_row(n, MIN) else "#f4efe6"
            ax.add_patch(Rectangle((c - 0.44, r - 0.44), 0.88, 0.88, facecolor=col, edgecolor="#d8cfc0", lw=0.8))
    for o, r, c in s.walls:
        if o == "H":
            ax.add_patch(Rectangle((c - 0.47, r + 0.5 - 0.06), 1.94, 0.12, color=WALLCOL, zorder=3))
        else:
            ax.add_patch(Rectangle((c + 0.5 - 0.06, r - 0.47), 0.12, 1.94, color=WALLCOL, zorder=3))
    for who, col in ((MAX, SILVER), (MIN, GOLD)):
        r, c = s.pos[idx(who)]
        ax.add_patch(Circle((c, r), 0.27, color=col, zorder=4))
        if who == MAX:
            ax.add_patch(Circle((c, r), 0.10, color="white", zorder=5))
    if hilite is not None:
        ax.add_patch(Rectangle((hilite[1] - 0.44, hilite[0] - 0.44), 0.88, 0.88, fill=False, edgecolor="#e53935", lw=2, zorder=6))
    ax.set_title((title or "") + f"\nwalls left: silver {s.left[0]} | gold {s.left[1]}", fontsize=8)
    return ax


def _split(out):
    if isinstance(out, tuple) and len(out) == 2 and isinstance(out[1], dict):
        return out
    return out, {}


def play_game(agent_max, agent_min, first=MAX, record=False, n=5, walls=None, max_plies=None):
    s, player = initial_state(n, walls, max_plies), first
    t, nodes, cnt, history = [0.0, 0.0], [0, 0], [0, 0], [(None, None, s)]
    ply = 0
    while not game_over(s, ply):
        agent, i = (agent_max, 0) if player == MAX else (agent_min, 1)
        S.nodes = 0
        t0 = time.time()
        move, _ = _split(agent(s, ply, player))
        t[i] += time.time() - t0; nodes[i] += S.nodes; cnt[i] += 1
        err = move_error(s, move, player)
        if err:
            name = getattr(agent, "__name__", "agent")
            raise IllegalMoveError(f"{name} ({'silver' if player == MAX else 'gold'}) played {move!r} at ply {ply}: {err}")
        s = apply_move(s, tuple(move), player)
        ply += 1
        if record:
            history.append((player, tuple(move), s))
        player = -player
    return dict(winner=winner(s), time=t, nodes=nodes, moves=cnt, plies=ply, history=history, final=s)


def tournament(agent_a, agent_b, n_games, label="", **game_cfg):
    w = ties = l = 0
    T = ND = C = P = 0
    for g in range(n_games):
        res = play_game(agent_a, agent_b, first=MAX if g % 2 == 0 else MIN, **game_cfg)
        w += res["winner"] == MAX; ties += res["winner"] == 0; l += res["winner"] == MIN
        T += res["time"][0]; ND += res["nodes"][0]; C += res["moves"][0]; P += res["plies"]
    out = dict(wins=int(w), ties=int(ties), losses=int(l), time=T / max(C, 1), nodes=ND / max(C, 1), plies=P / max(n_games, 1))
    print(f"{label:<36}{w:>3}W {ties:>3}T {l:>3}L | {out['time']*1000:7.1f} ms/move | {out['nodes']:8.0f} nodes/move | game length {out['plies']:5.1f} plies")
    return out


def draw_game(res, n_panels=10):
    h = res["history"]
    if len(h) < 2:
        raise ValueError("nothing to draw: play the game with play_game(..., record=True)")
    pick = sorted(set(np.linspace(1, len(h) - 1, min(n_panels, len(h) - 1)).astype(int)))
    cols = 5; rows = int(np.ceil(len(pick) / cols))
    fig, axs = plt.subplots(rows, cols, figsize=(2.9 * cols, 3.3 * rows))
    for ax, k in zip(np.atleast_1d(axs).ravel(), pick):
        who, move, st = h[k]
        name = "silver" if who == MAX else "gold"
        if move[0] == "move":
            txt = f"({move[1]},{move[2]})"
        elif move[0] == "pass":
            txt = "pass"
        else:
            txt = f"wall {move[0]}({move[1]},{move[2]})"
        draw_state(st, ax, f"ply {k}: {name} {txt}")
    for ax in np.atleast_1d(axs).ravel()[len(pick):]:
        ax.axis("off")
    w = res["winner"]
    fig.suptitle(("silver wins" if w == MAX else "gold wins" if w == MIN else "draw") + f" after {res['plies']} plies", fontsize=12)
    plt.tight_layout(); plt.show()


def random_position(k, n=5, walls=None, max_plies=None):
    s, player, ply = initial_state(n, walls, max_plies), MAX, 0
    while ply < k and not game_over(s, ply):
        s = apply_move(s, random.choice(get_possible_moves(s, player, prune=False)), player)
        player, ply = -player, ply + 1
    return s, ply, player
