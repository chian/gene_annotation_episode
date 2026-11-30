"""Continuation: the one task, ``verified_source_leads``, accumulates: its credit is the gain of the expectation sheet
(``credit.py``), without limit. Its ``AccumulationYieldController`` (nano-graphrag's EstimatorController port,
``STRATEGY_CONTROL`` below, ``items=None``) has no cost: after the control's ``window_size`` units attempted and
``subsample_size`` observed it fits
nano-graphrag's yield model; a unit is flat when the upper bound of the expected next marginal (hypervolume) credit is
at or below gamma, the adaptive gamma = max(one-result resolution, 0.1 x median of recent productive credits); it stops
after the control's ``streak_length`` flat units in a row. With ``items=None`` no item count stops it."""
from yield_control import ADAPTIVE_CONTROL, AccumulationControl, AccumulationYieldController

# The strategy's own tuning of the adaptive control (the window and the streak are tuned parameters; tuned to the
# cost:benefit seen in a real run). Its units alternate: a search written (which earns nothing) and that search run
# (about 13 minutes, the papers it opens read). In the run ``runs/a108_head_20261129_b`` (taxon 12059) the strategy made
# 14 searches in 3.5 hours with ``ADAPTIVE_CONTROL`` (streak 4, window 8, subsample 4) and its estimator had not stopped
# it; the searches added 4.83, 1.34, 0.21, 2.15, 0.06, 0.69, 1.04, 0.07, 2.30, 0, 0.04, 0.26, 0.82 and 0.60. Replayed
# on that recorded history (a direct check, ``runs/a108_replay_strategy_c``), streak 1 with window 2 and subsample 2
# stops the strategy after its third search (52 minutes, credit 6.37); the head and the literature round above then
# choose where the next strategy looks. Streak 2 with window 2 stops it after the twelfth search (2 hours 58 minutes).
STRATEGY_CONTROL = AccumulationControl(ADAPTIVE_CONTROL.threshold, ADAPTIVE_CONTROL.gamma, ADAPTIVE_CONTROL.rho,
                                       streak_length=1, window_size=2, subsample_size=2, alpha=ADAPTIVE_CONTROL.alpha)


def yield_controller(initial_credit, settings, parent_input):
    return AccumulationYieldController('strategy', initial_credit, STRATEGY_CONTROL, items=None)
