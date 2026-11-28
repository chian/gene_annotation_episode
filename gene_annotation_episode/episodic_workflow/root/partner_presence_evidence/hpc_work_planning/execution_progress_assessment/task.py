"""The task: one selected action per unit: a progress tool (observe the assigned target, read a delivered
observation, read one retained log window) or one commissioned monitor for an exposed direct dependency.

Carried from the old ``task.py`` (``ProgressMonitoringTask``), ``task_decision.py``, ``task_instructions.py``,
``progress_operations.py`` (``ProgressOperations.catalog`` and ``execute``), ``decision_state.py`` and
``decision_inputs.py``; the old decision-exchange loop, the ``report_update`` the model wrote with each decision,
the wait and the report redelivery are not carried (README 3a, 3b R2, 3e). The task always offers a unit and never
ends the Episode: ``action`` accepts a progress tool at every decision; the commissioned monitor is offered only while the target exposes direct dependencies.

A tool call that breaks the assignment's limits (more fields than the assignment's ``requested_fields``) returns an
``invalid`` outcome, which is a unit with its credit like any other; a progress ref that was not received or a log
window that does not exist is named in a validity fix before the call is made. ``action`` copies what a tool needs of the assignment and of the received
progress into the tool's arguments (a tool is handed no summary).

Settings this episode reads (``ctx.settings``): ``launch_instructions_directory`` and ``knowledge_library_directory``
(optional: the libraries whose context is shown to the model); ``cost`` and ``parameters``
(``yield_estimator.py``).

``progress_observe`` takes the ``native_operation`` argument (old ``progress.observe``) only when the described
target declares a ``selected_observation_schema`` whose only property is ``native_operation`` (otherwise the old
``progress_selected_observation_schema_invalid`` is raised); the value is passed on to the service as written.

BLOCKED-ON-JOB-SERVICE: estimate_table (not provided): the old ``resource_tool_estimates``, ``execution_expectations``,
``native_execution_expectations`` and ``resource_context`` of the decision inputs, and the old
``RESOURCE_ESTIMATE_GUIDANCE`` that describes them, are not carried; wanted call:
``ctx.services['estimate_table'].read(...)``.

BLOCKED-ON-JOB-SERVICE: observing the target is the old ``ProgressProvider.observe`` over A107's execution job
provider; no service wraps it. ``progress_observe`` names the service and the call it wants and raises where it is
reached. The description of the target the model is shown is a recorded read of the same service."""
from episode_runtime import ChildCall, ModelRequest, ToolCall

from gene_annotation_episode.episodic_workflow.episode_support.instructions.launch_instructions import (
    LaunchInstructions)
from gene_annotation_episode.episodic_workflow.episode_support.forms.boundary_validation import ModelOutputError
from gene_annotation_episode.episodic_workflow.episode_support.model_exchange.presentation import extend_context
from gene_annotation_episode.episodic_workflow.episode_support.model_exchange.strict_output import (
    decode_strict_output, strict_output_schema)
from gene_annotation_episode.episodic_workflow.episode_support.model_exchange.validity_fix import (
    form_problems, missing, valid_answer)
from gene_annotation_episode.episodic_workflow.episode_support.records.progress_views import time_accounting
from gene_annotation_episode.episodic_workflow.episode_support.tools.tool_knowledge import ToolKnowledge

from . import goal as goal_file

FIELDS = ('execution_status', 'measurements', 'log_windows', 'committed_record_refs', 'dependencies',
          'result_available')
CHILD_SLOTS = {'monitor': goal_file.BINDING_PATH}
SERVICES = ('job_access',)

ACTION_BOUNDARY = ('Do not emit a stop action or invent a turn budget, approval review, quality gate, experiment, '
                   'term or observation.\n')
CREDIT_COMPONENT_GUIDANCE = ('monitoring_information_credit is the projector\'s credit from the same projection as '
                             'current_credit; monitoring_information_binding says how it is counted. They describe '
                             'the progress proxy, not biological truth. Repeated observation identities and read '
                             'timestamps alone earn no new information.\n')
HOST_EXECUTION_GUIDANCE = 'Do not execute native provider tools. The host executes your selected action.\n'
MODEL_ROLE = 'REASONING'
TRANSPORT = {'open_records_as_text': True, 'argument_transport_error': 'monitor_argument_transport_not_carried'}


def _object(properties):
    return {'type': 'object', 'additionalProperties': False, 'required': list(properties), 'properties': properties}


_TEXT = {'type': 'string', 'minLength': 1}


