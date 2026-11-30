"""The commission: what this episode sends its one child, the literature investigation. Code builds all of it: the
organism's taxon id, the focus kinds the task chose (``arguments['focus_kinds']``), the one literature task with its
credit unit (set here, 1.0, and passed down the chain unchanged), no question-context records, the persisted row states
of the expectation sheet this episode holds, the scope and the records. The objective is one fixed sentence: no
model-written text reaches the child.

Nothing is checked against the child: a selection the child does not declare, an assignment its form does not admit or
a record this episode does not hold fails the run where the child is built (rule 1).

Selection (rule 5): the persisted row states (the next commission starts from them); credit and finding are always
returned.

Records (decision T5): the commission names every record this episode holds (its passed records and what it was
returned)."""
from episode_runtime import ChildMessage

SHEET_STATE_REFS = 'sheet_state_refs'
OBJECTIVE = ('Find what published papers state about the genome of the commissioned organism, for the kinds of '
             'expectation in focus.')
LITERATURE_TASK = {'version': 'literature_local_task', 'evidence_axis': 'A108', 'kind': 'verified_source_leads',
                   'credit_unit': 1.0}
TASK_KEY = LITERATURE_TASK['evidence_axis'] + ':' + LITERATURE_TASK['kind']


def msg_to_child(slot, arguments, summary):
    if slot != 'literature':
        raise LookupError('no_such_child_slot:' + slot)
    assignment = {'version': 'literature_assignment', 'question_context_refs': [],
                  'literature_task': dict(LITERATURE_TASK), 'taxon_id': summary['taxon_id'],
                  'focus_kinds': list(arguments['focus_kinds']),
                  SHEET_STATE_REFS: list(summary['sheet_state_refs']), 'scope': summary['scope'],
                  'received_record_refs': list(summary['held_record_refs'])}
    return ChildMessage(objective=OBJECTIVE, message={'objective': OBJECTIVE, 'task_key': TASK_KEY},
                        assignment=assignment, selection=(SHEET_STATE_REFS,))
