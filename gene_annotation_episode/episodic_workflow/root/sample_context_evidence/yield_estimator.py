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
# Why: a unit of the head is a whole literature round (the round already looks until its own estimator stops it). The
# values are those of the literature head this chain was copied from, tuned there on the recorded head history of two
# real runs (a round took about 1.7 hours and about 300 model calls): that head earned in its first round and nothing in
# the 1.7 hours of its second, and with the shared declaration's window and streak it could not stop before about 11
# units. Replayed on that recorded history these settings stop it
# at its 4th unit, straight after the round that earned nothing; when every unit is a round, that is 3 rounds after the
# last gain at the most.
HEAD_CONTROL = AccumulationControl(ADAPTIVE_CONTROL.threshold, ADAPTIVE_CONTROL.gamma, ADAPTIVE_CONTROL.rho,
                                   streak_length=2, window_size=3, subsample_size=3, alpha=ADAPTIVE_CONTROL.alpha)


def yield_controller(initial_credit, settings, parent_input):
    return AccumulationYieldController('sample_context_evidence', initial_credit, HEAD_CONTROL, items=None)
