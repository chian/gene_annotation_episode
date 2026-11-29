"""Continuation: ``verified_source_leads`` accumulates (old ``AccumulationYieldController``): one credit unit per verified
source, at no cost. Its controller is ``AccumulationYieldController`` with ``FIXED_CONTROL`` (nano-graphrag's
``EstimatorController`` port): after the control's ``window_size`` units attempted and ``subsample_size`` observed it fits
nano-graphrag's yield model; a unit
is flat when the upper bound of the expected next marginal (hypervolume) credit is at or below gamma 0.06; it stops after
the control's ``streak_length`` flat units in a row. The owner's one more stopping condition: when no item remains on the leaf's input list, stop. The list
is the commissioned windows (``read_from_parent``'s ``spans``) and each extraction consumes one, so ``items`` is the number
of windows to do."""
from yield_control import AccumulationYieldController, FIXED_CONTROL


def yield_controller(initial_credit, settings, parent_input):
    return AccumulationYieldController('source_coverage_improvement', initial_credit, FIXED_CONTROL,
                                       items=len(parent_input['spans']))