def catalog(descriptor):
    """The tools offered (old ``ProgressOperations.catalog``). ``descriptor`` is the target's description."""
    properties = {'requested_fields': {'type': 'array', 'items': {'enum': list(FIELDS)}, 'uniqueItems': True}}
    selected = (descriptor or {}).get('selected_observation_schema')
    if selected is not None:
        if (selected.get('type') != 'object' or selected.get('additionalProperties') is not False
                or set(selected.get('properties', {})) != {'native_operation'}
                or selected.get('required') != ['native_operation']):
            raise ValueError('progress_selected_observation_schema_invalid')
        properties.update(selected['properties'])
    return [
        {'name': 'progress_observe',
         'description': 'Observe selected exposed fields of your assigned target. Retain the original observation '
                        'identity when facts are unchanged. This operation never traverses dependent work.',
         'input_schema': _object(properties)},
        {'name': 'progress_read', 'description': 'Read an already delivered exact progress observation.',
         'input_schema': _object({'progress_ref': _TEXT})},
        {'name': 'progress_log',
         'description': 'Read one exact retained log window from an already delivered progress observation, '
                        'preserving source/artifact byte custody.',
         'input_schema': _object({'progress_ref': _TEXT, 'log_index': {'type': 'integer', 'minimum': 0}})},
    ]


def _invalid(code, detail=None):
    return {'status': 'invalid', 'kind': 'tool', 'record_refs': [], 'changed_record_refs': [], 'progress_refs': [],
            'feedback': {'category': 'arguments_or_reference', 'code': code, **({'detail': detail} if detail else {})}}


def _delivered(store, snapshot, permitted):
    """The outcome of a delivered observation: its identity and its parent-permitted committed records."""
    committed = [ref for ref in snapshot['committed_record_refs'] if store.get(ref)['record_type'] in permitted]
    return {'status': 'completed', 'kind': 'tool', 'record_refs': committed, 'changed_record_refs': [],
            'progress_refs': [snapshot['progress_ref']], 'snapshot': snapshot}


def _observe_progress(ctx, arguments):
    raise NotImplementedError(
        'BLOCKED-ON-JOB-SERVICE: job_access; wanted call: ctx.services[\'job_access\'].observe_progress('
        'arguments[\'target_handle\'], arguments[\'requested_fields\'], '
        'permitted_committed_record_types=arguments[\'permitted_committed_record_types\'], '
        'key=ctx.operation_key, **({\'native_operation\': arguments[\'native_operation\']} if \'native_operation\' '
        'in arguments else {})), returning the progress_snapshot of the observation, with the original '
        'identity of an unchanged observation (the old ProgressProvider.observe)')


def progress_observe(arguments, ctx):
    if not set(arguments['requested_fields']) <= set(arguments['permitted_fields']):
        return _invalid('monitor_observation_expands_requested_fields')
    snapshot = _observe_progress(ctx, arguments)
    return _delivered(ctx.store, snapshot, set(arguments['permitted_committed_record_types']))


def progress_read(arguments, ctx):
    snapshot = arguments['snapshot']
    if snapshot is None:
        return _invalid('monitor_progress_not_received')
    return _delivered(ctx.store, snapshot, set(arguments['permitted_committed_record_types']))


def progress_log(arguments, ctx):
    snapshot = arguments['snapshot']
    if snapshot is None:
        return _invalid('monitor_progress_not_received')
    if arguments['log_index'] >= len(snapshot['log_windows']):
        return _invalid('monitor_log_window_unavailable')
    window = snapshot['log_windows'][arguments['log_index']]
    source = ctx.store.get(window['source_ref'])
    if window['artifact_ref'] not in [source.get(field) for field in ('artifact_ref', 'text_ref', 'stdout_ref',
                                                                      'stderr_ref')]:
        return _invalid('progress_log_source_artifact_mismatch')
    text = ''
    if window['start_byte'] != window['end_byte']:
        # The exact byte window of the held artifact, read through custody (old: the registry's ``source.read``).
        with ctx.store.open_artifact(window['artifact_ref']) as handle:
            handle.seek(window['start_byte'])
            text = handle.read(window['end_byte'] - window['start_byte']).decode('utf-8')
    return {'status': 'completed', 'kind': 'tool', 'record_refs': [], 'changed_record_refs': [],
            'progress_refs': [snapshot['progress_ref']],
            'result': {'source_ref': window['source_ref'], 'artifact_ref': window['artifact_ref'],
                       'start': window['start_byte'], 'end': window['end_byte'], 'text': text}}


TOOLS = {'progress_observe': progress_observe, 'progress_read': progress_read, 'progress_log': progress_log}


