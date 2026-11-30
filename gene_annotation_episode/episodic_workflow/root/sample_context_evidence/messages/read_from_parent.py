"""What the commissioner gives: the organism the head is commissioned on (its NCBI taxon id), the Store scope of the
commission, the records passed in custody and, when the commissioner holds the sheet this head returned on an earlier
commission, the persisted row states of that sheet. This is the only place the assignment is read."""
from method_loop import Field, RecordForm

ASSIGNMENT_FORM = RecordForm({
    'taxon_id': Field('integer', 'The NCBI taxon id of the candidate organism this commission is about'),
    'scope': Field('record', 'The Store scope of the commission'),
    'received_record_refs': Field('record_refs', 'The records the commissioner passes into custody (the records of '
                                  "the scope's subjects); may be empty"),
    'sheet_state_refs': Field('record_refs', 'The persisted row states of the expectation sheet this head returned on '
                              'an earlier commission (one record per row, the whole sheet), passed back; absent for '
                              'the first commission on an organism', required=False),
})


def read_from_parent(assignment, message):
    """The parent input: the organism's taxon id, the scope, the passed records and the row states passed back."""
    return {'taxon_id': assignment['taxon_id'], 'scope': assignment['scope'],
            'received_record_refs': assignment['received_record_refs'],
            'sheet_state_refs': list(assignment['sheet_state_refs']) if 'sheet_state_refs' in assignment else []}
