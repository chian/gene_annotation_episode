"""Continuation: the head's credit is the gain of the expectation sheet (``credit.py``) and accumulates without a
declared limit, so its controller is the accumulation
controller, a port of nano-graphrag's EstimatorController, with the adaptive threshold and the head's own window and
streak (``HEAD_CONTROL`` below) and no list of items (``items=None``). It takes no cost and no settings. After its
first W units it fits nano-graphrag's yield model and forecasts the next unit's added (hypervolume) credit; a unit is
flat when the upper bound of that forecast is at or below gamma, the adaptive gamma = max(one-result resolution, 0.1 x
median of the recent productive credits), recomputed after every unit; it stops after a streak of flat forecasts in a
row. With ``items=None`` no item count ends it."""
from yield_control import ADAPTIVE_CONTROL, AccumulationControl, AccumulationYieldController

# The head's own tuning of the adaptive control (owner, 2026-11-22: the window and the streak are tuned parameters; tune
# them to the cost:benefit seen in real runs). Same estimator, same adaptive threshold; only the first fit and the streak
# differ (``HEAD_CONTROL`` below).
# Why: a unit of the head is a whole literature round (the round already looks until its own estimator stops it), and
# the head's own choice is the focus of the next round. Window 2: the head makes two rounds, each with its own focus,
# before the first fit. Streak 1: the head stops after the first round whose forecast is flat. A starting value of
# 2026-11-30 with no head history behind it (in the first two real runs, ``runs/a108_head_20261129_a`` and ``_b``, the
# strategy never returned, so the head made one unit); tune it from the head histories of later runs.
HEAD_CONTROL = AccumulationControl(ADAPTIVE_CONTROL.threshold, ADAPTIVE_CONTROL.gamma, ADAPTIVE_CONTROL.rho,
                                   streak_length=1, window_size=2, subsample_size=2, alpha=ADAPTIVE_CONTROL.alpha)


def yield_controller(initial_credit, settings, parent_input):
    return AccumulationYieldController('sample_context_evidence', initial_credit, HEAD_CONTROL, items=None)
