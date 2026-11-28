"""The task: one selected action per unit: a progress tool (observe the assigned target, read a delivered
observation, read one retained log window) or one commissioned monitor for an exposed direct dependency.

Carried from the old ``task.py`` (``ProgressMonitoringTask``), ``task_decision.py``, ``task_instructions.py``,
``progress_operations.py`` (``ProgressOperations.catalog`` and ``execute``), ``decision_state.py`` and
``decision_inputs.py``; the old decision-exchange loop, the ``report_update`` the model wrote with each decision,
the wait (``waiting.py``, the ``wait`` action: it waited for pending child handles, which no longer exist) and the
report redelivery are not carried (README 3a, 3b R2, 3e). The task always offers a unit and never ends the
Episode: ``action`` accepts a progress tool at every decision, so a selection always names one; the commissioned monitor is offered only while the target exposes direct dependencies.

A tool call that breaks the assignment's limits (more fields than the assignment's ``requested_fields``, a
progress ref that was not received, a log window that does not exist) returns an ``invalid`` outcome, which is a
unit with its credit like any other (the old ``ContractError`` -> ``invalid`` outcome). ``action`` copies what a
tool needs of the assignment and of the received progress into the tool's arguments (a tool is handed no summary).

Settings this episode reads (``ctx.settings``): ``launch_instructions_directory`` and ``knowledge_library_directory``
(optional: the libraries whose context is shown to the model); ``cost`` and ``parameters``
(``yield_estimator.py``, which only checks them). Its accumulation controller (``ADAPTIVE_CONTROL``, ``items=None``)
takes no cost; after at least 8 units attempted and 4 observed it fits nano-graphrag's yield model, a unit is flat
when the upper bound of the expected next marginal (hypervolume) credit is at or below the adaptive gamma
(max(one-result resolution, 0.1 x median of recent productive credits)), and it stops after 4 flat units in a row;
with ``items=None`` no item count stops it.

BLOCKED-ON-JOB-SERVICE: observing the target is the old ``ProgressProvider.observe`` (``services.observe_progress``)
over A110's execution job provider; no service wraps it. ``_observe_progress`` names the service and the call it
wants and raises where it is reached. The description of the target the model is shown (``describe_progress_target``,
which may carry the ``selected_observation_schema`` of the optional ``native_operation``) is a recorded read of the
same service. Not found anywhere in the library, so used by name only: ``native_observation_options`` (old
``episode_bindings``: the ``native_operation`` argument turned into observation options), ``resource_information``
(old ``initial_information``), ``render_monitor_prompt`` (old ``decision_prompt_renderer``)."""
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
RESOURCE_ESTIMATE_GUIDANCE = ('resource_tool_estimates, when supplied, describe expected execution time and '
                              'configured resources for the declared execution classes. Use these expectations '
                              'with your own yield estimate and prior outcomes to choose useful work. A timing '
                              'experiment earns monitoring credit for timing information learned and updates '
                              'execution expectations. Missing history means duration is unknown. Job elapsed '
                              'time and the duration of an own monitoring action are distinct measurements.\n')
HOST_EXECUTION_GUIDANCE = 'Do not execute native provider tools. The host executes your selected action.\n'
MODEL_ROLE = 'REASONING'
TRANSPORT = {'open_records_as_text': True, 'argument_transport_error': 'monitor_argument_transport_not_carried'}


def _object(properties):
    return {'type': 'object', 'additionalProperties': False, 'required': list(properties), 'properties': properties}


_TEXT = {'type': 'string', 'minLength': 1}


