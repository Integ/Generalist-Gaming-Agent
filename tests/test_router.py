"""ggagent.router: real-time action games to the fast policy, the rest to the thinking one."""
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "agent"))
from ggagent.router import Router, kind  # noqa: E402


def test_kind():
    assert kind({"description": "Dodge the asteroids and shoot enemies.", "controls": "Arrows steer, Space fires."}) == "fast"
    assert kind({"description": "A tower defence game: build towers and upgrade them.", "controls": "Click to place."}) == "slow"
    assert kind({"description": "Slide the tiles to merge equal numbers (2048).", "controls": "Arrow keys."}) == "slow"


class _P:
    def __init__(self, name):
        self.name = name

    def step(self, obs, tools):
        return self.name


def test_router_picks_per_game():
    r = Router(_P("fast"), _P("slow"))
    o = lambda t, d: SimpleNamespace(elapsed_s=t, info={"description": d})
    assert r.step(o(0.2, "Shoot the enemy ships."), []) == "fast"
    assert r.step(o(5.0, "anything"), []) == "fast"          # same game: kept
    assert r.step(o(0.2, "A card game: build a deck."), []) == "slow"
