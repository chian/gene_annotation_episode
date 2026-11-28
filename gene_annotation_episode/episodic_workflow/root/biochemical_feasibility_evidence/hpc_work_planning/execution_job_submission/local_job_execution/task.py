"""The task: the execution agent for the assigned job on the local resource.

The model writes the shell command; the episode's one tool, ``exec_command``, runs it on the local resource through
the ``job_access`` service and returns the receipt of the command (its actual result and the validations of the
original requirements it satisfied). The task always offers a unit and never ends the Episode: no stopping budget is
added; the yield controller stops it when the commissioned requirements are met or the forecast no longer pays for
another command.

BLOCKED-ON-JOB-SERVICE: the ``job_access`` service has no implementation yet (LAUNCH_MONITOR_EXTRACT_MECHANICS.md,
section 5 and "Not provided yet" item 4). The tool names it and calls it; it raises where the call is made. The
published ``PracticalReceiptInformation`` source of the old tool is not called either (BLOCKED-ON-STORE-ACCESS:
``records/practical_receipt_information.py`` reads ``store.db`` and the old runner's tables); the saved receipt is an
artifact the tool writes through ``ctx.store``.

Settings (``ctx.settings``): ``resources`` (the configured resources by resource id), ``initial_information`` (the
recorded inventory by resource id), ``coordinator_workspace``, ``launch_instructions_directory`` and
``tool_knowledge_directory``."""
import inspect
import json
from pathlib import PurePosixPath

from episode_runtime import ModelRequest, ToolCall

from gene_annotation_episode.episodic_workflow.episode_support.findings.biochemical_feasibility_evidence.terminal_scientific_evidence import (
    terminal_artifact_paths)
from gene_annotation_episode.episodic_workflow.episode_support.instructions.launch_instructions import (
    INSTRUCTIONS as LAUNCH_INSTRUCTIONS, LaunchInstructions)
from gene_annotation_episode.episodic_workflow.episode_support.jobs.local_execution.biochemical_feasibility_evidence.terminal_execution import (
    TerminalExecution)
from gene_annotation_episode.episodic_workflow.episode_support.model_exchange.validity_fix import (
    form_problems, valid_answer)
from gene_annotation_episode.episodic_workflow.episode_support.records.biochemical_feasibility_evidence.practical_execution_records import (
    canonical, digest)
from gene_annotation_episode.episodic_workflow.episode_support.records.progress_views import time_accounting
from gene_annotation_episode.episodic_workflow.episode_support.tools.metabolic_feasibility.native_flux_balance_bindings import (
    validate_flux_balance_bindings)
from gene_annotation_episode.episodic_workflow.episode_support.tools.tool_knowledge import (
    INSTRUCTIONS as KNOWLEDGE_INSTRUCTIONS, ToolKnowledge)

CHILD_SLOTS = {}
SERVICES = ('job_access',)

# The old ``operation_catalog('local')``: the one general capability.
EXEC_COMMAND = {
    'name': 'exec_command',
    'description': 'Execute the shell command you write on the assigned resource. Use normal shell/file tools to '
                   'inspect files, author scripts, prepare an environment, run software, or submit/observe the '
                   'actual job as needed. Returns its actual output and saved action receipt. workdir and env apply '
                   'to this command; select them explicitly on each action.',
    'input_schema': {'type': 'object', 'properties': {
        'cmd': {'anyOf': [{'type': 'string', 'minLength': 1},
                          {'type': 'array', 'minItems': 1, 'items': {'type': 'string', 'minLength': 1}}]},
        'workdir': {'type': 'string', 'minLength': 1},
        'target': {'type': 'string', 'enum': ['resource', 'coordinator'],
                   'description': 'Assigned resource (default), or local coordinator run directory for input-file '
                                  'work.'},
        'env': {'type': 'object', 'additionalProperties': {'type': 'string'}}},
        'required': ['cmd', 'workdir', 'env'], 'additionalProperties': False}}

# The old ``TerminalExecutionBehavior.instructions`` text, unchanged.
GOAL_INSTRUCTION = (
    "You are the execution agent for the actual job and resource assigned below. Use exec_command to write and run "
    "the shell code needed for that job. Choose scripts, environment preparation, software invocation and recovery "
    "from the actual resource instructions and observed results. No sequence of setup or job-stage operations is "
    "prescribed. Preserve the caller's scientific inputs, desired outputs and acceptance criteria. Historical "
    "inventory is context, not proof of present usability. Each command is one ordinary episode action: its actual "
    "result and earned credit enter the iterator, including failure or zero progress. Host bookkeeping records "
    "command versions and actual native job identities; do not maintain a parallel receipt ledger. If a submission "
    "outcome is uncertain, investigate that original submission rather than create a duplicate. Use the provided "
    "resource-specific instructions, account, storage and existing authentication route. workdir and env apply to "
    "the selected command only. target=resource runs on the assigned resource; target=coordinator runs in the local "
    "run directory for supplied-input and transport work. Both are ordinary journaled actions; resource computation "
    "belongs on its actual allocation. For coordinator-side transfers, execution_resource.ssh_argv, when present, is "
    "the exact configured transport prefix. Append the remote shell command as its final argument and preserve "
    "stdin. The supplied configuration gives the existing connection details. target=resource uses that transport "
    "directly. The episode iterator decides continuation from credit; add no stopping budget.")
