"""Continuation: the head's credit is the gain of the expectation sheet (``credit.py``) and accumulates without a
declared limit, so its controller is the accumulation
controller, a port of nano-graphrag's EstimatorController, with the head's own threshold, window and
streak (``HEAD_CONTROL`` below) and no list of items (``items=None``). It takes no cost and no settings. After its
first W units it fits nano-graphrag's yield model and forecasts the next unit's added (hypervolume) credit; a unit is
flat when the upper bound of that forecast is at or below gamma; it stops after a streak of flat forecasts in a
row. With ``items=None`` no item count ends it."""
from yield_control import ADAPTIVE_CONTROL, FIXED_CONTROL, AccumulationControl, AccumulationYieldController

# The head's own tuning (owner, 2026-11-22: the window and the streak are tuned parameters; tune them to the
# cost:benefit seen in real runs).
# Why: a unit of the head is a whole literature round (the round already looks until its own estimator stops it), and
# the head's own choice is the focus of the next round. Window 2: the head makes two rounds, each with its own focus,
# before the first fit. Streak 1: the head stops after the first round whose forecast is flat. The stop statistic is
# the upper bound of the share of the expected total that the next unit is expected to add, and gamma is a share on
# that scale: fixed at 0.25 (the head stops when one more round is expected to add at most 25 percent of the expected
# total), as the literature round's is and for the reason written there. Starting values of 2026-11-30 with no head
# history behind them (in the first six real runs, ``runs/a108_head_20261129_a``, ``_b`` and
# ``runs/a108_head_20261130_c`` to ``_f``, the head made one unit at the most: in ``_e`` and ``_f`` its first round
# returned credit 9.53 and 10.0 and its second had not returned); tune them from the head histories of later runs.
HEAD_CONTROL = AccumulationControl(FIXED_CONTROL.threshold, 0.25, ADAPTIVE_CONTROL.rho,
                                   streak_length=1, window_size=2, subsample_size=2, alpha=ADAPTIVE_CONTROL.alpha)


def yield_controller(initial_credit, settings, parent_input):
    return AccumulationYieldController('sample_context_evidence', initial_credit, HEAD_CONTROL, items=None)
