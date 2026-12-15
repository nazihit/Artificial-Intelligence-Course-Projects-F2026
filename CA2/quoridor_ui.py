import sys
import time
import argparse
import importlib
import threading
import traceback

import pygame

from quoridor_engine import (MAX, MIN, BOARD_WALLS, S, idx, initial_state, pawn_moves, wall_reason,
                             move_error, apply_move, winner, game_over, shortest_path, shortest_path_length,
                             random_agent, greedy_agent)

W, H = 1000, 720
BOARD_PX = 600
OX, OY = 40, 80

BG = (28, 32, 44)
PANEL = (38, 43, 58)
TEXT = (236, 238, 244)
DIM = (150, 157, 175)
ACCENT = (98, 180, 255)
GOOD = (96, 200, 120)
BAD = (235, 90, 90)
CELL = (222, 196, 150)
CELL_ALT = (214, 186, 138)
GOAL_S = (186, 205, 235)
GOAL_G = (240, 214, 120)
WOOD = (122, 64, 30)
WOOD_LIGHT = (158, 92, 48)
SILVER = (205, 212, 224)
SILVER_DARK = (120, 130, 150)
GOLD = (240, 184, 40)
GOLD_DARK = (170, 118, 10)
PLAYER_COL = {MAX: (SILVER, SILVER_DARK), MIN: (GOLD, GOLD_DARK)}
PLAYER_NAME = {MAX: "Silver", MIN: "Gold"}
HUMAN = "Human"


def lerp(a, b, t):
    return a + (b - a) * t


def fit(font, text, width):
    if font.size(text)[0] <= width:
        return text
    while text and font.size(text + "...")[0] > width:
        text = text[:-1]
    return text + "..."


