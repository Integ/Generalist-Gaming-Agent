"""Pick, per game, whichever of two policies makes the on-screen score grow faster.

No single policy is best everywhere: on the jam test set our agent and the public Qwen-coach
baseline each win about half the games. The game itself says which is working: the score on
screen. The planner's model reads that score on every look (Plan.score), so the switcher can
try each policy for a stretch of the game and then keep the one that earned more.

    explore  four windows of WINDOW of the game each, in the order 0, 1, 1, 0 (ABBA), starting
             once the score is first read (no reading by START_BY of the game: ours plays on): a game's scoring
             usually speeds up as it goes, and ABBA gives both policies the same mean time;
    exploit  whichever earned more score in its two windows, for the rest of the game.

Score earned in a window is the sum of the rises between consecutive readings in it (a drop
is a restart, not a loss). With no readable score (the model sees none), policy 0 plays on.
`primary` must be our Agent: it keeps observing (planner + score readings) while the other
policy plays.
"""
from __future__ import annotations

from gga.protocol import Action

WINDOW = 0.075          # share of the game per explore window (four windows)
ORDER = (0, 1, 1, 0)    # ABBA: cancels a linear rise in scoring rate over the game
START_BY = 0.1          # explore starts at the first score reading, or by this share of the game
MIN_READINGS = 3        # readings each policy needs before its rate is trusted
MARGIN = 1.15           # the second policy must earn this much more to take over


def earned(scores: list[tuple[float, float]], start: float, end: float) -> tuple[float, int]:
    """Sum of score rises between consecutive readings with start <= t < end, and how many readings."""
    pts = [(t, s) for t, s in scores if start <= t < end]
    return sum(max(0.0, b - a) for (_, a), (_, b) in zip(pts, pts[1:])), len(pts)


class Switcher:
    def __init__(self, primary, other, name_other: str = "other") -> None:
        self.policies = [primary, other]
        self.names = ["ours", name_other]
        self.last_elapsed = float("inf")
        self.choice: int | None = None
        self.start: float | None = None
        self.length_s = 600.0

    def _scores(self) -> list[tuple[float, float]]:
        planner = getattr(self.policies[0], "planner", None)
        return list(planner.scores) if planner is not None else []

    def _start(self) -> float | None:
        if self.start is None:
            s = self._scores()
            if s:
                self.start = s[0][0]
        return self.start

    def _pick(self, t: float) -> int:
        start = self._start()
        if start is not None and start > START_BY * self.length_s and self.choice is None:
            start = None
        if start is None:
            return 0            # no readable score yet (or ever): nothing to compare, ours plays
        w = WINDOW * self.length_s
        k = int((t - start) // w)
        if k < len(ORDER):
            return ORDER[k]
        if self.choice is None:
            s = self._scores()
            got = [[0.0, 0], [0.0, 0]]
            for i, who in enumerate(ORDER):
                e, n = earned(s, start + i * w, start + (i + 1) * w)
                got[who][0] += e
                got[who][1] += n
            (a, na), (b, nb) = got
            self.choice = 1 if (na >= MIN_READINGS and nb >= MIN_READINGS and b > MARGIN * a and b > 0) else 0
            print(f"switcher: ours earned {a:g} ({na} readings), {self.names[1]} {b:g} ({nb}) -> "
                  f"{self.names[self.choice]}", flush=True)
        return self.choice

    def step(self, obs, tools) -> Action:
        t = float(obs.elapsed_s)
        if t < self.last_elapsed - 1.0:      # a new game
            self.choice = self.start = None
            info = obs.info or {}
            self.length_s = max(60.0, t + float(info.get("remaining_s") or 600.0))
        self.last_elapsed = t
        i = self._pick(t)
        if i == 1:
            self.policies[0].observe_only(obs)   # keep the score readings coming
        return self.policies[i].step(obs, tools)
