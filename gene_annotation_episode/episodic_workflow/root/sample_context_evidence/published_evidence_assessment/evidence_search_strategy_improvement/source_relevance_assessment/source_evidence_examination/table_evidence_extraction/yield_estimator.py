"""Continuation from the commissioned task: ``verified_source_leads`` accumulates (``AccumulationYieldController`` with
``ADAPTIVE_CONTROL``, nano-graphrag's EstimatorController): one credit unit per verified source, and no cost. After the control's
``window_size`` units attempted and ``subsample_size`` observed it fits nano-graphrag's yield model; a unit is flat when the
upper bound of the expected
next marginal (hypervolume) credit is at or below gamma, the adaptive gamma = max(one-result resolution, 0.1 x median of
recent productive credits). It stops after the control's ``streak_length`` flat units in a row. The input list bounds it: the one commissioned table
region is consumed by its extraction, so the episode stops when no item remains."""
from yield_control import ADAPTIVE_CONTROL, AccumulationYieldController


def yield_controller(initial_credit, settings, parent_input):
    return AccumulationYieldController('table_evidence_extraction', initial_credit, ADAPTIVE_CONTROL,
                                       items=len(parent_input['spans']))
