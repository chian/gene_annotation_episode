"""Continuation from the commissioned task, carried from the old ``yield_estimator.py`` (README 7b).

``verified_source_leads`` accumulates (old ``YieldController``, kind ``accumulation``): one credit unit per verified
source, without limit. Its controller is ``AccumulationYieldController`` with ``ADAPTIVE_CONTROL`` and ``items=None``
(nano-graphrag's ``EstimatorController``) and has no cost: after the control's ``window_size`` units attempted and
``subsample_size`` observed it fits
nano-graphrag's yield model; a unit is flat when the upper bound of the expected next marginal (hypervolume) credit is
at or below gamma (adaptive: gamma = max(one-result resolution, 0.1 x median of recent productive credits)); it stops
after the control's ``streak_length`` flat units in a row (with ``items=None`` the searches handed out do not stop it). The finite ``source_answer``
tasks and their completion controller are no longer accepted and are removed."""
from yield_control import ADAPTIVE_CONTROL, AccumulationYieldController


def yield_controller(initial_credit, settings, parent_input):
    return AccumulationYieldController('evidence_search_strategy_improvement', initial_credit, ADAPTIVE_CONTROL,
                                       items=None)
