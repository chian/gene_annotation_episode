"""The commission of each child (carried from ``to_child_hpc_resource_prediction.py``,
``to_child_hpc_allocation_execution.py``, ``to_child_execution_job_submission.py`` (``LaunchPreparation.
initial_decision_context``), ``to_child_execution_progress_assessment.py``, ``to_child_execution_result_acquisition.py``
and ``episode.py`` ``prepare_child_request``). Each assignment is what that child's own ``ASSIGNMENT_FORM`` requires;
a wrong commission fails where the child is built (nothing here checks it against the child).

``hpc_prediction`` and ``hpc_execution``: the same commission identity as this episode's own, and this episode as the
ledger owner (the old requests carried ``owner_episode_id``). The old checks that the parent has the role ``hpc`` and
is the named owner are not made. New fields the children's forms require (each is a "new field" in the carry-over
record): ``hpc_prediction``: ``ledger_refs`` and ``yield_binding`` (the commission's
``yield_bindings['hpc_prediction']``, which the child's controller cannot read from a ledger); ``hpc_execution``:
``scope``, ``handoff_unit``, ``acquired_record_unit`` and ``information_unit`` (the units ride in the ``ChildCall``
arguments, from the settings). The execution sister's form has no ``input_refs``: the records the planned jobs read
are not passed to it (contract_misfits).

``launch``: the launch assignment the frozen plan carries (the old ``hpc.plan`` returned it, and the old launch was
admitted only if it equalled it: the commission is built from the plan, so it does) with the fields the launch child's
form needs and the old code did not send: ``record_refs`` (the records the planned jobs read, named here: a pass
carries only the records named), ``handoff_unit`` and ``acquired_record_unit`` (from the settings, via the
``ChildCall`` arguments) and ``received_handoff_resources`` (the resource of a plan whose handoff this episode already
holds). The launch child's form has no ``hpc_execution_job`` field, so what the old
``LaunchPreparation.initial_decision_context`` supplied (plan id, objective, the frozen scientific manifest, the
acceptance predicates, the local input file holding the plan (``hpc_plan`` wrote it), the coordinator workspace and the
instruction that reference files are inputs and not a required procedure) rides in ``ChildMessage.message``. The
child's ``execution_handoff_refs`` and ``execution_completed`` are required fields of its return form: nothing is
selected.

``monitor``: the monitor assignment passed unchanged (the old ``prepare_request``; the child's form admits it) with
the information unit. ``results``: the results assignment with the one handoff record of the plan in custody, the
workspace of the plan's manifest, the kind of the resource and the acquired-record unit; the child's
``execution_result_refs`` and ``execution_completed`` are required: nothing is selected. The old report-contract
declaration, the receipt inheritance and the comparison of the launch with the plan's ledger rows
(``authenticate_launch``: one reservation per plan, none after the plan is closed) are old-runner machinery or moved:
``task.py`` ``decide`` offers a launch only for a plan that is open and not yet launched, and the system's unit journal
is the one record of a launch. A plan this episode does not hold raises ``StopIteration``: a wrong commission fails."""
from episode_runtime import ChildMessage

from gene_annotation_episode.episodic_workflow.episode_support.forms.evolutionary_history_evidence.execution_contracts import (
    obj)
from gene_annotation_episode.episodic_workflow.episode_support.model_exchange.validity_fix import filled_form
from gene_annotation_episode.episodic_workflow.episode_support.records.evolutionary_history_evidence.domain import (
    RECORD_SCHEMAS)

from ..task import (EXECUTION_SELECTION, LAUNCH_JOB_INSTRUCTIONS, LAUNCH_SELECTION, MONITOR_SELECTION,
                    PREDICTION_SELECTION, RESULTS_SELECTION)

INITIAL_REPORT = 'nothing yet'
RESULTS_VERSION = 'execution_results_assignment'
BLOCKED = 'BLOCKED-ON-JOB-SERVICE: '
MONITOR_FIELD_OPTIONS = ('execution_status', 'measurements', 'log_windows', 'committed_record_refs', 'dependencies',
                         'result_available')
