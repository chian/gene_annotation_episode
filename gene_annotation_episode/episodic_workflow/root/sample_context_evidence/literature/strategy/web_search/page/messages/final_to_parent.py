"""The return (the page updates the expectation sheet and the levels above only
receive controlled results). Always returned: the Episode's credit (the system hands it in ``completion``) and the
finding: one controlled record per row of the expectation sheet of the commissioned organism as it stands after this page
(``organism_expectation_sheet.finding``), as numbers, counts and vocabulary values. Selectable: ``sheet_state_refs`` (the
persisted row states, the whole sheet as it stands after this page, or, when the page ran no update, the states it was
given). The leaf records and the statements stay in this episode; no model-written text is returned."""
from method_loop import RecordForm

from gene_annotation_episode.episodic_workflow.episode_support.literature.grading.organism_expectation_sheet import (
    SHEET_STATE_REFS, sheet_return_fields)

RETURN_FORM = RecordForm(sheet_return_fields())


def final_to_parent(summary, completion, selection):
    result = {'credit': completion['credit'], 'finding': summary['finding']}
    if SHEET_STATE_REFS in selection:
        result[SHEET_STATE_REFS] = summary['sheet_state_refs']
    return result
