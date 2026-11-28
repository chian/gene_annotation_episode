"""The commission of each child (carried from ``to_child_execution_job_submission.py``,
``to_child_execution_progress_assessment.py``, ``to_child_execution_result_acquisition.py``,
``to_child_hpc_work_planning.py``, ``to_child_biochemical_feasibility_evidence.py`` and ``child_commissioning.py``).
Written against the finished ``goal.py``, ``messages/read_from_parent.py`` and ``messages/final_to_parent.py`` of the
four child folders, read as data, and the recursive commission against this episode's own form.

The old ``assemble_request`` envelopes (the child goal, the result contract written by the parent, the report
contract declaration, ``inprocess_completion_order``, ``knowledge_inheritance``, the receipts and the invocation
reference) are old-runner machinery. What each sent of its own is kept: the objective and the purpose (the old
``goal_text`` and ``purpose``), the assignment the model chose, the scope and the launch instructions. The parent
now selects return fields (``selection``): the facts the model lists in the commission. The monitor is commissioned
on one job this episode holds as outstanding (``summary['outstanding_jobs']``), named by its held handoff reference:
its assignment (``monitor_assignment``) passes the job's handoff row and the check rows held of it in custody;
its credit, finding and check rows (``check_refs``) are always returned (the old forced ``monitoring_progress_refs``
is that). Every record the child's code reads is named in a ``record_refs`` field, because a pass carries only the
records named.

A wrong commission fails (rule 1): a slot that is not declared, an assignment key that is missing, a record that
this episode does not hold and a fact the child does not declare as selectable each raise where the child is built.
The old checks of the commission (``prepare_child_request`` validating the monitor assignment against the child's
``_ASSIGNMENT``, the proposed annotation inherited and equal, ``authenticate_launch``) are not carried.

New fields (listed in the carry-over record): the launch child's ``record_refs``, ``handoff_unit``,
``acquired_record_unit`` and ``scientific_task``; the results child's ``resource_kind`` and ``acquired_record_unit``;
the monitor child's ``information_unit``; the hpc child's ``scope`` and ``input_refs``; this episode's own ``scope``
and ``received_record_refs``."""
import json

from episode_runtime import ChildMessage
from method_loop import episode_model

from gene_annotation_episode.episodic_workflow.episode_support.jobs.job_progress import FIELDS as JOB_PROGRESS_FIELDS
from gene_annotation_episode.episodic_workflow.episode_support.model_exchange.validity_fix import (
    FIX_INSTRUCTIONS, form_problems, missing)
from gene_annotation_episode.episodic_workflow.episode_support.records.biochemical_feasibility_evidence.domain import (
    obj)

from ..task import _NATIVE_RETURN_GUIDANCE, SELECTABLE

LAUNCH_VERSION = 'execution_launch_assignment'
RESULTS_VERSION = 'execution_results_assignment'
MONITOR_VERSION = 'monitor_assignment'


_TEXT = {'type': 'string', 'minLength': 1}
_REF = {'type': 'string', 'minLength': 1}
_REFS = {'type': 'array', 'items': _REF, 'uniqueItems': True}
_STRINGS = {'type': 'array', 'items': _TEXT, 'uniqueItems': True}
MONITOR_FIELDS = (*JOB_PROGRESS_FIELDS, 'log_windows')


def _facts(slot):
    return {'type': 'array', 'items': {'type': 'string', 'enum': list(SELECTABLE[slot])}, 'uniqueItems': True}


def _form(slot, properties, required):
    return obj({'objective': _TEXT, 'purpose': _TEXT, **properties, 'facts': _facts(slot)},
               required=['objective', 'purpose', *required])


