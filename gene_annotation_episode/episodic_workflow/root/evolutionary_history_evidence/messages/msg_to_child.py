"""The commission of each child: its objective, its message, the assignment its own form requires, every record this
episode names for it and the selectable return fields this commission wants.

Carried from the old ``to_child_*.py`` (``assemble_request``, ``prepare_parent_request``, ``prepare_request``,
``required_return_sources``) and the old ``from_parent.prepare_assignment`` / ``prepare_invocation``. What an old
assembler did that was a check of a commission is not carried (rule 1: a wrong commission fails): the child role is
allowed (``allowed_child_roles``), the closed-commission replay and its identity checks, the monitor assignment
against the monitor contract (``prepare_request``), the HPC-launch handoff field requirement, the initial report
against the interpretation schema, the revision preparation against the journal (``_validate_origin``), and the
refusal of a proposed annotation that differs from the inherited one (this episode copies its own). The runner's
machinery (``EpisodeGoal``, ``EpisodeRequest``, ``Episode.identity``, ``receipts.bind``, the knowledge inheritance,
the ``inprocess_completion_order``, the ``scientific_invocation_ref`` of the message) is the system's now.

The commission of the two children the model is offered (the own slot and ``hpc``) is filled here: ``task.py`` names
only the slot, and the sender's model fills ``objective``, ``purpose``, ``scope``, ``initial_report`` (optional),
``assignment`` and ``return_fields`` in the form of ``commission_schema``, with the check of the filled form and
the validity fix. The slots ``launch`` and ``results`` carry the old assemblers with
the child's own assignment in ``assignment`` as the old ``episode_assignment`` (their old yield/handoff units ride
in it). The ``monitor`` slot is commissioned on a job this episode holds (``_monitor``): its ``ChildCall`` arguments
are ``handoff_ref`` (the held handoff row of the job), ``requested_fields``, ``information_unit`` and
``return_fields``."""
from episode_runtime import ChildMessage
from method_loop import episode_model

from gene_annotation_episode.episodic_workflow.episode_support.forms.boundary_validation import ModelOutputError
from gene_annotation_episode.episodic_workflow.episode_support.model_exchange.strict_output import (
    decode_strict_output, strict_output_schema)
from gene_annotation_episode.episodic_workflow.episode_support.model_exchange.validity_fix import (
    FIX_INSTRUCTIONS, form_problems)
from gene_annotation_episode.episodic_workflow.episode_support.records.evolutionary_history_evidence.construction_records import (
    REVISION_ORIGIN_VERSION, SELECTION_VERSION)
from gene_annotation_episode.episodic_workflow.episode_support.records.evolutionary_history_evidence.domain import obj

from ..task import (
    _TEXT, _THOUGHT_REF, _TOOL_SELECTOR, CHILD_PURPOSE, OFFERED_CHILDREN, TRANSPORT, _ref_schema)

OWN = 'evolutionary_history_evidence'
# What a head asks of a child of its own kind: the records its interpretations committed.
RECORD_SOURCE = 'committed_record_refs'
USE = 'message_to_child'
# The return fields (selectable fields of each child's own return form) the sender's model may select.
RETURN_FIELDS = {
    'evolutionary_history_evidence': ('committed_record_refs',),
    'hpc': ('hpc_credit', 'hpc_model_ref', 'hpc_accepted_obligations', 'hpc_result_refs')}
_EVIDENCE_AXIS = _ref_schema('evidence_axis', 'A')
_EVIDENCE_AXIS['properties']['option_id'] = {'const': 'A104'}
_TOOL_INFO = obj({**_TOOL_SELECTOR['properties'], 'description': _TEXT, 'instructions': _TEXT})
_CANONICAL_SELECTION = obj({'version': {'const': SELECTION_VERSION}, 'evidence_axis': _EVIDENCE_AXIS,
                            'thought_pattern': _THOUGHT_REF,
                            'child_tool_info': {'type': 'array', 'items': _TOOL_INFO, 'uniqueItems': True}})
_REVISION_ORIGIN = obj({'version': {'const': REVISION_ORIGIN_VERSION},
                        'parent_invocation_ref': {'type': 'string', 'pattern': '^scientific_invocation_[a-f0-9]{24}$'},
                        'preparation_operation_ref': {'type': 'string', 'pattern': '^operation_[a-f0-9]{24}$'}})
_OWN_ASSIGNMENT = obj({'selection': _CANONICAL_SELECTION, 'evidence_refs': {'type': 'array', 'items': _TEXT},
                       'constraints': {'type': 'object'}, 'context': {'type': 'object'},
                       'revision_origin': _REVISION_ORIGIN},
                      required=['selection', 'evidence_refs', 'constraints', 'context'])
_HPC_ASSIGNMENT = obj({'commission_id': _TEXT, 'commission_source_ref': {'type': 'array', 'items': _TEXT},
                       'tool_request': obj({'name': _TEXT, 'resources': {'enum': ['api', 'local', 'hpc']},
                                            'arguments_json': _TEXT, 'result_reader': _TEXT, 'objective': _TEXT}),
                       'input_refs': {'type': 'array', 'items': _TEXT}}, required=['input_refs'])
