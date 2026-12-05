#!/usr/bin/env python3
"""
Naadam Gallop - Mongolian Naadam horse race (side-scrolling), Python + tkinter.
"""
import argparse
import math
import random
import sys

W = H = 240
PX = 40
PW = 26
GROUND = 196
GRAVITY = 750.0
JUMP_V = -280.0

STAGES = [
    dict(name="GRASSLAND", speed=115, length=2600, rival=0.00, gap=(170, 270),
         kinds=["rock", "rock", "fence"],
         sky=(120, 190, 240), far=(110, 150, 170), near=(90, 160, 90), ground=(70, 140, 60)),
    dict(name="GOBI DESERT", speed=130, length=3000, rival=0.03, gap=(140, 230),
         kinds=["rock", "fence", "bird"],
         sky=(240, 200, 140), far=(200, 150, 100), near=(215, 175, 105), ground=(205, 165, 95)),
    dict(name="MOUNTAINS", speed=145, length=3400, rival=0.05, gap=(115, 190),
         kinds=["rock", "fence", "bird", "bird"],
         sky=(70, 90, 140), far=(80, 90, 120), near=(70, 100, 80), ground=(55, 85, 60)),
]
N_RIVALS = 3
RIVAL_LANES = [178, 187, 209]
RIVAL_COLORS = [(150, 90, 40), (60, 40, 30), (210, 210, 200)]

OBST = {
    "rock":  (12, 12, 0),
    "fence": (10, 18, 0),
    "bird":  (12, 8, 22),
}


class Obstacle:
    def __init__(self, kind, x):
        self.kind, self.x = kind, x
        self.w, self.h, self.lift = OBST[kind]

    def rect_screen(self, dist):
        sx = PX + (self.x - dist)
        top = GROUND - self.lift - self.h
        return sx, top, self.w, self.h


class Rival:
    def __init__(self, lane, color, stage):
        self.lane, self.color = lane, color
        self.dist = 0.0
        self.factor = 1.0
        self.timer = 0.0
        self.bonus = stage["rival"]

    def update(self, dt, base):
        self.timer -= dt
        if self.timer <= 0:
            self.factor = 0.96 + self.bonus + random.random() * 0.07
            self.timer = 1.0 + random.random()
        self.dist += base * self.factor * dt


class Inputs:
    def __init__(self):
        self.up = self.down = self.a = self.b = False
        self._pa = self._pb = False
        self.a_pressed = self.b_pressed = False

    def set(self, up, down, a, b):
        self.up, self.down = up, down
        self.a_pressed = a and not self._pa
        self.b_pressed = b and not self._pb
        self.a, self.b = a, b
        self._pa, self._pb = a, b