def selection_schema(summary, descriptor):
    """The closed decision form: one progress tool with its arguments, or one dependency monitor commission."""
    options = [_object({'kind': {'const': 'tool'}, 'tool': {'const': entry['name']},
                        'arguments': entry['input_schema']}) for entry in catalog(descriptor)]
    handles = [row['handle'] for row in summary['monitor_direct_dependencies']]
    if handles:
        options.append(_object({'kind': {'const': 'monitor_dependency'}, 'dependency_handle': {'enum': handles}}))
    return _object({'selection': {'anyOf': options}})


def instructions(summary, settings):
    text = goal_file.GOAL + '\n' + ACTION_BOUNDARY + CREDIT_COMPONENT_GUIDANCE + HOST_EXECUTION_GUIDANCE
    if summary['monitor_direct_dependencies']:
        text += ('You may commission an ordinary monitor (kind monitor_dependency) for one of the '
                 'monitor_direct_dependencies; the child returns the progress it delivered.\n')
    return text


def describe(summary, ctx):
    """The description of the target: a recorded read of the job-access service (old ``describe_progress_target``)."""
    return ctx.services['job_access'].read('describe_progress_target', summary['target_handle'])


def decide(summary, ctx):
    descriptor = describe(summary, ctx)
    context = {
        'goal': summary['monitor_goal'],
        'monitor_assignment': summary['monitor_assignment'],
        'monitor_target_description': descriptor,
        'monitor_direct_dependencies': summary['monitor_direct_dependencies'],
        'monitor_received_progress_refs': summary['monitor_received_progress_refs'],
        'monitor_information_meaning': summary['monitor_information_meaning'],
        'tools': catalog(descriptor),
        'last_local_outcome': summary['last_local_outcome'],
        'current_credit': summary['monitoring_information_credit'],
        'monitoring_information_credit': summary['monitoring_information_credit'],
        'monitoring_information_binding': summary['monitoring_information_binding'],
        'controller': summary['controller'],
        'time_accounting': time_accounting(ctx.clock.progress_time),
    }
    library = ctx.settings.get('launch_instructions_directory')
    if library is not None:
        launch = LaunchInstructions(library)
        context = extend_context(context, {
            'launch_instruction_library': launch.context(),
            'selected_launch_instructions': launch.materialize(summary['launch_instructions'])},
            conflict='initial_binding_context_field_conflict')
    knowledge = ctx.settings.get('knowledge_library_directory')
    if knowledge is not None:
        context = extend_context(context, {'tool_knowledge': ToolKnowledge(knowledge).context()},
                                 conflict='initial_binding_context_field_conflict')
    schema = selection_schema(summary, descriptor)
    return ModelRequest(MODEL_ROLE, instructions(summary, ctx.settings), context,
                        strict_output_schema(schema, **TRANSPORT))


def _tool_call(name, selected, summary):
    """The tool call with what the tool needs of the assignment and of the received progress."""
    arguments = {**selected, 'permitted_committed_record_types': list(summary['permitted_committed_record_types'])}
    if name == 'progress_observe':
        return ToolCall(name, {**arguments, 'target_handle': summary['target_handle'],
                               'permitted_fields': list(summary['requested_fields'])})
    reference = selected['progress_ref']
    return ToolCall(name, {**arguments, 'snapshot': summary['progress_snapshots'].get(reference)
                           if reference in summary['monitor_received_progress_refs'] else None})


def action(response, summary, records, ctx):
    """An answer that cannot be made into a command gets a validity fix."""
    schema = selection_schema(summary, describe(summary, ctx))

    def problems(answer):
        try:
            decoded = decode_strict_output(answer, schema, **TRANSPORT)
        except ModelOutputError:
            return [{'at': [], 'rule': 'answer_does_not_parse'}]
        invalid = form_problems(decoded, schema)
        if not invalid and decoded['selection']['kind'] == 'tool' and decoded['selection']['tool'] != 'progress_observe':
            arguments = decoded['selection']['arguments']
            snapshots = summary['progress_snapshots']
            held = [ref for ref in summary['monitor_received_progress_refs'] if ref in snapshots]
            if arguments['progress_ref'] not in held:
                invalid.append(missing(['selection', 'arguments', 'progress_ref'], arguments['progress_ref'], held))
            elif decoded['selection']['tool'] == 'progress_log':
                windows = snapshots[arguments['progress_ref']]['log_windows']
                if arguments['log_index'] >= len(windows):
                    invalid.append(missing(['selection', 'arguments', 'log_index'], arguments['log_index'],
                                           range(len(windows))))
        return invalid

    response = valid_answer('decide', response, strict_output_schema(schema, **TRANSPORT), problems)
    selected = decode_strict_output(response, schema, **TRANSPORT)['selection']
    if selected['kind'] == 'monitor_dependency':
        return ChildCall('monitor', {'dependency_handle': selected['dependency_handle']})
    return _tool_call(selected['tool'], selected['arguments'], summary)
