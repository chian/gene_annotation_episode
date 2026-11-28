"""The commissions of the A103 head's seven slots, carried from the old ``to_children.py``,
``to_child_gene_context_evidence.py`` and ``to_child_execution_progress_assessment.py``. For the recursive head the
typed assignment the model wrote (``selection['assignment']``) went through the child binding's
``prepare_assignment``; the monitor's assignment was passed on unchanged. A103 has no literature child. The other four children of the
old ``episode.py`` factories (execution, HPC, resource) were commissioned through the same ``episode_child`` action with
the same typed assignment.

Each slot but the monitor is commissioned with the typed assignment the model writes for it here (the child's own form
is described to the model in this file, ``CHILD_ASSIGNMENTS``) and the child's own values the run's settings fix (``arguments['child_values']``,
put there by ``action``: the old configuration values ``handoff_unit``, ``acquired_record_unit``, ``information_unit``,
``completion_target``; each is a "new field" of the child's form). The parent states what it sends; a field the child
does not declare, a record this episode does not hold or a field the child's form does not admit fails the commission
(rule 1): nothing here checks it.

The monitor (``_monitor``) is commissioned on one outstanding job this episode holds, with controlled values only: the
decision names the job by its held handoff record (``arguments['handoff_ref']``) and the model chooses here what the
monitor may observe and which measurements return;
this file passes the job's rows in custody (``monitor_assignment``), with a fixed objective and an empty message.
The monitor always returns its credit, finding and check rows.

The recursive head takes this episode's own selection when the model writes "own" for it (the "or your own" of the
assignment text: the canonical record, never a model copy of it), and inherits the proposed annotation of this episode's own task (the old ``prepare_assignment``:
``proposed_annotation_for``), whatever the model wrote. The fact sources the old ``required_return_sources`` required
of the return are selected in addition to what the model selected: for the recursive head ``committed_record_refs``.
The old condition ``annotation_task_required``
holds here always: the proposed annotation of the commission is required (``read_from_parent``)."""
import json

from episode_runtime import ChildMessage

from gene_annotation_episode.episodic_workflow.episode_support.model_exchange.validity_fix import (
    filled_form, form_problems, missing)

SLOTS = ('gene_context_evidence', 'execution_job_submission',
         'execution_progress_assessment', 'execution_result_acquisition', 'hpc_work_planning',
         'resource_work_submission', 'resource_result_acquisition')
MONITOR_VERSION = 'monitor_assignment'
MONITOR_OBJECTIVE = 'Assess the progress of one outstanding job.'
MONITOR_FIELDS = ('execution_status', 'result_available', 'measurements', 'log_windows')
MONITOR_RETURN_FIELDS = ('job_returncode', 'job_duration_seconds', 'job_elapsed_seconds', 'stdout_bytes',
                         'stderr_bytes', 'log_window_refs', 'event_receipt_refs')
REFERENCE_FIELDS = {'gene_context_evidence': ('evidence_refs', 'scope_refs'),
                    'execution_job_submission': ('record_refs',),
                    'execution_result_acquisition': ('handoff_ref', 'initial_result_refs',
                                                     'initial_result_artifact_refs'),
                    'hpc_work_planning': ('commission_source_ref', 'input_refs'),
                    'resource_work_submission': ('scope_refs', 'input_refs')}
