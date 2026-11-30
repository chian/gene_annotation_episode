"""Continuation: the one task, ``verified_source_leads``, accumulates: its credit is the gain of the expectation sheet
(``credit.py``), without limit. Its ``AccumulationYieldController`` (nano-graphrag's EstimatorController port,
``STRATEGY_CONTROL`` below, ``items=None``) has no cost: after the control's ``window_size`` units attempted and
``subsample_size`` observed it fits
nano-graphrag's yield model; a unit is flat when the upper bound of the expected next marginal (hypervolume) credit is
at or below gamma; it stops
after the control's ``streak_length`` flat units in a row. With ``items=None`` no item count stops it."""
from yield_control import ADAPTIVE_CONTROL, FIXED_CONTROL, AccumulationControl, AccumulationYieldController

# The strategy's own tuning (the threshold, the window and the streak are tuned parameters; tuned to the cost:benefit
# seen in real runs). Its units alternate: a search written (which earns nothing) and that search run (13 to 25 minutes,
# the papers it opens read).
# The stop statistic is the upper bound of the share of the expected total that the next unit is expected to add, and
# gamma is a share on that scale (``FIXED_CONTROL`` uses 0.06). With the adaptive threshold (a tenth of the recent
# productive credits) the strategy did not stop in the runs ``runs/a108_head_20261129_b`` (14 searches, 3.5 hours; the
# searches added 4.83, 1.34, 0.21, 2.15, 0.06, 0.69, 1.04, 0.07, 2.30, 0, 0.04, 0.26, 0.82, 0.60) and
# ``runs/a108_head_20261130_d`` (7 searches, 3 hours; 4.74, 0.26, 2.81, 0.48, 2.74, 0.02, 0.87): the statistic falls
# slowly (0.17, 0.14, 0.11, 0.10, 0.09, 0.07 in the first; 0.17, 0.17, 0.11, 0.11, 0.08 in the second) and the adaptive
# threshold falls with the gains. The threshold is therefore fixed: the strategy stops when one more unit is expected
# to add at most that share of the expected total. At 0.15 the four strategies of the run
# ``runs/a108_head_20261130_e`` made 4, 6, 5 and more than 3 searches (18 searches in 4.4 hours, the head still in its
# second round). The owner, 2026-11-30: stop sooner, as the experimental activity evidence arm was shortened for the
# initial testing. The window is already the shortest that fits (2 units; with 1 unit the fixed threshold stops no
# sooner on those histories). The threshold is 0.25: replayed on that run's recorded histories (a direct check,
# ``runs/a108_replay_fixed_e_strategy``) the four strategies stop after 2, 4, 2 and 3 searches. The literature round
# and the head above then choose where the next strategy looks.
STRATEGY_CONTROL = AccumulationControl(FIXED_CONTROL.threshold, 0.25, ADAPTIVE_CONTROL.rho,
                                       streak_length=1, window_size=2, subsample_size=2, alpha=ADAPTIVE_CONTROL.alpha)


def yield_controller(initial_credit, settings, parent_input):
    return AccumulationYieldController('strategy', initial_credit, STRATEGY_CONTROL, items=None)
