"""Route each game, by its brief, to the policy that suits its kind.

On the jam test set (mostly real-time js13k arcade games) our fast heuristic agent beats the
public 0.388 notebook's thinking-coach agent, at 2 and at 10 minutes, yet on the public board's
hidden games the 0.388 agent is clearly ahead (hidden-game mean about 0.17 vs our 0.10). The
hidden games span ten genres; the coach's prompt has tactics for idle, tower defence, 2048-like,
puzzle, card and tutorial games, where thinking pays and random fast inputs do not. So: real-time
action games -> `fast` (ours), everything else -> `slow` (the thinking-coach agent).
"""
from __future__ import annotations

import re

SLOW_WORDS = (r"puzzle|strateg|tower defen[cs]e|idle|incremental|clicker|card|deck|turn[- ]based|"
              r"each turn|2048|merge|match[- ]?3|tiles?\b|sokoban|chess|board game|build|upgrade|buy|"
              r"shop|resource|manage|economy|word|quiz|tutorial|level editor|place\b|placing")
FAST_WORDS = (r"dodge|avoid|shoot|fire|jump|run\b|runner|race|racing|drive|steer|fly|asteroid|"
              r"enemies|bullet|survive|platform|reflex|speed|arcade|endless|car\b|ship\b")


def kind(info: dict) -> str:
    """'fast' for real-time action games, 'slow' for games that reward thinking."""
    text = " ".join(str(info.get(k) or "") for k in ("genre", "description", "controls")).lower()
    slow = len(re.findall(SLOW_WORDS, text))
    fast = len(re.findall(FAST_WORDS, text))
    return "fast" if fast > slow else "slow"


class Router:
    def __init__(self, fast, slow) -> None:
        self.policies = {"fast": fast, "slow": slow}
        self.last_elapsed = float("inf")
        self.current = "fast"

    def step(self, obs, tools):
        t = float(obs.elapsed_s)
        if t < self.last_elapsed - 1.0:      # a new game
            self.current = kind(obs.info or {})
            print(f"router: {self.current}", flush=True)
        self.last_elapsed = t
        return self.policies[self.current].step(obs, tools)