ANSWER_INSTRUCTION = (
    ' Answer with tool exec_command and its operands as one JSON object in arguments_json: cmd, workdir, env and, '
    'optionally, target.')
RESOURCE_KEYS = ('kind', 'policy', 'account', 'ssh_argv', 'python_executable', 'scheduler')
HANDOFF_STATUSES = ('submitted', 'running', 'completed')


def _resource_configuration(settings, assignment):
    """The configured local resource of this assignment (old ``NativeConfiguration.__init__`` checks of one
    resource: the resource is local, and its native flux-balance bindings are valid)."""
    configuration = settings['resources'][assignment['resource_id']]
    if configuration.get('kind') != 'local':
        raise ValueError('execution_resource_kind_conflict')
    if 'native_flux_balance' in configuration:
        validate_flux_balance_bindings(configuration['native_flux_balance'])
    return configuration


def _operations(settings, assignment):
    """The local transport's own validation of the assignment and of an action (old ``TerminalExecution``); a
    configuration or assignment it refuses raises and fails the run: it is not a model answer."""
    operations = TerminalExecution(_resource_configuration(settings, assignment),
                                   coordinator_workspace=settings['coordinator_workspace'],
                                   artifact_selector=terminal_artifact_paths)
    operations.validate_assignment(assignment)
    return operations


def _handoff(receipt):
    """Whether the command handed the requested job off (the old returnable practical receipt)."""
    job = receipt['outcome']['facts'].get('requested_job')
    return bool(job is not None and job['handoff'] is not None and job['status'] in HANDOFF_STATUSES)


async def exec_command(arguments, ctx):
    """Run the selected command through ``job_access`` and keep its receipt as a record the Episode holds.

    The service executes once per ``ctx.operation_key`` and reports a failed command as a receipt, as the old
    ``TerminalExecutionBehavior.execute`` did (begin the intent, run, finalize the scientific command proof, assess
    the validations of the original requirements, finish the receipt)."""
    service = ctx.services['job_access']
    if not hasattr(service, 'exec_command'):
        raise NotImplementedError('BLOCKED-ON-JOB-SERVICE: job_access.exec_command(assignment, arguments, *, key); '
                                  'wanted call: await ctx.services["job_access"].exec_command('
                                  'arguments["assignment"], arguments["arguments"], key=ctx.operation_key)')
    reply = service.exec_command(arguments['assignment'], arguments['arguments'], key=ctx.operation_key)
    if inspect.isawaitable(reply):
        reply = await reply
    receipt = reply['receipt']
    receipt_ref = ctx.store.artifact(canonical(receipt), 'application/json')
    return {'status': 'completed', 'receipt': receipt, 'receipt_ref': receipt_ref,
            'operation_ref': digest(ctx.operation_key), 'handoff': _handoff(receipt)}


TOOLS = {'exec_command': exec_command}


def _resource(settings, assignment):
    """The old ``_resource_information``: the configured resource and the recorded inventory (context only)."""
    configuration = _resource_configuration(settings, assignment)
    return {'resource_kind': 'local', 'workspace': configuration['workspace'],
            **{name: configuration[name] for name in RESOURCE_KEYS if name in configuration},
            'inventory_snapshot': settings['initial_information'].get(assignment['resource_id'])}


def _capabilities(settings, assignment):
    """The old ``execution_capabilities`` and ``initial_decision_context`` for this resource: configured operation
    availability, with no deployment or authentication probe."""
    configuration = _resource_configuration(settings, assignment)
    if configuration.get('native_flux_balance'):
        # old: native_flux_balance_tool_info.flux_balance_tool_contracts(...), in no place now
        raise NotImplementedError('unplaced:flux_balance_tool_contracts')
    return {'resource_id': assignment['resource_id'], 'resource_kind': 'local', 'availability': 'unknown',
            'tool_names': [EXEC_COMMAND['name']],
            **{name: configuration[name] for name in ('workspace', 'policy', 'account', 'python_executable')
               if name in configuration},
            'inventory_snapshot': settings['initial_information'].get(assignment['resource_id'])}


