"""What this episode takes from its strategy child's admitted return (``strategy/messages/final_to_parent.py``): its
credit, the rows of its finding (one controlled record per row of the expectation sheet as it stands after the
strategy), the references of
the persisted row states and the article sources its pages examined (both always selected by
``msg_to_child``; the articles are passed to each later strategy run). Nothing else of the child's work reaches this
episode. The state records are held
through the ``returned`` receipts and are handed to the next run in custody."""
from gene_annotation_episode.episodic_workflow.episode_support.literature.forms.experimental_activity_evidence.literature_finding_forms import (
    EXAMINED)
from gene_annotation_episode.episodic_workflow.episode_support.literature.grading.organism_expectation_sheet import (
    SHEET_STATE_REFS)


def read_from_child(slot, result, summary, records):
    return {'slot': slot, 'credit': result['credit'], 'rows': result['finding']['rows'],
            'sheet_state_refs': list(result[SHEET_STATE_REFS]),
            'examined_article_refs': list(result[EXAMINED])}
