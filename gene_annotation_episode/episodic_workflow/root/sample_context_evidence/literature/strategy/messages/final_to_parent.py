"""The return (the levels above the page only receive and pass up controlled
results). Always returned: the Episode's credit (the system hands it in ``completion``) and the finding: one controlled
record per row of the expectation sheet of the commissioned organism as it stands after the latest web-search return
(``organism_expectation_sheet.finding`` of the row states this episode holds), as numbers, counts and vocabulary values.
Selectable: ``sheet_state_refs`` (the persisted row states of the latest return, or the states this episode was given
when it commissioned none) and ``examined_article_refs`` (the article sources the pages of its web searches examined, so
its parent passes them to its later strategy runs). No model-written text is returned."""
from method_loop import RecordForm

from gene_annotation_episode.episodic_workflow.episode_support.literature.forms.experimental_activity_evidence.literature_finding_forms import (
    EXAMINED, examined_field)
from gene_annotation_episode.episodic_workflow.episode_support.literature.grading.organism_expectation_sheet import (
    SHEET_STATE_REFS, sheet_return_fields)

RETURN_FORM = RecordForm({**sheet_return_fields(), EXAMINED: examined_field()})


def final_to_parent(summary, completion, selection):
    result = {'credit': completion['credit'], 'finding': summary['finding']}
    if SHEET_STATE_REFS in selection:
        result[SHEET_STATE_REFS] = list(summary['sheet_state_refs'])
    if EXAMINED in selection:
        result[EXAMINED] = list(summary['examined_article_refs'])
    return result