def _instructions(settings, assignment):
    library = LaunchInstructions(settings['launch_instructions_directory'])
    text = GOAL_INSTRUCTION
    selected = library.for_resource(_resource_configuration(settings, assignment))
    if selected:
        text += '\nResource instructions supplied from the frozen library:\n' + '\n\n'.join(
            section['text'] for section in selected['sections'])
    return text + KNOWLEDGE_INSTRUCTIONS + LAUNCH_INSTRUCTIONS + ANSWER_INSTRUCTION, library


def _task_text(summary):
    """The old selected-execution presentation, over this episode's own summary: the assignment, what the commands
    did so far and the verified completion."""
    parts = ['TASK', '', 'Execute the assigned job on the local resource.', '', 'Assignment', '',
             json.dumps(summary['assignment'], indent=1, sort_keys=True)]
    if summary['selected_execution_task'] is not None:
        parts.extend(['', 'Selected execution task', '',
                      json.dumps(summary['selected_execution_task'], indent=1, sort_keys=True)])
    if summary['commands']:
        parts.extend(['', 'Commands run so far', '', json.dumps(summary['commands'], indent=1, sort_keys=True)])
    parts.extend(['', 'Progress', '', json.dumps({'execution_progress': summary['execution_progress'],
                                                  'execution_completion': summary['execution_completion']},
                                                 indent=1, sort_keys=True)])
    return '\n'.join(parts)


def _output_schema():
    return {'type': 'object', 'additionalProperties': False, 'required': ['tool', 'arguments_json'],
            'properties': {'tool': {'enum': ['exec_command']},
                           'arguments_json': {'type': 'string',
                                              'description': 'The exec_command operands as one JSON object: '
                                                             + json.dumps(EXEC_COMMAND['input_schema'],
                                                                          sort_keys=True)}}}


def decide(summary, ctx):
    """One command: the model chooses it from the assignment, the resource, the commands run and their credit."""
    settings = ctx.settings
    assignment = summary['assignment']
    instructions, library = _instructions(settings, assignment)
    selected = library.materialize(assignment.get('launch_instructions'))
    knowledge = ToolKnowledge(settings['tool_knowledge_directory'])
    context = {'task': _task_text(summary), 'execution_assignment': assignment,
               'execution_resource': _resource(settings, assignment),
               'execution_resource_capabilities': [_capabilities(settings, assignment)],
               'execution_initial_information': settings['initial_information'],
               'coordinator_workspace': settings['coordinator_workspace'],
               'execution_progress': summary['execution_progress'],
               'execution_completion': summary['execution_completion'], 'commands': summary['commands'],
               'launch_instruction_library': library.context(), 'tool_knowledge': knowledge.context(),
               'selected_launch_instructions': selected, 'controller': summary['controller'],
               'time_accounting': time_accounting(ctx.clock.progress_time)}
    if summary['selected_execution_task'] is not None:
        context['selected_execution_task'] = summary['selected_execution_task']
    return ModelRequest('REASONING', instructions, context, _output_schema())


def action(response, summary, records, ctx):
    """The one command the answer selects: exec_command with the operands as given. An answer that cannot be made
    into a command is first made valid: the same command in a valid form."""
    _operations(ctx.settings, summary['assignment'])

    def problems(answer):
        try:
            arguments = json.loads(answer['arguments_json'])
        except json.JSONDecodeError:
            return [{'at': ['arguments_json'], 'rule': 'answer_does_not_parse'}]
        invalid = [{'at': ['arguments_json'] + row['at'], 'rule': row['rule']}
                   for row in form_problems(arguments, EXEC_COMMAND['input_schema'])]
        if invalid:
            return invalid
        target = arguments.get('target', 'resource')
        coordinator = ctx.settings['coordinator_workspace']
        if target == 'coordinator' and coordinator is None:
            invalid.append({'at': ['arguments_json', 'target'], 'rule': 'target_unavailable',
                            'choose_from': ['resource']})
        else:
            root = coordinator if target == 'coordinator' else _resource_configuration(
                ctx.settings, summary['assignment'])['workspace']
            path = PurePosixPath(arguments['workdir'])
            if not path.is_absolute() or '..' in path.parts or not path.is_relative_to(root):
                invalid.append({'at': ['arguments_json', 'workdir'], 'rule': 'workdir_outside_workspace',
                                'choose_from': [str(root)]})
        commands = [arguments['cmd']] if isinstance(arguments['cmd'], str) else arguments['cmd']
        if any('\x00' in value for value in commands):
            invalid.append({'at': ['arguments_json', 'cmd'], 'rule': 'text_has_nul'})
        if any(not key or '=' in key or '\x00' in key or '\x00' in value for key, value in arguments['env'].items()):
            invalid.append({'at': ['arguments_json', 'env'], 'rule': 'environment_name_or_value_not_valid'})
        return invalid

    response = valid_answer('decide', response, _output_schema(), problems)
    arguments = json.loads(response['arguments_json'])
    return ToolCall('exec_command', {'arguments': arguments, 'assignment': summary['assignment']})