# What the model writes in ``assignment`` for each child (the parent's own text; the child's form admits or refuses it).
CHILD_ASSIGNMENTS = {
    'gene_context_evidence': 'a narrower A103 investigation: {"selection": <gene_context_evidence_selection record: '
                             'the result.selection of process.revise, or the text "own" for your own selection>, "evidence_refs": [<records you '
                             'hold and hand on, with every record they name that the child reads>], "constraints": '
                             '{...}, "context": {...optional evidence_task and a103_task...}, "scope": <a scope '
                             'within yours>, "scope_refs": [<the records the scope names>], "revision_origin": '
                             '<revision_origin of process.revise, optional>}; your proposed annotation is inherited',
    'execution_job_submission': 'the launch of execution work: {"version": "execution_launch_assignment", '
                                '"requests": {<resource_id>: <closed concrete request>}, '
                                '"immutable_input_versions": [...], "constraints": {allowed_resource_ids, '
                                'allowed_kinds, resource_id, kind}, "launch_instructions": {...optional...}, '
                                '"record_refs": [<every record the job inputs name>], "scope": {...optional...}, '
                                '"scientific_task": {...optional...}, "received_handoff_resources": [...optional...]}',
    'execution_progress_assessment': 'one check of an outstanding job you hold (one monitor visit). Its operands are '
                                     'not those of the other children: exactly {"handoff_ref": <the handoff_ref of '
                                     'one of the outstanding jobs>, "requested_fields": [<what the monitor may '
                                     'observe: execution_status, result_available, measurements, log_windows>], '
                                     '"select": [<the measurements you want returned: job_returncode, '
                                     'job_duration_seconds, job_elapsed_seconds, stdout_bytes, stderr_bytes, '
                                     'log_window_refs, event_receipt_refs>]}; no objective, purpose or assignment. '
                                     'It returns its credit, the state of the job and whether its results are '
                                     'available, with its check records',
    'execution_result_acquisition': 'the acquisition of results: {"version": <the results assignment version>, '
                                    '"handoff_ref": [<the one original handoff record>], "selector": {...}, '
                                    '"resource_kind": "local"|"hpc"|"api", "workspace": <absolute path>, '
                                    '"initial_result_refs": [...optional...], "initial_result_artifact_refs": '
                                    '[...optional...]}',
    'hpc_work_planning': 'the planning and execution of HPC work: {"commission_id": <a configured commission> or '
                         '"commission_source_ref": [<one held source>] (exactly one of the two), "tool_request": '
                         '{name, resources, arguments_json, result_reader, objective} (optional), "scope": {...}, '
                         '"input_refs": [...optional...]}',
    'resource_work_submission': 'the submission of resource work: {"version": "resource_launch_assignment", '
                                '"job_request": {...}, "immutable_input_versions": [...], "constraints": {...}, '
                                '"resource_selection": {...optional...}, "software_knowledge_refs": [...], '
                                '"resource_knowledge_refs": [...], "launch_instructions": {...optional...}, '
                                '"scope": {...}, "scope_refs": [...], "input_refs": [...]}',
    'resource_result_acquisition': 'the acquisition of resource work results: {"version": <the results assignment '
                                   'version>, "handoff": <the execution_handoff record>, '
                                   '"requested_data_selector": {...}}',
}
CHILD_INSTRUCTION = (
    'A child operation takes {"objective": <what the child should do, as text>, "purpose": <what you use its return '
    'for>, "assignment_json": <the typed assignment of that child, below, as one JSON object in text>, "select": '
    '[<the optional fact sources you want returned>]}. Name every record a child will read in its assignment: a passed record does not bring the records '
    'it names.')
MONITOR_INSTRUCTION = (
    'execution_progress_assessment takes its own operands, given with it: {"requested_fields": [<what the monitor '
    'may observe: execution_status, result_available, measurements, log_windows>], "select": [<the measurements you '
    'want returned: job_returncode, job_duration_seconds, job_elapsed_seconds, stdout_bytes, stderr_bytes, '
    'log_window_refs, event_receipt_refs>]}; the job is the one the decision named.')
CHILD_FORM = {'type': 'object', 'additionalProperties': False,
              'required': ['objective', 'purpose', 'assignment_json', 'select'],
              'properties': {'objective': {'type': 'string', 'minLength': 1},
                             'purpose': {'type': 'string', 'minLength': 1}, 'assignment_json': {'type': 'string'},
                             'select': {'type': 'array', 'items': {'type': 'string'}}}}