_TEXT = {'type': 'string', 'minLength': 1}
MONITOR_FORM = obj({'requested_fields': {'type': 'array', 'uniqueItems': True,
                                         'items': {'type': 'string', 'enum': list(MONITOR_FIELD_OPTIONS)}},
                    'known_progress_refs': {'type': 'array', 'items': _TEXT},
                    'permitted_committed_record_types': {'type': 'array', 'uniqueItems': True,
                                                         'items': {'type': 'string',
                                                                   'enum': sorted(RECORD_SCHEMAS)}}})
MONITOR_INSTRUCTIONS = (
    'Commission the monitor child to report the state of one execution target (a handoff handle). This parent '
    'requests information; it never polls here. Fill the commission form for the target in `target_handle`.')
RESULTS_FORM = obj({'paths': {'type': 'array', 'uniqueItems': True, 'items': _TEXT},
                    'path': {'type': 'string'}, 'offset': {'type': 'integer', 'minimum': 0},
                    'limit': {'type': 'integer', 'minimum': 0}, 'initial_result_refs': {'type': 'array', 'items': _TEXT},
                    'initial_result_artifact_refs': {'type': 'array', 'items': _TEXT}})
RESULTS_INSTRUCTIONS = (
    'Commission the result-acquisition child for actual investigation of result files of the handoff attached to a '
    'frozen plan; known parsing is done directly with hpc_results. Fill the commission form for the plan in '
    '`plan`: the requested result files are `paths` (whole files) and/or one `path` with its `offset` and `limit` '
    '(a limit of 0 reads to the end of the file); leave `paths` empty or `path` empty when unused.')


def filled(instructions, context, schema):
    return filled_form('message_to_child', instructions, context, schema, lambda answer: [])


def ledger_refs(summary):
    """The records of this episode's ledger the prediction sister reads, passed in custody.

    BLOCKED-ON-JOB-SERVICE: HPC ledger evidence record and HPC ledger credit record (this episode's ledger is the
    library's ``HPCLedger`` SQLite file: no job record kind or work table is declared, so there is no record to name);
    wanted call: ``[row['id'] for row in records.table(HPC_LEDGER).select({'owner': owner})]`` and the same over
    ``HPC_CREDITS``, read in ``internal_summary`` and passed here."""
    raise NotImplementedError(BLOCKED + 'HPC ledger evidence record and HPC ledger credit record; wanted call: '
                              "[row['id'] for row in records.table(HPC_LEDGER).select({'owner': owner})] and "
                              "[row['id'] for row in records.table(HPC_CREDITS).select({'owner': owner})]")


