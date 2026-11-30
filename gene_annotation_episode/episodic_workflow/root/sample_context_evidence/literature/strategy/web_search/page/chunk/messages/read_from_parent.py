"""What the commissioner gives: the chunk (the source, the byte offset and the length of the window of its text) and
the organism the arm is commissioned on (its NCBI taxon id). The page has not read the text, so it
names no kind: the leaf names the kinds the chunk states, from the fixed list. The chunk's text
is not passed: it is read from the artifact of the source's representation the page commissioned (``representation``), which
is passed in custody. This is the only place the assignment is read."""
from method_loop import ChoiceField, Field, RecordForm

REPRESENTATIONS = ('text', 'original', 'stdout', 'stderr')   # the page's own vocabulary (page/messages/read_from_parent.py)
ASSIGNMENT_FORM = RecordForm({
    'source_ref': Field('text', 'The source the chunk is taken from'),
    'passed_refs': Field('record_refs', 'The source and the artifact of its text, passed in custody'),
    'representation': ChoiceField('text', 'The representation of the source the window is taken from, the one the page '
                                  'commissioned: its artifact is the one read', REPRESENTATIONS),
    'offset': Field('integer', 'The byte offset of the chunk in that representation (0 or more)'),
    'limit': Field('integer', 'The length of the chunk in bytes (1 or more)'),
    'taxon_id': Field('integer', 'The NCBI taxon id of the organism the arm is commissioned on: the chunk is read for '
                      'what it states about the genome of that organism'),
})


def read_from_parent(assignment, message):
    return {'source_ref': assignment['source_ref'], 'representation': assignment['representation'],
            'offset': assignment['offset'], 'limit': assignment['limit'],
            'taxon_id': assignment['taxon_id']}
