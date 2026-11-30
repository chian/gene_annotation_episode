"""The return. Always returned: the Episode's credit (the system hands it in ``completion``) and the finding: one
controlled record per row of the expectation sheet of the commissioned organism as it stands
(``organism_expectation_sheet.finding`` of the row states this episode holds), as numbers, counts and vocabulary values.
Selectable: ``sheet_state_refs`` (the persisted row states of the latest commission's return, or the states this episode
was given when it commissioned none), which the commissioner passes back on a later commission. No model-written text
is returned."""
from method_loop import RecordForm

from gene_annotation_episode.episodic_workflow.episode_support.literature.grading.organism_expectation_sheet import (
    SHEET_STATE_REFS, sheet_return_fields)

RETURN_FORM = RecordForm(sheet_return_fields())


def final_to_parent(summary, completion, selection):
    result = {'credit': completion['credit'], 'finding': summary['finding']}
    if SHEET_STATE_REFS in selection:
        result[SHEET_STATE_REFS] = list(summary['sheet_state_refs'])
    return result