def wrap(font, text, width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        if font.size((cur + " " + w).strip())[0] <= width:
            cur = (cur + " " + w).strip()
        else:
            lines.append(cur)
            cur = w
    return lines + ([cur] if cur else [])


class Button:
    def __init__(self, rect, label):
        self.rect, self.label = pygame.Rect(rect), label

    def draw(self, surf, font, mouse, active=False, enabled=True):
        hover = enabled and self.rect.collidepoint(mouse)
        col = (70, 120, 190) if active else ((64, 72, 96) if hover else (50, 57, 78))
        if not enabled:
            col = (40, 44, 58)
        pygame.draw.rect(surf, col, self.rect, border_radius=10)
        if active:
            pygame.draw.rect(surf, ACCENT, self.rect, 2, border_radius=10)
        txt = font.render(self.label, True, TEXT if enabled else (100, 105, 120))
        surf.blit(txt, txt.get_rect(center=self.rect.center))

    def hit(self, pos):
        return self.rect.collidepoint(pos)


class Game:
    def __init__(self, n, ctrl, max_plies=None):
        self.n = n
        self.ctrl = ctrl
        self.state = initial_state(n, max_plies=max_plies)
        self.turn, self.ply, self.history = MAX, 0, []
        self.last_move = None
        self.result, self.reason = None, ""
        self.error = None
        self.paused = False
        self.thread, self.out, self.token = None, None, 0
        self.stats = None
        self.gate = time.time() + 0.4

    def name(self, who):
        return self.ctrl[who][0]

    def is_agent(self, who):
        return self.ctrl[who][1] is not None

    def agent_turn(self):
        return self.result is None and self.is_agent(self.turn)

    def human_can_act(self):
        return self.result is None and self.error is None and not self.is_agent(self.turn)

    def has_human(self):
        return not (self.is_agent(MAX) and self.is_agent(MIN))

    def play(self, move):
        self.history.append((self.state, self.turn, self.ply, move))
        self.state = apply_move(self.state, move, self.turn)
        self.last_move = (self.turn, move)
        self.ply += 1
        w = winner(self.state)
        if w:
            self.result, self.reason = w, "reached the goal row"
        elif game_over(self.state, self.ply):
            self.result, self.reason = 0, f"draw after {self.ply} plies"
        else:
            self.turn = -self.turn
        self.gate = time.time() + (0.45 if not self.has_human() else 0.25)

    def undo(self):
        if self.thread is not None or not self.history or not self.has_human():
            return False
        self.state, self.turn, self.ply, _ = self.history.pop()
        while self.history and self.is_agent(self.turn):
            self.state, self.turn, self.ply, _ = self.history.pop()
        self.result, self.reason, self.error = None, "", None
        self.last_move = (self.history[-1][1], self.history[-1][3]) if self.history else None
        return True

    def cancel(self):
        self.token += 1
        self.thread = None

    def start_agent(self):
        if (self.thread is not None or not self.agent_turn() or self.paused or self.error
                or time.time() < self.gate):
            return
        who, (name, fn) = self.turn, self.ctrl[self.turn]
        s, ply, token = self.state, self.ply, self.token

        def work():
            S.nodes = 0
            t0 = time.perf_counter()
            try:
                out, err = fn(s, ply, who), None
            except BaseException as e:
                out, err = None, (e, traceback.format_exc())
            self.out = dict(token=token, out=out, err=err, who=who, name=name, s=s,
                            dt=time.perf_counter() - t0, nodes=S.nodes)

        self.out = None
        self.thread = threading.Thread(target=work, daemon=True)
        self.thread.start()

    def poll_agent(self):
        if self.thread is None or self.thread.is_alive():
            return None
        self.thread = None
        o, self.out = self.out, None
        if o is None or o["token"] != self.token or self.result is not None:
            return None
        if o["err"]:
            e, tb = o["err"]
            sys.stderr.write(f"\n[quoridor_ui] agent '{o['name']}' crashed:\n{tb}\n")
            sys.stderr.flush()
            detail = f"{type(e).__name__}" + (f": {e}" if str(e) else "")
            hint = " (an unfinished TODO?)" if isinstance(e, NotImplementedError) else ""
            self.error = f"'{o['name']}' crashed: {detail}{hint}"
            return None
        out = o["out"]
        info = {}
        if isinstance(out, tuple) and len(out) == 2 and isinstance(out[1], dict):
            out, info = out
        move = tuple(out) if isinstance(out, list) else out
        bad = move_error(o["s"], move, o["who"])
        self.stats = dict(name=o["name"], dt=o["dt"], nodes=o["nodes"], info=info)
        if bad:
            self.result = -o["who"]
            self.reason = f"'{o['name']}' played an illegal move {move!r}: {bad}"
            return None
        self.play(move)
        return move


class App:
    def __init__(self, agents=None, silver=HUMAN, gold=None, size=5, max_plies=None):
        pygame.init()
        pygame.display.set_caption("Quoridor - Wall Wars")
        self.screen = pygame.display.set_mode((W, H))
        self.clock = pygame.time.Clock()
        self.f_title = pygame.font.Font(None, 76)
        self.f_big = pygame.font.Font(None, 40)
        self.f_med = pygame.font.Font(None, 30)
        self.f_small = pygame.font.Font(None, 23)

        self.controllers = {HUMAN: None}
        for k, v in (agents or {}).items():
            self.controllers[k] = v
        self.n_student = len(self.controllers) - 1
        self.controllers.setdefault("Random", random_agent)
        self.controllers.setdefault("Greedy racer", greedy_agent)
        self.names = list(self.controllers)
        if gold is None:
            gold = self.names[1] if len(self.names) > 1 else "Greedy racer"
        self.cfg = dict(size=size, silver=silver if silver in self.controllers else HUMAN,
                        gold=gold if gold in self.controllers else "Greedy racer", max_plies=max_plies)
        self.scene, self.game = "menu", None
        self.hover, self.orient, self.show_hints = None, "H", False
        self.msg, self.msg_until, self.msg_col = "", 0, TEXT
        self.anim, self.wall_anim = {}, {}
        self.fullscreen, self.running = False, True
        self._build_menu()

    def _build_menu(self):
        w, x0 = 190, (W - (3 * 190 + 2 * 14)) // 2
        self.size_btns = [(n, Button((x0 + i * (w + 14), 215, w, 46), lab))
                          for i, (n, lab) in enumerate(((5, "5x5  quick"), (7, "7x7"), (9, "9x9  classic")))]
        self.sel = {}
        for who, y in ((MAX, 345), (MIN, 445)):
            self.sel[who] = (Button((130, y, 56, 56), "<"), Button((W - 186, y, 56, 56), ">"),
                             pygame.Rect(200, y, W - 400, 56))
        self.btn_start = Button((W // 2 - 130, 600, 260, 58), "START GAME")

    def cycle(self, who, step):
        key = "silver" if who == MAX else "gold"
        i = self.names.index(self.cfg[key])
        self.cfg[key] = self.names[(i + step) % len(self.names)]

    def draw_menu(self):
        self.screen.fill(BG)
        t = self.f_title.render("QUORIDOR", True, TEXT)
        self.screen.blit(t, t.get_rect(center=(W // 2, 85)))
        s = self.f_med.render("Wall Wars - play your own agents, or play against them", True, DIM)
        self.screen.blit(s, s.get_rect(center=(W // 2, 132)))
        for who, x in ((MAX, W // 2 - 270), (MIN, W // 2 + 270)):
            self.draw_pawn(self.screen, x, 85, 26, who)
        mouse = pygame.mouse.get_pos()
        lab = self.f_small.render("Board", True, DIM)
        self.screen.blit(lab, lab.get_rect(center=(W // 2, 199)))
        for n, b in self.size_btns:
            b.draw(self.screen, self.f_med, mouse, active=(self.cfg["size"] == n))
        walls = BOARD_WALLS[self.cfg["size"]]
        info = self.f_small.render(f"{self.cfg['size']}x{self.cfg['size']} board, {walls} walls each", True, DIM)
        self.screen.blit(info, info.get_rect(center=(W // 2, 285)))
        for who, key, title in ((MAX, "silver", "Silver - bottom, moves first"), (MIN, "gold", "Gold - top")):
            left, right, box = self.sel[who]
            lab = self.f_small.render(title, True, DIM)
            self.screen.blit(lab, lab.get_rect(center=(W // 2, box.y - 18)))
            left.draw(self.screen, self.f_med, mouse)
            right.draw(self.screen, self.f_med, mouse)
            hover = box.collidepoint(mouse)
            pygame.draw.rect(self.screen, (64, 72, 96) if hover else (50, 57, 78), box, border_radius=10)
            nm = self.cfg[key]
            kind = "human" if nm == HUMAN else ("your agent" if self.names.index(nm) <= self.n_student else "built-in")
            txt = self.f_big.render(fit(self.f_big, nm, box.w - 30), True, PLAYER_COL[who][0])
            self.screen.blit(txt, txt.get_rect(center=(box.centerx, box.centery - 8)))
            k = self.f_small.render(kind, True, DIM)
            self.screen.blit(k, k.get_rect(center=(box.centerx, box.bottom - 10)))
        msg = (f"{self.n_student} agent(s) registered from your notebook" if self.n_student
               else "No agents registered yet - pass a dict of agents to launch_ui(...)")
        m = self.f_small.render(msg, True, DIM)
        self.screen.blit(m, m.get_rect(center=(W // 2, 560)))
        self.btn_start.draw(self.screen, self.f_big, mouse)

    def menu_click(self, pos):
        for n, b in self.size_btns:
            if b.hit(pos):
                self.cfg["size"] = n
        for who, (left, right, box) in self.sel.items():
            if left.hit(pos):
                self.cycle(who, -1)
            elif right.hit(pos) or box.collidepoint(pos):
                self.cycle(who, +1)
        if self.btn_start.hit(pos):
            self.start_game()

    def start_game(self):
        if self.game is not None:
            self.game.cancel()
        c = self.cfg
        ctrl = {MAX: (c["silver"], self.controllers[c["silver"]]), MIN: (c["gold"], self.controllers[c["gold"]])}
        self.game = Game(c["size"], ctrl, c["max_plies"])
        self.scene = "game"
        self.anim.clear(); self.wall_anim.clear()
        self.hover, self.msg = None, ""
        n = c["size"]
        self.gap = {5: 16, 7: 13, 9: 10}[n]
        self.cell = (BOARD_PX - (n - 1) * self.gap) / n
        self.period = self.cell + self.gap
        x = 700
        self.gbtns = {
            "undo": Button((x, 470, 130, 42), "Undo (U)"),
            "hint": Button((x + 140, 470, 130, 42), "Paths (P)"),
            "pause": Button((x, 520, 130, 42), "Pause (Space)"),
            "new": Button((x + 140, 520, 130, 42), "New (N)"),
            "menu": Button((x, 570, 270, 42), "Menu (Esc)"),
        }

    def cell_rect(self, r, c):
        return pygame.Rect(round(OX + c * self.period), round(OY + r * self.period), round(self.cell), round(self.cell))

    def cell_center(self, r, c):
        return (OX + c * self.period + self.cell / 2, OY + r * self.period + self.cell / 2)

    def wall_rect(self, w):
        o, r, c = w
        x0, y0 = OX + c * self.period, OY + r * self.period
        if o == "H":
            return pygame.Rect(round(x0), round(y0 + self.cell), round(2 * self.cell + self.gap), round(self.gap))
        return pygame.Rect(round(x0 + self.cell), round(y0), round(self.gap), round(2 * self.cell + self.gap))

    def locate(self, pos):
        n, cell, gap, period = self.game.n, self.cell, self.gap, self.period
        px, py = pos[0] - OX, pos[1] - OY
        tol = max(3, gap * 0.45)
        if px < -tol or py < -tol or px > BOARD_PX + tol or py > BOARD_PX + tol:
            return None
        px, py = min(max(px, 0), BOARD_PX - 0.01), min(max(py, 0), BOARD_PX - 0.01)
        col, row = min(int(px // period), n - 1), min(int(py // period), n - 1)
        wx, wy = px - col * period, py - row * period

        def gap_index(within, k):
            if within >= cell - tol and k <= n - 2:
                return k
            if within < tol and k >= 1:
                return k - 1
            return None
        gx, gy = gap_index(wx, col), gap_index(wy, row)
        if gx is None and gy is None:
            return ("cell", row, col)
        if gx is not None and gy is None:
            r = row - 1 if wy < cell / 2 else row
            return ("wall", "V", min(max(r, 0), n - 2), gx)
        if gy is not None and gx is None:
            c = col - 1 if wx < cell / 2 else col
            return ("wall", "H", gy, min(max(c, 0), n - 2))
        return ("wall", self.orient, gy, gx)

    def flash(self, text, col=TEXT, secs=2.2):
        self.msg, self.msg_col, self.msg_until = text, col, time.time() + secs

    def human_click(self, pos):
        g = self.game
        if not g.human_can_act():
            return
        hit = self.locate(pos)
        if hit is None:
            return
        s = g.state
        if hit[0] == "cell":
            dest = ("move", hit[1], hit[2])
            if dest in pawn_moves(s, g.turn):
                self.do_move(dest)
            elif (hit[1], hit[2]) not in (s.pos[0], s.pos[1]):
                self.flash("Click a highlighted cell to move, or a groove to place a wall", DIM)
        else:
            reason = wall_reason(s, hit[1:], g.turn)
            if reason:
                self.flash(reason.capitalize() + "!", BAD)
            else:
                self.do_move(hit[1:])

    def do_move(self, move):
        g = self.game
        who, before = g.turn, g.state
        g.play(move)
        self.register_anim(who, before, move)

    def register_anim(self, who, before, move):
        now = time.time()
        if move[0] == "move":
            self.anim[who] = (self.cell_center(*before.pos[idx(who)]), self.cell_center(move[1], move[2]), now)
        elif move[0] != "pass":
            self.wall_anim[move] = now

    def handle_event(self, e):
        if e.type == pygame.QUIT:
            self.running = False
        elif self.scene == "menu":
            if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                self.menu_click(e.pos)
            elif e.type == pygame.KEYDOWN:
                if e.key in (pygame.K_RETURN, pygame.K_SPACE):
                    self.start_game()
                elif e.key == pygame.K_ESCAPE:
                    self.running = False
        else:
            if e.type == pygame.MOUSEMOTION:
                self.hover = self.locate(e.pos)
            elif e.type == pygame.MOUSEBUTTONDOWN:
                if e.button == 1:
                    for k, b in self.gbtns.items():
                        if b.hit(e.pos):
                            self.press(k)
                            return
                    self.human_click(e.pos)
                elif e.button == 3:
                    self.toggle_orient()
            elif e.type == pygame.MOUSEWHEEL:
                self.toggle_orient()
            elif e.type == pygame.KEYDOWN:
                k = e.key
                if k == pygame.K_ESCAPE:
                    self.press("menu")
                elif k == pygame.K_r:
                    self.toggle_orient()
                elif k == pygame.K_p:
                    self.press("hint")
                elif k == pygame.K_u:
                    self.press("undo")
                elif k == pygame.K_n:
                    self.press("new")
                elif k == pygame.K_SPACE:
                    self.press("pause")
                elif k == pygame.K_f:
                    self.fullscreen = not self.fullscreen
                    pygame.display.set_mode((W, H), pygame.FULLSCREEN | pygame.SCALED if self.fullscreen else 0)

    def toggle_orient(self):
        self.orient = "V" if self.orient == "H" else "H"
        self.hover = self.locate(pygame.mouse.get_pos())
        self.flash(f"Walls at a crossing are now {'horizontal' if self.orient == 'H' else 'vertical'}", DIM, 1.2)

    def press(self, key):
        g = self.game
        if key == "undo":
            if g.undo():
                self.anim.clear()
            else:
                self.flash("Nothing to undo right now", DIM)
        elif key == "hint":
            self.show_hints = not self.show_hints
        elif key == "pause":
            g.paused = not g.paused
        elif key == "new":
            self.start_game()
        elif key == "menu":
            g.cancel()
            self.scene = "menu"

    def draw_pawn(self, surf, x, y, r, who):
        light, dark = PLAYER_COL[who]
        pygame.draw.circle(surf, (60, 45, 30), (x + 2, y + r * 0.18), r)
        pygame.draw.circle(surf, dark, (x, y), r)
        pygame.draw.circle(surf, light, (x, y - r * 0.08), r * 0.86)
        pygame.draw.circle(surf, tuple(min(255, c + 25) for c in light), (x - r * 0.25, y - r * 0.38), r * 0.28)
        if who == MAX:
            pygame.draw.circle(surf, dark, (x, y - r * 0.08), r * 0.30, 3)

    def pawn_px(self, who, st):
        target = self.cell_center(*st.pos[idx(who)])
        a = self.anim.get(who)
        if a:
            t = (time.time() - a[2]) / 0.18
            if t >= 1:
                del self.anim[who]
            else:
                t = 1 - (1 - t) ** 3
                return (lerp(a[0][0], a[1][0], t), lerp(a[0][1], a[1][1], t))
        return target

    def draw_wall(self, w, col=WOOD, alpha=255, grow=1.0):
        rect = self.wall_rect(w)
        if grow < 1:
            rect = rect.inflate(-rect.w * (1 - grow) * (w[0] == "H"), -rect.h * (1 - grow) * (w[0] == "V"))
        surf = pygame.Surface(rect.size, pygame.SRCALPHA)
        pygame.draw.rect(surf, (*col, alpha), surf.get_rect(), border_radius=5)
        if col == WOOD:
            pygame.draw.rect(surf, (*WOOD_LIGHT, alpha), surf.get_rect().inflate(-2, -2), 2, border_radius=4)
        self.screen.blit(surf, rect)

    def draw_game(self):
        g, s = self.game, self.game.state
        n = g.n
        self.screen.fill(BG)
        pygame.draw.rect(self.screen, (84, 52, 30), (OX - 14, OY - 14, BOARD_PX + 28, BOARD_PX + 28), border_radius=14)
        pygame.draw.rect(self.screen, (58, 36, 20), (OX - 14, OY - 14, BOARD_PX + 28, BOARD_PX + 28), 3, border_radius=14)
        legal = {(m[1], m[2]) for m in pawn_moves(s, g.turn)} if g.human_can_act() else set()
        for r in range(n):
            for c in range(n):
                col = CELL if (r + c) % 2 == 0 else CELL_ALT
                col = GOAL_S if r == 0 else GOAL_G if r == n - 1 else col
                pygame.draw.rect(self.screen, col, self.cell_rect(r, c), border_radius=8)
        if g.last_move and g.last_move[1][0] == "move":
            pygame.draw.rect(self.screen, (120, 160, 235), self.cell_rect(g.last_move[1][1], g.last_move[1][2]), 3, border_radius=8)
        if self.show_hints:
            for who in (MAX, MIN):
                p = shortest_path(s, who)
                if p and len(p) > 1:
                    pts = [self.cell_center(*q) for q in p]
                    pygame.draw.lines(self.screen, PLAYER_COL[who][1], False, pts, 4)
                    for q in pts[1:]:
                        pygame.draw.circle(self.screen, PLAYER_COL[who][1], q, 5)
        mouse = pygame.mouse.get_pos()
        for (r, c) in legal:
            rc = self.cell_rect(r, c)
            hovering = self.hover == ("cell", r, c)
            ov = pygame.Surface(rc.size, pygame.SRCALPHA)
            pygame.draw.rect(ov, (*GOOD, 120 if hovering else 70), ov.get_rect(), border_radius=8)
            self.screen.blit(ov, rc)
            pygame.draw.circle(self.screen, GOOD, rc.center, 12 if hovering else 8)
        now = time.time()
        for w in s.walls:
            t0 = self.wall_anim.get(w)
            grow = 1.0 if t0 is None else min(1.0, (now - t0) / 0.18)
            if grow >= 1:
                self.wall_anim.pop(w, None)
            self.draw_wall(w, WOOD, 255, grow)
        if g.human_can_act() and self.hover and self.hover[0] == "wall":
            w = self.hover[1:]
            self.draw_wall(w, GOOD if wall_reason(s, w, g.turn) is None else BAD, 200)
        for who in (MIN, MAX):
            x, y = self.pawn_px(who, s)
            self.draw_pawn(self.screen, x, y, self.cell * 0.34, who)
        self.screen.blit(self.f_small.render("silver's goal", True, (90, 110, 150)), (OX + 8, OY + 4))
        self.screen.blit(self.f_small.render("gold's goal", True, (140, 110, 20)), (OX + 8, OY + BOARD_PX - 22))
        self.draw_panel(mouse)
        if g.result is not None:
            self.draw_result()

    def draw_panel(self, mouse):
        g, s = self.game, self.game.state
        x0 = 700
        pygame.draw.rect(self.screen, PANEL, (x0 - 20, 0, W - x0 + 20, H))
        self.screen.blit(self.f_big.render("QUORIDOR", True, TEXT), (x0, 28))
        self.screen.blit(self.f_small.render(f"{g.n}x{g.n}  -  ply {g.ply} / {s.max_plies}", True, DIM), (x0, 62))
        for i, who in enumerate((MIN, MAX)):
            y = 100 + i * 118
            active = g.turn == who and g.result is None
            pygame.draw.rect(self.screen, (52, 60, 84) if active else (44, 50, 70), (x0, y, 270, 106), border_radius=12)
            if active:
                pygame.draw.rect(self.screen, PLAYER_COL[who][0], (x0, y, 270, 106), 3, border_radius=12)
            self.draw_pawn(self.screen, x0 + 34, y + 36, 20, who)
            self.screen.blit(self.f_med.render(PLAYER_NAME[who], True, TEXT), (x0 + 66, y + 10))
            self.screen.blit(self.f_small.render(fit(self.f_small, g.name(who), 190), True, PLAYER_COL[who][0]), (x0 + 66, y + 34))
            self.screen.blit(self.f_small.render(f"steps to goal: {shortest_path_length(s, who)}", True, DIM), (x0 + 66, y + 54))
            self.screen.blit(self.f_small.render(f"walls left: {s.left[idx(who)]}", True, DIM), (x0 + 14, y + 80))
            total = BOARD_WALLS[g.n]
            wd = min(14, 140 // total - 2)
            for k in range(total):
                col = WOOD_LIGHT if k < s.left[idx(who)] else (70, 76, 96)
                pygame.draw.rect(self.screen, col, (x0 + 118 + k * (wd + 2), y + 82, wd, 16), border_radius=3)
        y = 340
        if g.error:
            for k, line in enumerate(wrap(self.f_small, g.error + ". See the console / notebook output for the traceback. Esc = menu", 265)[:5]):
                self.screen.blit(self.f_small.render(line, True, BAD), (x0, y + k * 19))
        elif g.result is None:
            if g.agent_turn():
                dots = "." * (1 + int(time.time() * 3) % 3)
                txt, col = ("paused" if g.paused else f"{PLAYER_NAME[g.turn]} is thinking{dots}"), ACCENT
            else:
                txt, col = f"{PLAYER_NAME[g.turn]}: your move", PLAYER_COL[g.turn][0]
            self.screen.blit(self.f_med.render(txt, True, col), (x0, y))
            if self.msg and time.time() < self.msg_until:
                self.screen.blit(self.f_small.render(self.msg, True, self.msg_col), (x0, y + 32))
            if g.stats:
                st = g.stats
                line = f"{fit(self.f_small, st['name'], 120)}: {st['dt']*1000:.0f} ms, {st['nodes']} nodes"
                self.screen.blit(self.f_small.render(line, True, DIM), (x0, y + 58))
                extra = ", ".join(f"{k} {v}" for k, v in list(st["info"].items())[:3])
                if extra:
                    self.screen.blit(self.f_small.render(fit(self.f_small, extra, 265), True, DIM), (x0, y + 78))
        for k, b in self.gbtns.items():
            en = (k != "undo") or (len(g.history) > 0 and g.thread is None and g.has_human())
            b.draw(self.screen, self.f_small, mouse, active=(k == "hint" and self.show_hints) or (k == "pause" and g.paused), enabled=en)

    def draw_result(self):
        g = self.game
        ov = pygame.Surface((W, H), pygame.SRCALPHA)
        ov.fill((10, 12, 20, 170))
        self.screen.blit(ov, (0, 0))
        title, col = ("Draw!", TEXT) if g.result == 0 else (f"{PLAYER_NAME[g.result]} wins!", PLAYER_COL[g.result][0])
        cx = OX + BOARD_PX // 2
        t = self.f_title.render(title, True, col)
        self.screen.blit(t, t.get_rect(center=(cx, 270)))
        if g.result != 0:
            self.screen.blit(self.f_med.render(f"({g.name(g.result)})", True, TEXT), self.f_med.render(f"({g.name(g.result)})", True, TEXT).get_rect(center=(cx, 318)))
        for k, line in enumerate(wrap(self.f_small, g.reason, BOARD_PX - 40)):
            r = self.f_small.render(line, True, BAD if "illegal" in g.reason else DIM)
            self.screen.blit(r, r.get_rect(center=(cx, 352 + k * 22)))
        sub = self.f_small.render("N = new game   U = undo   Esc = menu", True, TEXT)
        self.screen.blit(sub, sub.get_rect(center=(cx, 420)))

    def update(self):
        if self.scene != "game":
            return
        g = self.game
        g.start_agent()
        before, who = g.state, g.turn
        mv = g.poll_agent()
        if mv is not None:
            self.register_anim(who, before, mv)

    def tick(self):
        for e in pygame.event.get():
            self.handle_event(e)
        self.update()
        (self.draw_menu if self.scene == "menu" else self.draw_game)()
        pygame.display.flip()

    def run(self):
        try:
            while self.running:
                self.tick()
                self.clock.tick(60)
        finally:
            if self.game is not None:
                self.game.cancel()
            pygame.quit()


def launch_ui(agents=None, silver=HUMAN, gold=None, size=5, autostart=False, max_plies=None):
    app = App(agents, silver, gold, size, max_plies)
    if autostart:
        app.start_game()
    app.run()


def main():
    ap = argparse.ArgumentParser(description="Quoridor - Wall Wars (pygame window for your agents)")
    ap.add_argument("--agents", help="python module that defines AGENTS = {'name': agent_function}")
    ap.add_argument("--silver", default=HUMAN)
    ap.add_argument("--gold")
    ap.add_argument("--size", type=int, default=5, choices=[5, 7, 9])
    ap.add_argument("--autostart", action="store_true")
    args = ap.parse_args()
    agents = {}
    if args.agents:
        sys.path.insert(0, ".")
        agents = importlib.import_module(args.agents).AGENTS
    launch_ui(agents, args.silver, args.gold, args.size, args.autostart)


if __name__ == "__main__":
    main()