class Game:
    TITLE, COUNTDOWN, RACE, FINISH, ALLCLEAR = range(5)

    def __init__(self, seed=None):
        self.rng = random.Random(seed)
        self.state = self.TITLE
        self.stage_i = 0
        self.total_time = 0.0
        self.paused = False
        self.t = 0.0
        self.rank = 1
        self.won = False

    def start_stage(self):
        st = STAGES[self.stage_i]
        self.stage = st
        self.dist = 0.0
        self.y = 0.0
        self.vy = 0.0
        self.ducking = False
        self.stamina = 100.0
        self.exhausted = False
        self.boosting = False
        self.slow_t = 0.0
        self.invul_t = 0.0
        self.race_time = 0.0
        self.rivals = [Rival(RIVAL_LANES[i], RIVAL_COLORS[i], st) for i in range(N_RIVALS)]
        for r in self.rivals:
            r.timer = 0
        self.obstacles = []
        x = 420.0
        while x < st["length"] - 250:
            self.obstacles.append(Obstacle(self.rng.choice(st["kinds"]), x))
            x += self.rng.uniform(*st["gap"])
        self.state = self.COUNTDOWN
        self.cd = 3.0

    @property
    def on_ground(self):
        return self.y <= 0.0

    def speed(self):
        s = self.stage["speed"]
        if self.boosting:
            s *= 1.35
        if self.slow_t > 0:
            s *= 0.45
        return s

    def player_rect(self):
        h = 16 if self.ducking else 26
        return PX, GROUND - self.y - h, PW, h

    def current_rank(self):
        return 1 + sum(1 for r in self.rivals if r.dist > self.dist)

    def update(self, dt, inp):
        self.t += dt
        if self.state == self.TITLE:
            if inp.a_pressed or inp.b_pressed:
                self.stage_i, self.total_time = 0, 0.0
                self.start_stage()
        elif self.state == self.COUNTDOWN:
            self.cd -= dt
            if self.cd <= -0.6:
                self.state = self.RACE
        elif self.state == self.RACE:
            if inp.b_pressed:
                self.paused = not self.paused
            if not self.paused:
                self.update_race(dt, inp)
        elif self.state == self.FINISH:
            self.fin_t -= dt
            self.dist += self.stage["speed"] * 0.5 * dt
            for r in self.rivals:
                r.update(dt, self.stage["speed"])
            if self.fin_t <= 0:
                if self.won:
                    self.stage_i += 1
                    if self.stage_i >= len(STAGES):
                        self.state = self.ALLCLEAR
                    else:
                        self.start_stage()
                else:
                    self.start_stage()
        elif self.state == self.ALLCLEAR:
            if inp.a_pressed or inp.b_pressed:
                self.state = self.TITLE

    def update_race(self, dt, inp):
        base = self.stage["speed"]
        self.race_time += dt

        self.ducking = inp.down and self.on_ground
        if inp.up and self.on_ground and not self.ducking:
            self.vy = -JUMP_V
            self.y = 0.001
        if not self.on_ground:
            self.vy -= GRAVITY * dt
            self.y += self.vy * dt
            if self.y <= 0:
                self.y, self.vy = 0.0, 0.0

        want = inp.a and not self.exhausted
        self.boosting = want and self.stamina > 0
        if self.boosting:
            self.stamina -= 32 * dt
            if self.stamina <= 0:
                self.stamina, self.exhausted = 0.0, True
        else:
            self.stamina = min(100.0, self.stamina + 11 * dt)
            if self.exhausted and self.stamina >= 25:
                self.exhausted = False

        self.slow_t = max(0.0, self.slow_t - dt)
        self.invul_t = max(0.0, self.invul_t - dt)

        self.dist += self.speed() * dt
        for r in self.rivals:
            r.update(dt, base)

        if self.invul_t <= 0:
            px, py, pw, ph = self.player_rect()
            for o in self.obstacles:
                ox, oy, ow, oh = o.rect_screen(self.dist)
                if ox > W or ox + ow < 0:
                    continue
                if px < ox + ow and px + pw > ox and py < oy + oh and py + ph > oy:
                    self.slow_t, self.invul_t = 0.8, 1.3
                    break

        if self.dist >= self.stage["length"]:
            self.rank = self.current_rank()
            self.won = self.rank == 1
            self.total_time += self.race_time
            self.state = self.FINISH
            self.fin_t = 2.8


def draw_horse(c, x, gy, col, t, rider, ducking=False, air=False):
    dark = tuple(max(0, v - 40) for v in col)
    c.rect(col, x, gy - 19, 22, 9)
    c.polygon(col, [(x + 18, gy - 19), (x + 24, gy - 28), (x + 28, gy - 25), (x + 22, gy - 15)])
    c.rect(col, x + 24, gy - 29, 8, 5)
    c.rect(dark, x - 5, gy - 19, 5, 3)
    ph = int(t * 12) % 2
    if air:
        legs = [(x + 1, -4, 6), (x + 5, -2, 7), (x + 16, 5, 6), (x + 19, 6, 5)]
    elif ph:
        legs = [(x + 1, -3, 10), (x + 5, 1, 10), (x + 16, 3, 10), (x + 19, -1, 10)]
    else:
        legs = [(x + 1, 2, 10), (x + 5, -2, 10), (x + 16, -2, 10), (x + 19, 3, 10)]
    for lx, dx, ln in legs:
        c.line(dark, (lx, gy - 10), (lx + dx, gy - 10 + ln), 2)
    ry = gy - 26 + (5 if ducking else 0)
    c.rect(rider, x + 8, ry, 6, 8)
    c.circle((240, 200, 160), x + 11, ry - 3, 3)
    c.rect((200, 40, 40), x + 8, ry - 7, 6, 2)


