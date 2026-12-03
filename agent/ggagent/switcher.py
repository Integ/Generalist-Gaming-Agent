"""Pick, per game, whichever of two policies makes the on-screen score grow faster.

No single policy is best everywhere: on the jam test set our agent and the public Qwen-coach
baseline each win about half the games. The game itself says which is working: the score on
screen. The planner's model reads that score on every look (Plan.score), so the switcher can
try each policy for a stretch of the game and then keep the one that earned more.

    explore  policy 0 for the first EXPLORE fraction of the game, then policy 1 for the next;
    exploit  whichever earned more score per second, for the rest of the game.

Score earned in a window is the sum of the rises between consecutive readings in it (a drop
is a restart, not a loss). With no readable score (the model sees none), policy 0 plays on.
`primary` must be our Agent: it keeps observing (planner + score readings) while the other
policy plays.
"""
from __future__ import annotations

from gga.protocol import Action

EXPLORE = 0.15          # share of the game each policy gets to show what it earns
MIN_READINGS = 3        # readings a window needs before its rate is trusted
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
        self.length_s = 600.0

    def _scores(self) -> list[tuple[float, float]]:
        planner = getattr(self.policies[0], "planner", None)
        return list(planner.scores) if planner is not None else []

    def _pick(self, t: float) -> int:
        w = EXPLORE * self.length_s
        if t < w:
            return 0
        if t < 2 * w:
            return 1
        if self.choice is None:
            s = self._scores()
            a, na = earned(s, 0.0, w)
            b, nb = earned(s, w, 2 * w)
            self.choice = 1 if (na >= MIN_READINGS and nb >= MIN_READINGS and b > MARGIN * a and b > 0) else 0
            print(f"switcher: ours earned {a:g} ({na} readings), {self.names[1]} {b:g} ({nb}) -> "
                  f"{self.names[self.choice]}", flush=True)
        return self.choice

    def step(self, obs, tools) -> Action:
        t = float(obs.elapsed_s)
        if t < self.last_elapsed - 1.0:      # a new game
            self.choice = None
            info = obs.info or {}
            self.length_s = max(60.0, t + float(info.get("remaining_s") or 600.0))
        self.last_elapsed = t
        i = self._pick(t)
        if i == 1:
            self.policies[0].observe_only(obs)   # keep the score readings coming
        return self.policies[i].step(obs, tools)
