"""Continuation: the one task, ``verified_source_leads``, accumulates: its credit is the gain of the expectation sheet
(``credit.py``), without limit. Its controller is ``AccumulationYieldController`` with ``items=None`` (no input list),
nano-graphrag's estimator controller, and it has no cost: after the first W units it fits nano-graphrag's yield model
and forecasts the next unit's added (hypervolume) credit; a unit is flat when the upper bound of that forecast is at or
below gamma; it stops after a streak of flat forecasts in a row.

The round's own tuning (owner, 2026-11-22: the window and the streak are tuned parameters; tune them to the
cost:benefit seen in real runs): ``LITERATURE_CONTROL`` below. A unit is one search strategy. In the run
``runs/a108_head_20261130_c`` (taxon 12059) the round's three strategies added 9.13 (75 minutes), 0.61 (35 minutes) and
0.62 (28 minutes), and under the adaptive threshold (a tenth of the recent productive credits) the round's estimator had
not stopped it: a strategy that adds about what the one before added is never flat against a threshold that follows
the gains down. The threshold is therefore fixed: gamma 1.0, one credit, which is what the first measured statement
about the organism itself adds to a row. Window 2 and streak 1: the round makes two strategies before the first fit and
stops after the first flat forecast. Replayed on that recorded history (a direct check,
``runs/a108_replay_literature_a``) the round stops after its second strategy, at credit 9.74; every fixed gamma from
0.25 to 2.0 gives the same stop on that history, so the value 1.0 is a starting value to be tuned from later runs. The
search and the page below keep ``ADAPTIVE_CONTROL``."""
from yield_control import ADAPTIVE_CONTROL, FIXED_CONTROL, AccumulationControl, AccumulationYieldController

LITERATURE_CONTROL = AccumulationControl(FIXED_CONTROL.threshold, 1.0, ADAPTIVE_CONTROL.rho,
                                         streak_length=1, window_size=2, subsample_size=2, alpha=ADAPTIVE_CONTROL.alpha)


def yield_controller(initial_credit, settings, parent_input):
    return AccumulationYieldController('literature', initial_credit, LITERATURE_CONTROL, items=None)
