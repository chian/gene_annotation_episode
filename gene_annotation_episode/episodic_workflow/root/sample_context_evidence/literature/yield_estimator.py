"""Continuation: the one task, ``verified_source_leads``, accumulates: its credit is the gain of the expectation sheet
(``credit.py``), without limit. Its controller is ``AccumulationYieldController`` with ``items=None`` (no input list),
nano-graphrag's estimator controller, and it has no cost: after the first W units it fits nano-graphrag's yield model
and forecasts the next unit's added (hypervolume) credit; a unit is flat when the upper bound of that forecast is at or
below gamma; it stops after a streak of flat forecasts in a row.

The round's own tuning (owner, 2026-11-22: the window and the streak are tuned parameters; tune them to the
cost:benefit seen in real runs): ``LITERATURE_CONTROL`` below. A unit is one search strategy. The stop statistic is the
upper bound of the share of the expected total that the next unit is expected to add, and gamma is a share on that
scale. In the run ``runs/a108_head_20261130_c`` (taxon 12059) the round's three strategies added 9.13 (75 minutes),
0.61 (35 minutes) and 0.62 (28 minutes); the statistic was 0.093 after the second and 0.088 after the third, and under
the adaptive threshold (a tenth of the recent productive credits) the round's estimator had not stopped it. The
threshold is therefore fixed: the round stops when one more strategy is expected to add at most that share of the
expected total. Window 2 and streak 1: the round makes two strategies before the first fit and stops after the
first flat forecast. The statistic is a share of the round's own expected total, so a round that earns little holds
a high statistic for long: at 0.15 the second round of the run ``runs/a108_head_20261130_f`` did not stop in seven
strategies (they added 1.67, 0.43, 0.84, 0.23, 1.19, 0.09 and 0.05; the statistic went 0.323, 0.254, 0.24, 0.187,
0.184, 0.182), while its first round (7.45 and 2.55; statistic 0.091) stopped after two. The threshold is 0.25:
replayed on those two recorded histories (a direct check, ``runs/a108_replay_fixed_f_literature_d``) the first round
stops after its second strategy and the second after its fourth. The search and the page below keep
``ADAPTIVE_CONTROL``."""
from yield_control import ADAPTIVE_CONTROL, FIXED_CONTROL, AccumulationControl, AccumulationYieldController

LITERATURE_CONTROL = AccumulationControl(FIXED_CONTROL.threshold, 0.25, ADAPTIVE_CONTROL.rho,
                                         streak_length=1, window_size=2, subsample_size=2, alpha=ADAPTIVE_CONTROL.alpha)


def yield_controller(initial_credit, settings, parent_input):
    return AccumulationYieldController('literature', initial_credit, LITERATURE_CONTROL, items=None)