def msg_to_child(slot, arguments, summary):
    if slot == 'hpc_prediction':
        commission = summary['ledger_view']['commission']
        identity = summary['commission_identity']
        assignment = {'owner_episode_id': summary['owner_episode_id'], 'ledger_refs': ledger_refs(summary),
                      'yield_binding': commission['yield_bindings']['hpc_prediction']}
        if 'commission_id' in identity:
            assignment['commission_id'] = identity['commission_id']
        else:
            assignment['commission_source_ref'] = [identity['commission_source_ref']]
        return ChildMessage(objective='Improve the prediction model of the ledger owned by ' +
                            summary['owner_episode_id'], message={'initial_report': INITIAL_REPORT},
                            assignment=assignment, selection=PREDICTION_SELECTION)
    if slot == 'hpc_execution':
        identity = summary['commission_identity']
        # The owner ledger travels by its id with its rows in custody (the sister has no directory to open it from).
        assignment = {'owner_episode_id': summary['owner_episode_id'], 'scope': summary['scope'],
                      'ledger': summary['ledger_view']['ledger'], 'ledger_refs': summary['ledger_view']['ledger_refs'],
                      'handoff_unit': arguments['handoff_unit'],
                      'acquired_record_unit': arguments['acquired_record_unit'],
                      'information_unit': arguments['information_unit']}
        if 'commission_id' in identity:
            assignment['commission_id'] = identity['commission_id']
        else:
            assignment['commission_source_ref'] = [identity['commission_source_ref']]
        return ChildMessage(objective='Turn the commission of the ledger owned by ' + summary['owner_episode_id']
                            + ' into work done on a real allocation', message={'initial_report': INITIAL_REPORT},
                            assignment=assignment, selection=EXECUTION_SELECTION)
    if slot == 'launch':
        view = summary['ledger_view']
        plan = next(item for item in view['plans'] if item['plan_ref'] == arguments['plan_ref'])
        launch = plan['launch_assignment']
        resource_id = view['commission']['resource_id']
        handed_off = [resource_id] if any(item['handoff_refs'] for item in summary['launches']
                                          if item['plan_ref'] == plan['plan_ref']) else []
        job = {'plan_id': plan['plan_id'], 'objective': view['commission']['objective'],
               'scientific_manifest': plan['manifest'], 'scientific_acceptance': view['commission']['obligations'],
               'supplied_input_file': plan['supplied_input_file'],
               'coordinator_workspace': view['coordinator_workspace'], 'instructions': LAUNCH_JOB_INSTRUCTIONS}
        assignment = {'version': launch['version'], 'requests': launch['requests'],
                      'immutable_input_versions': launch['immutable_input_versions'],
                      'constraints': launch['constraints'], 'record_refs': list(summary['input_refs']),
                      'handoff_unit': arguments['handoff_unit'],
                      'acquired_record_unit': arguments['acquired_record_unit'],
                      'received_handoff_resources': handed_off}
        selected = summary['message'].get('launch_instructions')
        if selected is not None:
            assignment['launch_instructions'] = selected
        return ChildMessage(
            objective='Launch the frozen plan ' + plan['plan_id'] + ' on resource ' + resource_id
                      + ' and return its usable handoff',
            message={'initial_report': INITIAL_REPORT, 'plan_ref': plan['plan_ref'], 'hpc_execution_job': job},
            assignment=assignment, selection=LAUNCH_SELECTION)
    if slot == 'monitor':
        view = summary['ledger_view']
        form = filled(MONITOR_INSTRUCTIONS,
                      {'target_handle': arguments['target_handle'],
                       'hpc_plans': [{'plan_ref': plan['plan_ref'], 'handoff_ref': plan['handoff_ref'],
                                      'closed': plan['closed']} for plan in view['plans']],
                       'hpc_latest_monitor': view['latest_monitor']}, MONITOR_FORM)
        return ChildMessage(
            objective='Report the state of execution target ' + arguments['target_handle'],
            message={'initial_report': INITIAL_REPORT},
            assignment={'version': 'monitor_assignment', 'target_handle': arguments['target_handle'],
                        'requested_fields': list(form['requested_fields']),
                        'known_progress_refs': list(form['known_progress_refs']),
                        'permitted_committed_record_types': list(form['permitted_committed_record_types']),
                        'information_unit': arguments['information_unit']},
            selection=MONITOR_SELECTION)
    if slot == 'results':
        plan = next(item for item in summary['ledger_view']['plans'] if item['plan_ref'] == arguments['plan_ref'])
        form = filled(RESULTS_INSTRUCTIONS,
                      {'plan': {'plan_ref': plan['plan_ref'], 'handoff_ref': plan['handoff_ref'],
                                'workspace': plan['manifest']['workspace'], 'units': plan['manifest']['units']},
                       'hpc_result_refs': summary['result_refs'], 'acquisitions': summary['acquisitions']},
                      RESULTS_FORM)
        selector = {}
        if form['paths']:
            selector['paths'] = list(form['paths'])
        if form['path']:
            selector['path'] = form['path']
            selector['offset'] = form['offset']
            if form['limit']:
                selector['limit'] = form['limit']
        assignment = {'version': RESULTS_VERSION, 'handoff_ref': [plan['handoff_ref']],
                      'selector': selector, 'resource_kind': 'hpc',
                      'workspace': plan['manifest']['workspace'],
                      'acquired_record_unit': arguments['acquired_record_unit']}
        for name in ('initial_result_refs', 'initial_result_artifact_refs'):
            assignment[name] = list(form[name])
        return ChildMessage(objective='Acquire the requested results of the handed-off execution of plan '
                            + plan['plan_id'], message={'initial_report': INITIAL_REPORT, 'plan_ref': plan['plan_ref']},
                            assignment=assignment, selection=RESULTS_SELECTION)
    raise LookupError('hpc_work_planning_has_no_slot:' + slot)