FORMS = {
    'launch': _form('launch', {
        'assignment': obj({'requests': {'type': 'object'}, 'immutable_input_versions': {'type': 'array'},
                           'constraints': {'type': 'object'}, 'launch_instructions': {'type': 'object'},
                           'received_handoff_resources': _STRINGS},
                          required=['requests', 'immutable_input_versions', 'constraints']),
        'input_refs': _REFS}, ['assignment']),
    'monitor': obj({'requested_fields': {'type': 'array', 'items': {'enum': list(MONITOR_FIELDS)},
                                         'uniqueItems': True},
                    'facts': _facts('monitor')}, required=['requested_fields']),
    'results': _form('results', {'selector': {'type': 'object'}, 'resource_kind': {'enum': ['local', 'hpc']}},
                     ['selector', 'resource_kind']),
    'hpc': _form('hpc', {'tool_request': {'type': 'object'}, 'input_refs': _REFS}, ['input_refs']),
    'biochemical_feasibility_evidence': _form('biochemical_feasibility_evidence', {
        'assignment': obj({'selection': {'type': 'object'}, 'evidence_refs': _REFS, 'constraints': {'type': 'object'},
                           'context': {'type': 'object'}, 'revision_origin': {'type': 'object'}},
                          required=['selection', 'evidence_refs', 'constraints']),
        'received_record_refs': _REFS}, ['assignment']),
}

ANSWER = obj({'arguments_json': {'type': 'string',
                                 'description': 'The fields of the commission as a JSON object text.'}})

FILL = {
    'launch': 'Fill the commission of the launch of concrete execution requests on explicit resource ids; it returns '
              'the original handoff records. input_refs are the records the job inputs name, held by this episode.',
    'monitor': 'Fill the commission of one check of the progress of the job: requested_fields is what the monitor '
               'may observe of it. It returns its credit, what it found of the job (its state, whether its '
               'results are available) and its check records; facts selects its measurements.',
    'results': 'Fill the commission of the acquisition of the original selected execution results through the '
               'original handoff record this episode holds.',
    'hpc': 'Fill the commission of HPC work planning; input_refs are the records the planned jobs read.',
    'biochemical_feasibility_evidence': 'Fill the commission of a recursive A110 investigation with its own thought '
        'pattern and tool selection (copy the selection and revision_origin that process_revise returned, into a '
        "child assignment with the child's job, scope, constraints and typed return).",
}

RETURNS = (
    'The facts you list in a commission are the selectable return facts you want from it. '
    "Choose each child's return facts to carry the evidence needed for your question. committed_record_refs "
    "carries the acquired scientific record references; select the provider's coverage/completeness facts when "
    'interpreting acquired rows or an empty result. A job handle, usable handoff or null failure field alone does '
    'not return the search data. Keep a completed empty acquisition distinct from partial or unavailable '
    'acquisition, and keep those acquisition facts separate from evidence for a biological function.'
    ' Reporting does not require another supported/contradicted, function, path or scope verdict: use the grading '
    "sheet's existing criteria and status, without inventing a score threshold or asking a child to judge the same "
    'result again. ' + _NATIVE_RETURN_GUIDANCE)


NAMED = {'launch': (('input_refs',),), 'hpc': (('input_refs',),),
         'biochemical_feasibility_evidence': (('assignment', 'evidence_refs'), ('received_record_refs',))}


def _problems(answer, slot, summary):
    form = FORMS[slot]
    problems = form_problems(answer, ANSWER)
    if problems:
        return problems
    try:
        fields = json.loads(answer['arguments_json'])
    except json.JSONDecodeError:
        return [{'at': ['arguments_json'], 'rule': 'answer_does_not_parse'}]
    problems = [{**row, 'at': ['arguments_json', *row['at']]} for row in form_problems(fields, form)]
    if problems:
        return problems
    for path in NAMED.get(slot, ()):
        value = fields
        for key in path:
            value = value.get(key) if isinstance(value, dict) else None
        problems.extend(missing(['arguments_json', *path], reference, summary['record_refs'])
                        for reference in value or () if reference not in summary['record_refs'])
    return problems


def _filled(slot, arguments, summary):
    """The fields of the commission the sender chooses, asked of the model in the form of the child."""
    form = FORMS[slot]
    context = {'step': {'slot': slot, 'arguments': arguments}, 'assigned_work': summary['goal'],
               'fixed_scope': summary['scope'], 'held_record_refs': summary['record_refs'],
               'requested_action_history': summary['actions'], 'last_local_outcome': summary['last_outcome'],
               'received_evidence': summary['received'], 'child_reports': summary['children'],
               'outstanding_jobs': summary['outstanding_jobs'], 'interpretation': summary['interpretation'],
               'callable_selection_operands': summary['selection'], 'form': form}
    answer = episode_model().ask('message_to_child', FILL[slot] + ' ' + RETURNS, context, ANSWER)
    problems = _problems(answer, slot, summary)
    while problems:
        answer = episode_model().ask('message_to_child', FIX_INSTRUCTIONS,
                                     {'your_answer': answer, 'invalid': problems}, ANSWER)
        problems = _problems(answer, slot, summary)
    return json.loads(answer['arguments_json'])