def render(c, g):
    st = g.stage if hasattr(g, "stage") else STAGES[0]
    dist = g.dist if hasattr(g, "dist") else g.t * 60
    c.clear(st["sky"])
    c.circle((255, 240, 170), 208, 30, 13)
    for i in range(4):
        cx = (i * 90 - dist * 0.1) % (W + 80) - 40
        c.ellipse((255, 255, 255), cx, 30 + (i % 2) * 25, 40, 12)
    off = dist * 0.25
    pts = [(0, 170)] + [(x, 150 - 22 * abs(math.sin((x + off) / 38.0))) for x in range(0, W + 8, 8)] + [(W, 170)]
    c.polygon(st["far"], pts)
    off = dist * 0.5
    pts = [(0, 175)] + [(x, 165 - 10 * abs(math.sin((x + off) / 23.0))) for x in range(0, W + 8, 8)] + [(W, 175)]
    c.polygon(st["near"], pts)
    c.rect(st["ground"], 0, 172, W, H - 172)
    stripe = tuple(max(0, v - 18) for v in st["ground"])
    for i in range(10):
        gx = (i * 30 - dist) % (W + 30) - 15
        yy = 200 + (i % 3) * 12
        c.line(stripe, (gx, yy), (gx + 14, yy), 1)

    if g.state == Game.TITLE:
        draw_horse(c, 100, 170, (150, 90, 40), g.t, (30, 90, 200))
        c.text("NAADAM", W // 2, 40, (255, 255, 255), True)
        c.text("GALLOP", W // 2, 66, (255, 220, 80), True)
        if int(g.t * 2) % 2 == 0:
            c.text("PRESS A TO START", W // 2, 210, (255, 255, 255))
        return
    if g.state == Game.ALLCLEAR:
        c.text("ALL CLEAR!", W // 2, 70, (255, 220, 80), True)
        c.text("TOTAL TIME %.1f s" % g.total_time, W // 2, 110, (255, 255, 255))
        c.text("PRESS A", W // 2, 210, (255, 255, 255))
        return

    fx = PX + (st["length"] - dist)
    if -10 < fx < W:
        for i in range(0, 60, 6):
            c.rect((255, 255, 255) if (i // 6) % 2 else (20, 20, 20), fx, 172 + i, 6, 6)
    for o in g.obstacles:
        ox, oy, ow, oh = o.rect_screen(dist)
        if ox > W or ox + ow < -4:
            continue
        if o.kind == "rock":
            c.ellipse((120, 120, 120), ox, oy, ow, oh)
        elif o.kind == "fence":
            c.rect((110, 70, 30), ox, oy, ow, oh)
            c.rect((150, 100, 50), ox - 2, oy + 4, ow + 4, 3)
        else:
            wing = 3 if int(g.t * 10) % 2 else -3
            c.polygon((40, 40, 40), [(ox, oy + 4), (ox + 6, oy + 4 + wing), (ox + 12, oy + 4), (ox + 6, oy + 7)])

    for r in g.rivals:
        rx = PX + (r.dist - g.dist)
        if -40 < rx < W + 10:
            draw_horse(c, rx, r.lane, r.color, g.t + r.lane, (110, 110, 110))
    if g.invul_t <= 0 or int(g.t * 14) % 2:
        draw_horse(c, PX, GROUND - g.y, (150, 90, 40), g.t, (30, 90, 200), g.ducking, not g.on_ground)

    c.text("RANK %d/%d" % (g.current_rank(), N_RIVALS + 1), 38, 8, (255, 255, 255))
    c.text(st["name"], W // 2 + 10, 8, (255, 255, 255))
    c.text("%.1fs" % g.race_time, W - 24, 8, (255, 255, 255))
    c.rect((30, 30, 30), 8, 20, 224, 4)
    c.rect((255, 220, 80), 8, 20, 224 * min(1.0, g.dist / st["length"]), 4)
    c.rect((30, 30, 30), 8, 228, 70, 6)
    c.rect((200, 60, 60) if g.exhausted else (80, 200, 255), 8, 228, 70 * g.stamina / 100.0, 6)
    c.text("STAMINA", 116, 231, (255, 255, 255))

    if g.state == Game.COUNTDOWN:
        label = str(int(math.ceil(g.cd))) if g.cd > 0 else "GO!"
        c.text(label, W // 2, 100, (255, 255, 255), True)
    elif g.state == Game.FINISH:
        c.text("WINNER!" if g.won else "RETRY", W // 2, 90, (255, 220, 80) if g.won else (255, 120, 120), True)
        c.text("RANK %d" % g.rank, W // 2, 120, (255, 255, 255))
    elif g.paused:
        c.text("PAUSE", W // 2, 100, (255, 255, 255), True)