MONITOR_FORM = {'type': 'object', 'additionalProperties': False, 'required': ['requested_fields', 'select'],
                'properties': {'requested_fields': {'type': 'array', 'uniqueItems': True, 'minItems': 1,
                                                    'items': {'enum': list(MONITOR_FIELDS)}},
                               'select': {'type': 'array', 'uniqueItems': True,
                                          'items': {'enum': list(MONITOR_RETURN_FIELDS)}}}}


def filled(instructions, context, schema, held=(), slot=None):
    """The model's answer in ``schema``, asked again with the validity fix while it does not fit the schema or names a
    record this episode does not hold."""
    def problems(answer):
        if 'assignment_json' not in answer:
            return []
        try:
            assignment = json.loads(answer['assignment_json'])
        except json.JSONDecodeError:
            return [{'at': ['assignment_json'], 'rule': 'answer_does_not_parse'}]
        rows = form_problems(assignment, {'type': 'object'})
        for field in REFERENCE_FIELDS.get(slot, ()) if not rows else ():
            if field in assignment:
                value = assignment[field]
                rows += [missing(['assignment', field], reference, held)
                         for reference in (value if isinstance(value, list) else [value])
                         if type(reference) is not str or reference not in held]
        return rows

    return filled_form('message_to_child', instructions, context, schema, problems)


def required_return_sources(slot, summary):
    """The old ``required_return_sources`` of ``to_children.py``."""
    if slot == 'gene_context_evidence':
        return ('committed_record_refs',)
    return ()


def _monitor(arguments, summary):
    """The commission of the monitor for one outstanding job. The job is passed as records in custody, never by
    name: the handoff row of the job ledger this episode holds (a launch child returned it, or the commissioner
    passed it) and the check rows of that job it holds (earlier monitors returned them in ``check_refs``), as the
    baseline of the new check. A handoff this episode does not hold as an outstanding job fails here with its
    ``KeyError``. ``child_values`` is the monitor's ``information_unit`` from the settings."""
    job = {item['handoff_ref']: item for item in summary['outstanding_jobs']}[arguments['handoff_ref']]
    form = filled(MONITOR_INSTRUCTION, {'job': {name: job[name] for name in ('job', 'kind', 'submitted_at',
                                                                              'handoff_ref', 'latest_check')}},
                  MONITOR_FORM)
    return ChildMessage(
        objective=MONITOR_OBJECTIVE, message={},
        assignment={'version': MONITOR_VERSION, 'handoff_refs': [job['handoff_ref']],
                    'known_progress_refs': job['record_refs'][1:], 'dependency_handoff_refs': [],
                    'requested_fields': list(form['requested_fields']), **arguments['child_values']},
        selection=tuple(form.get('select', ())))


def msg_to_child(slot, arguments, summary):
    if slot not in SLOTS:
        raise LookupError('gene_context_evidence_child_slot_unknown:' + repr(slot))
    if slot == 'execution_progress_assessment':
        return _monitor(arguments, summary)
    form = filled(CHILD_INSTRUCTION, {'child': slot, 'assignment_of_the_child': CHILD_ASSIGNMENTS[slot],
                                      'my_assignment': summary['assignment'],
                                      'held_record_refs': summary['held_record_refs'],
                                      'committed_record_refs': summary['committed_record_refs'],
                                      'revisions': summary['revisions'], 'own_outcomes': summary['own_outcomes'],
                                      'child_reports': summary['child_reports']},
                  CHILD_FORM, summary['held_record_refs'], slot)
    assignment = {**json.loads(form['assignment_json']), **arguments['child_values']}
    if slot == 'gene_context_evidence' and assignment.get('selection') == 'own':
        # "or your own" (CHILD_ASSIGNMENTS): the parent's own canonical selection, not a model copy of it.
        assignment['selection'] = summary['assignment']['selection']
    if slot == 'gene_context_evidence':
        assignment['proposed_annotation_ref'] = [summary['assignment']['proposed_annotation_ref']]
    selection = list(form.get('select', ()))
    selection += [name for name in required_return_sources(slot, summary) if name not in selection]
    return ChildMessage(objective=form['objective'], message={'purpose': form['purpose']},
                        assignment=assignment, selection=tuple(selection))
