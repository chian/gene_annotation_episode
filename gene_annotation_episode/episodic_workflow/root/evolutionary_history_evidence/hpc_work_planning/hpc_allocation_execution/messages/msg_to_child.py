"""The commission of each child: the assignment the child's form requires, every record this episode names for it,
and the selectable return fields it wants. A wrong commission fails: nothing here checks it against the child.

``launch`` (``execution_job_submission``): the plan's frozen launch assignment (old ``plan['launch_assignment']``,
which the old ``authenticate_launch`` required the model's selection to equal) with the operational units; the old
``LaunchPreparation.initial_decision_context`` (the job the launch child executes: plan id, objective, scientific
manifest, scientific acceptance, the supplied input file) rides in the message under the old key
``hpc_execution_job``. The launch child returns ``execution_handoff_refs`` and ``execution_completed`` as required
fields, so nothing is selected.
``monitor`` (``execution_progress_assessment``): the target the task's decision named; the exposed fields, the known
progress refs and the permitted record types are filled here by the parent's model (old ``prepare_child_request`` =
the ``monitor_assignment`` the model wrote), with the information unit; the parent selects the facts its own forecast
revision reads.
``results`` (``execution_result_acquisition``): the original handoff of the plan (named in custody), the plan the
decision named, the selector and earlier result refs the parent's model fills here, and the plan's workspace; the
parent selects ``execution_completed``."""
from episode_runtime import ChildMessage
from method_loop import episode_model

from gene_annotation_episode.episodic_workflow.episode_support.model_exchange.validity_fix import (
    FIX_INSTRUCTIONS, form_problems)
from gene_annotation_episode.episodic_workflow.episode_support.records.evolutionary_history_evidence.domain import (
    RECORD_SCHEMAS, obj)

LAUNCH_VERSION = 'execution_launch_assignment'
MONITOR_VERSION = 'monitor_assignment'
RESULTS_VERSION = 'execution_results_assignment'
TEXT = {'type': 'string', 'minLength': 1}
MONITOR_FIELDS = ('execution_status', 'measurements', 'log_windows', 'committed_record_refs', 'dependencies',
                  'result_available')
MONITOR_FORM = obj({
    'requested_fields': {'type': 'array', 'uniqueItems': True, 'items': {'enum': list(MONITOR_FIELDS)}},
    'known_progress_refs': {'type': 'array', 'uniqueItems': True, 'items': TEXT},
    'permitted_committed_record_types': {'type': 'array', 'uniqueItems': True,
                                         'items': {'enum': sorted(RECORD_SCHEMAS)}}})
_SELECTOR = {'type': 'object', 'additionalProperties': False,
             'properties': {'paths': {'type': 'array', 'minItems': 1, 'uniqueItems': True, 'items': TEXT},
                            'path': TEXT, 'offset': {'type': 'integer', 'minimum': 0},
                            'limit': {'type': 'integer', 'minimum': 1}}}
RESULTS_FORM = {'type': 'object', 'additionalProperties': False, 'required': ['selector'],
                'properties': {'selector': _SELECTOR,
                               'initial_result_refs': {'type': 'array', 'uniqueItems': True, 'items': TEXT},
                               'initial_result_artifact_refs': {'type': 'array', 'uniqueItems': True,
                                                                'items': TEXT}}}
MONITOR_INSTRUCTIONS = ('Commission one monitor of an execution target: it reports which further exposed progress '
                        'information is useful and returns the delivered observations you selected.')
RESULTS_INSTRUCTIONS = ('Commission the acquisition of the requested original result windows (selector) of a frozen '
                        'plan whose handoff is attached.')
JOB_INSTRUCTIONS = ('The supplied local input file contains the frozen scientific manifest and reference source '
                    'files. Use general terminal commands on the coordinator or assigned resource as needed; choose '
                    'your scripts, environment and transfer method. Do not transcribe supplied source code into a '
                    'child goal. Reference implementation files are available inputs, not a required execution '
                    'procedure. Preserve original unit identities, scientific inputs, output/progress formats and '
                    'acceptance predicates. Run computation in the actual allocation and retain its original '
                    'identity. An uncertain submission must be investigated rather than duplicated.')


def _filled(context, instructions, schema):
    answer = episode_model().ask('message_to_child', instructions, context, schema)
    invalid = form_problems(answer, schema)
    while invalid:
        answer = episode_model().ask('message_to_child', FIX_INSTRUCTIONS,
                                     {'your_answer': answer, 'invalid': invalid}, schema)
        invalid = form_problems(answer, schema)
    return answer


def msg_to_child(slot, arguments, summary):
    if slot == 'launch':
        plan = summary['plans'][arguments['plan_ref']]
        commission = summary['state']['hpc_commission']
        assignment = {**plan['launch_assignment'], 'handoff_unit': summary['handoff_unit'],
                      'acquired_record_unit': summary['acquired_record_unit']}
        if 'launch_instructions' in arguments:
            assignment['launch_instructions'] = arguments['launch_instructions']
        job = {'plan_id': plan['plan_id'], 'objective': commission['objective'],
               'scientific_manifest': plan['manifest'], 'scientific_acceptance': commission['obligations'],
               'supplied_input_file': summary['staged_inputs'][arguments['plan_ref']],
               'instructions': JOB_INSTRUCTIONS}
        return ChildMessage(objective='Establish the requested usable handoff of the frozen HPC allocation '
                                      + plan['plan_id'],
                            message={'plan_ref': arguments['plan_ref'], 'hpc_execution_job': job},
                            assignment=assignment, selection=())
    if slot == 'monitor':
        form = _filled({'target_handle': arguments['target_handle'], 'monitors': summary['monitors'],
                        'latest_monitor': summary['state']['hpc_latest_monitor']},
                       MONITOR_INSTRUCTIONS, MONITOR_FORM)
        return ChildMessage(objective='Report which further progress information of the target '
                                      + arguments['target_handle'] + ' is useful',
                            message={'target_handle': arguments['target_handle']},
                            assignment={'version': MONITOR_VERSION, 'target_handle': arguments['target_handle'],
                                        'requested_fields': list(form['requested_fields']),
                                        'known_progress_refs': list(form['known_progress_refs']),
                                        'permitted_committed_record_types':
                                            list(form['permitted_committed_record_types']),
                                        'information_unit': summary['information_unit']},
                            selection=('monitoring_progress_refs', 'monitoring_target_handle',
                                       'monitoring_execution_state', 'monitoring_result_available',
                                       'monitoring_observed_at_unix_seconds'))
    if slot == 'results':
        plan = summary['plans'][arguments['plan_ref']]
        form = _filled({'plan': plan, 'acquisitions': summary['acquisitions'],
                        'hpc_result_refs': summary['state']['hpc_result_refs']},
                       RESULTS_INSTRUCTIONS, RESULTS_FORM)
        assignment = {'version': RESULTS_VERSION, 'handoff_ref': [plan['handoff_ref']],
                      'selector': form['selector'], 'resource_kind': 'hpc',
                      'workspace': plan['manifest']['workspace'],
                      'acquired_record_unit': summary['acquired_record_unit']}
        for name in ('initial_result_refs', 'initial_result_artifact_refs'):
            if name in form:
                assignment[name] = list(form[name])
        return ChildMessage(objective='Acquire the requested original results of the frozen HPC allocation '
                                      + plan['plan_id'],
                            message={'plan_ref': arguments['plan_ref']}, assignment=assignment,
                            selection=('execution_completed',))
    raise ValueError('hpc_child_slot_unknown:' + slot)
