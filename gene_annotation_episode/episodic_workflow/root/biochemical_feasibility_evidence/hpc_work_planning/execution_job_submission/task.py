"""The task: choose which permitted concrete execution request to commission on an explicit resource_id.

One unit is one route child commission (the child owns the iterative execution), offered only for a permitted
request without a usable handoff. The task never ends the Episode: only the yield controller stops it.

Submitting is the route child's: this episode calls no job service itself (``SERVICES = ()``); the services the
route children need are theirs."""
from episode_runtime import ChildCall, ModelRequest

from gene_annotation_episode.episodic_workflow.episode_support.instructions.launch_instructions import (
    LaunchInstructions)
from gene_annotation_episode.episodic_workflow.episode_support.model_exchange.validity_fix import (
    valid_answer)
from gene_annotation_episode.episodic_workflow.episode_support.model_exchange.strict_output import (
    decode_strict_output, strict_output_schema)
from gene_annotation_episode.episodic_workflow.episode_support.records.progress_views import time_accounting

from .goal import GOAL

CHILD_SLOTS = {
    'hpc_job_execution': 'biochemical_feasibility_evidence/hpc_work_planning/execution_job_submission/hpc_job_execution',
    'local_job_execution': 'biochemical_feasibility_evidence/hpc_work_planning/execution_job_submission/local_job_execution',
}
SLOT_OF_KIND = {'hpc': 'hpc_job_execution', 'local': 'local_job_execution'}
SERVICES = ()

# The old goal.LaunchGoal.instructions (replaces the default instructions: replaces_default_instructions).
INSTRUCTIONS = (
    'Choose which permitted concrete execution request to commission on an explicit resource_id. Timing '
    'information informs the choice. Preserve the original job, immutable inputs, '
    'constraints and pinned instructions. A resource child owns iterative execution in the shared loop. Receive '
    'its requested typed handoff; no infrastructure chooses an approach. Actual received usable handoff completes '
    'this launch endpoint with exact zero future credit.')
ANSWER_INSTRUCTIONS = (
    '\nAnswer with one selection: kind child with the resource_id of a permitted request that has no usable '
    'handoff yet (permitted_resource_ids) to commission its route child. The route child for a '
    'request is the one of its resource kind (hpc or local).')

CHILD_OPTIONS = {
    'hpc_job_execution': 'Commission the hpc route child for an hpc request: it executes the job on the PBS '
                         'resource with shell commands and returns the handoff to the actual job.',
    'local_job_execution': 'Commission the local route child for a local request: it executes the job locally '
                           'and returns the handoff to the actual job.'}
TRANSPORT = {'open_records_as_text': True,
             'argument_transport_error': 'execution_job_submission_argument_transport_unsupported'}


def pending(summary):
    """The permitted requests without a usable handoff: the ones a commission can still earn credit for."""
    return [resource_id for resource_id in summary['eligible'] if resource_id not in summary['handed_off_resource_ids']]


def action_schema(pending_ids):
    """The one selection the model answers: a permitted request without a handoff to commission."""
    return {'type': 'object', 'additionalProperties': False, 'required': ['selection'],
            'properties': {'selection': {'type': 'object', 'additionalProperties': False,
                                         'required': ['kind', 'resource_id'],
                                         'properties': {'kind': {'const': 'child'},
                                                        'resource_id': {'type': 'string',
                                                                        'enum': list(pending_ids)}}}}}


def _launch_instruction_context(settings, summary):
    """The run-frozen launch instruction library, when one is configured: its identity and the sections the
    commissioner selected."""
    directory = settings.get('launch_instructions_directory')
    if directory is None:
        return {}
    library = LaunchInstructions(directory)
    context = {'launch_instruction_library': library.context()}
    selected = library.materialize(summary.get('launch_instructions'))
    if selected is not None:
        context['selected_launch_instructions'] = selected
    return context


def decide(summary, ctx):
    context = {'goal': GOAL,
               'execution_assignment': {name: summary[name] for name in
                                        ('requests', 'immutable_input_versions', 'constraints')},
               'permitted_resource_ids': pending(summary),
               'execution_progress': {'handed_off_resource_ids': summary['handed_off_resource_ids'],
                                      'handoff_refs': summary['handoff_refs'],
                                      'commissioned': summary['commissioned']},
               'current_credit': summary['controller']['current_credit'],
               'completed_action_reports': summary['commissioned'],
               'child_options': CHILD_OPTIONS,
               'controller': summary['controller'],
               'time_accounting': time_accounting(ctx.clock.progress_time),
               **_launch_instruction_context(ctx.settings, summary)}
    if 'hpc_execution_job' in summary:
        context['hpc_execution_job'] = summary['hpc_execution_job']
    if 'launch_instructions' in summary:
        context['launch_instructions'] = summary['launch_instructions']
    return ModelRequest('REASONING', INSTRUCTIONS + ANSWER_INSTRUCTIONS, context,
                        strict_output_schema(action_schema(pending(summary)), **TRANSPORT))


def action(response, summary, records, ctx):
    """The model's answer is one selection; an answer that cannot be made into a command gets a validity fix."""
    schema = action_schema(pending(summary))
    decoded = valid_answer('decide', decode_strict_output(response, schema, **TRANSPORT), schema, lambda answer: [])
    resource_id = decoded['selection']['resource_id']
    return ChildCall(SLOT_OF_KIND[summary['requests'][resource_id]['resource_kind']], {'resource_id': resource_id})


TOOLS = {}
