"""Continuation from the commissioned task, carried from the old ``yield_estimator.py``
(``yield_controller`` -> ``_private_yield_controller``; README 7b).

``verified_source_leads`` accumulates (old ``AccumulationYieldController``): one credit unit per verified source,
without limit, under ``AccumulationYieldController`` (nano-graphrag's ``EstimatorController``) with
``ADAPTIVE_CONTROL`` and ``items=None``. It takes no cost. After the control's ``window_size`` units attempted and
``subsample_size`` observed it fits
nano-graphrag's yield model; a unit is flat when the upper bound of the expected next marginal (hypervolume) credit
is at or below gamma, the adaptive gamma = max(one-result resolution, 0.1 x the median of the recent productive
credits); it stops after the control's ``streak_length`` flat units in a row. With ``items=None`` it counts no input
list (the hits are known only
once the search ran), so no item limit stops it. It is the only task this episode takes, so there is no other
controller."""
from yield_control import ADAPTIVE_CONTROL, AccumulationYieldController


def yield_controller(initial_credit, settings, parent_input):
    return AccumulationYieldController('source_relevance_assessment', initial_credit, ADAPTIVE_CONTROL, items=None)