CHILD_ASSIGNMENTS = {'evolutionary_history_evidence': _OWN_ASSIGNMENT, 'hpc': _HPC_ASSIGNMENT}


def commission_schema(slot):
    properties = {'objective': {'type': 'string', 'minLength': 1, 'description': 'The child episode objective.'},
                  'purpose': {'type': 'string', 'minLength': 1,
                              'description': 'What the child result is for, for the child.'},
                  'scope': {'type': 'object', 'description': 'A Store scope within this scope.'},
                  'initial_report': {'type': 'object', 'description': 'Values for the child to start from.'},
                  'assignment': CHILD_ASSIGNMENTS[slot],
                  'return_fields': {'type': 'array', 'items': {'enum': list(RETURN_FIELDS[slot])},
                                    'description': 'The selectable result fields wanted from the child.'}}
    return obj(properties, required=[name for name in properties if name != 'initial_report'])


def _context(slot, summary):
    selection = summary['selection']
    return {'child': slot, 'goal': summary['goal'], 'scope': summary['scope'], 'purpose': summary['purpose'],
            'initial_report': summary['initial_report'], 'evidence_task': summary['evidence_task'],
            'selection': {**selection, 'child_tool_info': [
                {key: row[key] for key in ('name', 'description', 'resources')}
                for row in selection['child_tool_info']]},
            'assignment': {name: summary[name] for name in
                           ('proposed_annotation_ref', 'evidence_refs', 'constraints', 'context',
                            'revision_origin')},
            'working_state': summary['working_state'], 'visible_record_refs': summary['visible_record_refs'],
            'units': summary['unit_index'], 'last_local_outcome': summary['last_outcome'],
            'feedback': summary['last_feedback'], 'a104_sheets': summary['a104_sheets'],
            'a104_targets': summary['a104_targets'], 'child_returns': summary['child_returns']}


def _commission(slot, summary):
    """The sender's model fills the commission form of the child; an answer that does not fit the form gets the
    validity fix."""
    schema = commission_schema(slot)
    wire = strict_output_schema(schema, **TRANSPORT)
    response = episode_model().ask(USE, CHILD_PURPOSE[slot], _context(slot, summary), wire)
    while True:
        try:
            filled = decode_strict_output(dict(response), schema, **TRANSPORT)
            invalid = form_problems(filled, schema)
        except ModelOutputError:
            invalid = [{'at': [], 'rule': 'answer_does_not_parse'}]
        if not invalid:
            return filled
        response = episode_model().ask(USE, FIX_INSTRUCTIONS, {'your_answer': response, 'invalid': invalid}, wire)


def _unique(refs):
    return list(dict.fromkeys(refs))


def _message(arguments):
    return {'purpose': arguments['purpose'], 'initial_report': arguments.get('initial_report', {})}


def _monitor(arguments, summary):
    """The commission of the monitor for one outstanding job. The job is passed as records in custody, never by
    name: the handoff row of the job ledger this episode holds (the launch child returned it in
    ``execution_handoff_refs``, or the commissioner passed it back) and the check rows of that job it holds
    (earlier monitors returned them in ``check_refs``), as the baseline of the new check. A handoff this episode
    does not hold as an outstanding job fails here with its ``KeyError``. The monitor's required fields (credit,
    finding, check rows) are always returned; ``return_fields`` selects its measurements."""
    job = {item['handoff_ref']: item for item in summary['outstanding_jobs']}[arguments['handoff_ref']]
    return ChildMessage(
        objective='Assess the progress of job ' + job['job'] + '.', message={},
        assignment={'version': 'monitor_assignment', 'handoff_refs': [job['handoff_ref']],
                    'known_progress_refs': job['record_refs'][1:], 'dependency_handoff_refs': [],
                    'requested_fields': list(arguments['requested_fields']),
                    'information_unit': arguments['information_unit']},
        selection=tuple(_unique(arguments['return_fields'])))


def msg_to_child(slot, arguments, summary):
    if slot == 'monitor':
        return _monitor(arguments, summary)
    if slot in OFFERED_CHILDREN:
        arguments = _commission(slot, summary)
    message = _message(arguments)
    wanted = list(arguments['return_fields'])
    if slot == OWN:
        assignment = {**arguments['assignment'], 'scope': arguments['scope']}
        # prepare_assignment: the child inherits the proposed annotation of its parent.
        proposed = summary['proposed_annotation_ref']
        if proposed is not None:
            assignment['proposed_annotation_ref'] = proposed
        # every record the child's code reads: the proposed annotation, the subjects of its scope and the records
        # the model names beside the evidence (T5: a pass carries only the records named)
        assignment['record_refs'] = _unique([*([proposed] if proposed is not None else []),
                                             *arguments['scope']['subject_refs'], *summary['record_refs']])
        required = [RECORD_SOURCE]
        selection = tuple(_unique([*required, *wanted]))
    elif slot == 'hpc':
        assignment = {**arguments['assignment'], 'scope': arguments['scope']}
        selection = tuple(_unique(wanted))
    else:
        # launch, results: the old assemblers took the child's own assignment as written
        assignment = dict(arguments['assignment'])
        selection = tuple(_unique(wanted))
    return ChildMessage(objective=arguments['objective'], message=message, assignment=assignment,
                        selection=selection)
