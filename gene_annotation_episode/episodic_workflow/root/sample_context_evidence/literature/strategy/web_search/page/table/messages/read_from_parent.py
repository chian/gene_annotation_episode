"""What the commissioner gives: the source, the representation, the byte window (offset, limit) that holds the table and
the organism the arm is commissioned on (its NCBI taxon id; not a kind: the page has not read the table, and the leaf
names the kinds it states). The table's text is not passed: it is read from the artifact of the
commissioned representation, which is passed in custody. This is the only place the assignment is read."""
from method_loop import ChoiceField, Field, RecordForm

from gene_annotation_episode.episodic_workflow.episode_support.literature.forms.experimental_activity_evidence.literature_leaf_extraction import (
    ARTIFACT_FIELD)

REPRESENTATIONS = tuple(ARTIFACT_FIELD)
ASSIGNMENT_FORM = RecordForm({
    'source_ref': Field('text', 'The source the table is taken from'),
    'passed_refs': Field('record_refs', 'The source and the artifact of its text, passed in custody'),
    'representation': ChoiceField('text', 'The representation of the source the window is taken from, the one the page '
                                  'commissioned: its artifact is the one read', REPRESENTATIONS),
    'offset': Field('integer', 'The byte offset of the window that holds the table (0 or more)'),
    'limit': Field('integer', 'The length of the window in bytes (1 or more)'),
    'taxon_id': Field('integer', 'The NCBI taxon id of the organism the arm is commissioned on: the table is read for '
                      'what it states about the genome of that organism'),
})


def read_from_parent(assignment, message):
    return {'source_ref': assignment['source_ref'], 'representation': assignment['representation'],
            'offset': assignment['offset'], 'limit': assignment['limit'],
            'taxon_id': assignment['taxon_id']}