def _selection(arguments, *forced):
    return tuple(dict.fromkeys([*forced, *arguments.get('facts', ())]))


def _message(arguments):
    return {'purpose': arguments['purpose']}


def msg_to_child(slot, arguments, summary):
    if slot not in FORMS:
        raise LookupError('biochemical_feasibility_evidence_has_no_slot:' + slot)
    arguments = {**arguments, **_filled(slot, arguments, summary)}
    if slot == 'launch':
        given = arguments['assignment']
        assignment = {'version': LAUNCH_VERSION, 'requests': given['requests'],
                      'immutable_input_versions': given['immutable_input_versions'],
                      'constraints': given['constraints'], 'handoff_unit': arguments['handoff_unit'],
                      'acquired_record_unit': arguments['acquired_record_unit'],
                      'record_refs': list(arguments.get('input_refs', [])),
                      'scientific_task': {'scientific_question': summary['goal']['objective'],
                                          'selected_tool_info': summary['selection']['child_tool_info']}}
        for key in ('launch_instructions', 'received_handoff_resources'):
            if key in given:
                assignment[key] = given[key]
        return ChildMessage(objective=arguments['objective'], message=_message(arguments), assignment=assignment,
                            selection=_selection(arguments))
    if slot == 'monitor':
        # The job is passed as records in custody, never by name: the handoff row of the job ledger this episode
        # holds and the check rows of that job it holds (earlier monitors returned them in ``check_refs``), as the
        # baseline of the new check. A handoff this episode does not hold as an outstanding job fails here with its
        # ``KeyError``. Nothing the model wrote passes: the objective names the job by its handle.
        job = {item['handoff_ref']: item for item in summary['outstanding_jobs']}[arguments['handoff_ref']]
        assignment = {'version': MONITOR_VERSION, 'handoff_refs': [job['handoff_ref']],
                      'known_progress_refs': job['record_refs'][1:], 'dependency_handoff_refs': [],
                      'requested_fields': list(arguments['requested_fields']),
                      'information_unit': arguments['information_unit']}
        return ChildMessage(objective='Assess the progress of job ' + job['job'] + '.', message={},
                            assignment=assignment, selection=_selection(arguments))
    if slot == 'results':
        assignment = {'version': RESULTS_VERSION, 'handoff_ref': [arguments['handoff_ref']],
                      'selector': arguments['selector'], 'resource_kind': arguments['resource_kind'],
                      'acquired_record_unit': arguments['acquired_record_unit']}
        return ChildMessage(objective=arguments['objective'], message=_message(arguments), assignment=assignment,
                            selection=_selection(arguments))
    if slot == 'hpc':
        assignment = {'scope': summary['scope'], 'input_refs': list(arguments['input_refs'])}
        if 'commission_id' in arguments:
            assignment['commission_id'] = arguments['commission_id']
        if 'commission_source_ref' in arguments:
            assignment['commission_source_ref'] = [arguments['commission_source_ref']]
        if 'tool_request' in arguments:
            assignment['tool_request'] = arguments['tool_request']
        return ChildMessage(objective=arguments['objective'], message=_message(arguments), assignment=assignment,
                            selection=_selection(arguments))
    if slot == 'biochemical_feasibility_evidence':
        given = arguments['assignment']
        # The proposed annotation is inherited from this episode (the old ``prepare_assignment``), with the context
        # of the original task; every record this episode names for the child is passed.
        assignment = {'selection': given['selection'], 'proposed_annotation_ref': [summary['proposed_annotation_ref']],
                      'evidence_refs': list(given['evidence_refs']), 'constraints': given['constraints'],
                      'context': given.get('context', summary['context']), 'scope': summary['scope'],
                      'received_record_refs': list(dict.fromkeys([*summary['received_record_refs'],
                                                                  *arguments.get('received_record_refs', [])]))}
        if 'revision_origin' in given:
            assignment['revision_origin'] = given['revision_origin']
        return ChildMessage(objective=arguments['objective'], message=_message(arguments), assignment=assignment,
                            selection=_selection(arguments))
