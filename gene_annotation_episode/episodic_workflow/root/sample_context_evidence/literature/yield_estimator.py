"""Continuation: the one task, ``verified_source_leads``, accumulates: its credit is the gain of the expectation sheet
(``credit.py``), without limit. Its controller is ``AccumulationYieldController`` with ``items=None`` (no input list),
nano-graphrag's estimator controller, and it has no cost: after the first W units it fits nano-graphrag's yield model
and forecasts the next unit's added (hypervolume) credit; a unit is flat when the upper bound of that forecast is at or
below the adaptive gamma, max(one-result resolution, 0.1 x the median of the recent productive credits); it stops after
a streak of flat forecasts in a row.

The round's own tuning of the adaptive control (owner, 2026-11-22: the window and the streak are tuned parameters; tune
them to the cost:benefit seen in real runs): its own window, minimum observed units and streak
(``LITERATURE_CONTROL`` below). Same estimator and threshold as ``ADAPTIVE_CONTROL``. A unit is one search strategy
(about 50 minutes in the run ``runs/a108_head_20261129_b`` under the strategy's own control). Window 2 and streak 1: the
round makes two units before the first fit and stops after the first flat forecast. A starting value of 2026-11-30 with
no round history behind it (in the first two real runs the strategy never returned); tune it from the round histories of
later runs. The search and the page below keep ``ADAPTIVE_CONTROL``."""
from yield_control import ADAPTIVE_CONTROL, AccumulationControl, AccumulationYieldController

LITERATURE_CONTROL = AccumulationControl(ADAPTIVE_CONTROL.threshold, ADAPTIVE_CONTROL.gamma, ADAPTIVE_CONTROL.rho,
                                         streak_length=1, window_size=2, subsample_size=2, alpha=ADAPTIVE_CONTROL.alpha)


def yield_controller(initial_credit, settings, parent_input):
    return AccumulationYieldController('literature', initial_credit, LITERATURE_CONTROL, items=None)
