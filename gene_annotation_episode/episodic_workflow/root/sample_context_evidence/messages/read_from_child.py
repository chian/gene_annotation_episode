"""What this episode takes from its literature child's admitted return (``literature/messages/final_to_parent.py``): the
references of the persisted row states (always selected by ``msg_to_child``): the whole expectation sheet as it stands
after the commission. The state records are held through the ``returned`` receipts; ``internal_summary`` reads the
finding and the credit after the commission from them, and they are handed to the next commission in custody. Nothing
else of the child's work reaches this episode."""
from gene_annotation_episode.episodic_workflow.episode_support.literature.grading.organism_expectation_sheet import (
    SHEET_STATE_REFS)


def read_from_child(slot, result, summary, records):
    return {'slot': slot, 'sheet_state_refs': list(result[SHEET_STATE_REFS])}
