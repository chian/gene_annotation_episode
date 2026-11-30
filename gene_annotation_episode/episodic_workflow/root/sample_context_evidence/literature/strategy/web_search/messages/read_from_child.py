"""What this episode takes from its page child's admitted return (``page/messages/final_to_parent.py``): its credit, the
rows of its finding (one controlled record per row of the expectation sheet as it stands after the page) and the
references of the persisted row states (always selected by ``msg_to_child``). Nothing else of the child's work reaches
this episode; the state records are held through the ``returned`` receipts and are handed to the next page in
custody."""
from gene_annotation_episode.episodic_workflow.episode_support.literature.grading.organism_expectation_sheet import (
    SHEET_STATE_REFS)


def read_from_child(slot, result, summary, records):
    return {'slot': slot, 'credit': result['credit'], 'rows': result['finding']['rows'],
            'sheet_state_refs': list(result[SHEET_STATE_REFS])}
