"""ggagent.switcher: try two policies, keep the one that earns more on-screen score."""
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "agent"))
from gga.protocol import Action  # noqa: E402
from ggagent.planner import parse_plan  # noqa: E402
from ggagent.switcher import Switcher, earned  # noqa: E402


def test_earned_counts_rises_and_ignores_restarts():
    s = [(1, 0), (2, 10), (3, 30), (4, 0), (5, 5), (9, 100)]
    assert earned(s, 0, 6) == (35.0, 5)


def test_parse_plan_reads_score():
    assert parse_plan('{"screen":"playing","score":"1,250"}', 0, 100, 100).score == 1250.0
    assert parse_plan('{"screen":"playing","score":null}', 0, 100, 100).score is None


class _Ours:
    def __init__(self):
        self.planner = SimpleNamespace(scores=[])
        self.steps = self.observed = 0

    def step(self, obs, tools):
        self.steps += 1
        return Action("skip", meta={"who": "ours"})

    def observe_only(self, obs):
        self.observed += 1


class _Other:
    def __init__(self):
        self.steps = 0

    def step(self, obs, tools):
        self.steps += 1
        return Action("skip", meta={"who": "other"})


def obs(t, remaining):
    return SimpleNamespace(elapsed_s=t, info={"remaining_s": remaining})


def run(rate_ours, rate_other):
    ours, other = _Ours(), _Other()
    sw = Switcher(ours, other)
    who = []
    for i in range(1, 101):                     # a 100 s game, a step a second
        t = float(i)
        if t < 15:
            ours.planner.scores.append((t, rate_ours * t))
        elif t < 30:
            ours.planner.scores.append((t, rate_ours * 15 + rate_other * (t - 15)))
        who.append(sw.step(obs(t, 100 - t), []).meta["who"])
    return who, ours, other


def test_keeps_ours_when_it_earns_more():
    who, ours, other = run(10, 2)
    assert who[:14] == ["ours"] * 14 and set(who[15:29]) == {"other"} and set(who[31:]) == {"ours"}
    assert ours.observed == 15                  # the planner kept watching while the other played


def test_switches_when_the_other_earns_more():
    who, _, _ = run(1, 10)
    assert set(who[31:]) == {"other"}


def test_no_score_keeps_ours():
    ours, other = _Ours(), _Other()
    sw = Switcher(ours, other)
    who = [sw.step(obs(float(i), 100 - i), []).meta["who"] for i in range(1, 101)]
    assert set(who[31:]) == {"ours"}