def catalog(descriptor):
    """The tools offered for a target (old ``ProgressOperations.catalog``); ``descriptor`` is the target's
    description, whose ``selected_observation_schema`` may add the ``native_operation`` argument."""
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
    native = ('; the native_operation argument is turned into observation options by the old '
              'native_observation_options(arguments[\'native_operation\'], context), which is in no library module'
              if 'native_operation' in arguments else '')
    raise NotImplementedError(
        'BLOCKED-ON-JOB-SERVICE: job_access; wanted call: ctx.services[\'job_access\'].observe_progress('
        'arguments[\'target_handle\'], arguments[\'requested_fields\'], '
        'permitted_committed_record_types=arguments[\'permitted_committed_record_types\'], '
        'key=ctx.operation_key), returning the progress_snapshot of the observation, with the original '
        'identity of an unchanged observation (the old ProgressProvider.observe)' + native)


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
        # The exact byte window of the held artifact, read through custody (old: ``source.read`` of the registry).
        with ctx.store.open_artifact(window['artifact_ref']) as handle:
            handle.seek(window['start_byte'])
            text = handle.read(window['end_byte'] - window['start_byte']).decode('utf-8')
    return {'status': 'completed', 'kind': 'tool', 'record_refs': [], 'changed_record_refs': [],
            'progress_refs': [snapshot['progress_ref']],
            'result': {'source_ref': window['source_ref'], 'artifact_ref': window['artifact_ref'],
                       'start': window['start_byte'], 'end': window['end_byte'], 'text': text}}


TOOLS = {'progress_observe': progress_observe, 'progress_read': progress_read, 'progress_log': progress_log}


def selection_schema(summary, tools):
    """The closed decision form: one progress tool with its arguments, or one dependency monitor commission."""
    options = [_object({'kind': {'const': 'tool'}, 'tool': {'const': entry['name']},
                        'arguments': entry['input_schema']}) for entry in tools]
    handles = [row['handle'] for row in summary['monitor_direct_dependencies']]
    if handles:
        options.append(_object({'kind': {'const': 'monitor_dependency'}, 'dependency_handle': {'enum': handles}}))
    return _object({'selection': {'anyOf': options}})


def instructions(summary, settings):
    text = (goal_file.GOAL + '\n' + ACTION_BOUNDARY + CREDIT_COMPONENT_GUIDANCE + RESOURCE_ESTIMATE_GUIDANCE
            + HOST_EXECUTION_GUIDANCE)
    if summary['monitor_direct_dependencies']:
        text += ('You may commission an ordinary monitor (kind monitor_dependency) for one of the '
                 'monitor_direct_dependencies; the child returns the progress it delivered.\n')
    return text


def decide(summary, ctx):
    description = ctx.services['job_access'].read('describe_progress_target', summary['target_handle'])
    tools = catalog(description)
    context = {
        'goal': summary['monitor_goal'],
        'monitor_assignment': summary['monitor_assignment'],
        'monitor_target_description': description,
        'monitor_direct_dependencies': summary['monitor_direct_dependencies'],
        'monitor_received_progress_refs': summary['monitor_received_progress_refs'],
        'monitor_information_meaning': summary['monitor_information_meaning'],
        'tools': tools,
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
    schema = selection_schema(summary, tools)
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
    """An answer that cannot be made into a command gets a validity fix: the same command in a valid form."""
    description = ctx.services['job_access'].read('describe_progress_target', summary['target_handle'])
    schema = selection_schema(summary, catalog(description))

    def problems(answer):
        try:
            decoded = decode_strict_output(answer, schema, **TRANSPORT)
            invalid = form_problems(decoded, schema)
        except ModelOutputError:
            return [{'at': [], 'rule': 'answer_does_not_parse'}]
        if not invalid and decoded['selection']['kind'] == 'tool':
            arguments = decoded['selection']['arguments']
            at = ['selection', 'arguments']
            for field in arguments.get('requested_fields', []):
                if field not in summary['requested_fields']:
                    invalid.append(missing(at + ['requested_fields'], field, summary['requested_fields']))
            if 'progress_ref' in arguments:
                received = summary['monitor_received_progress_refs']
                if arguments['progress_ref'] not in received:
                    invalid.append(missing(at + ['progress_ref'], arguments['progress_ref'], received))
                elif 'log_index' in arguments and summary['progress_snapshots'].get(arguments['progress_ref']):
                    windows = summary['progress_snapshots'][arguments['progress_ref']]['log_windows']
                    if arguments['log_index'] >= len(windows):
                        invalid.append(missing(at + ['log_index'], arguments['log_index'], range(len(windows))))
        return invalid

    response = valid_answer('decide', response, strict_output_schema(schema, **TRANSPORT), problems)
    selected = decode_strict_output(response, schema, **TRANSPORT)['selection']
    if selected['kind'] == 'monitor_dependency':
        return ChildCall('monitor', {'dependency_handle': selected['dependency_handle']})
    return _tool_call(selected['tool'], selected['arguments'], summary)
