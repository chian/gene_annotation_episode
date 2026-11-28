"""The commissions of the three resource children (old ``to_child_api_resource_work_execution.py``,
``to_child_hpc_resource_work_execution.py``, ``to_child_local_resource_work_execution.py``; the three files differed
only in their docstring).

The old request carried: a child goal refining this goal (``objective`` here, chosen by the model in its child
action), a message with ``scope`` and ``initial_report``, the ``job_assignment`` and ``episode_assignment`` (the
launch assignment with this episode's own pinned launch instructions, which the child retains), an optional
``gene_context_evidence`` payload (it was evaluated and discarded), the report contract (now the selection of the
child's declared return fields) and the knowledge inheritance (custody now: every record the child reads is named
in its assignment). Every launch field keeps its old name. The parent writes what each child's own form takes; a
commission the child's form does not admit fails there (nothing is checked here)."""
from episode_runtime import ChildMessage
from method_loop import episode_model

from gene_annotation_episode.episodic_workflow.episode_support.model_exchange.validity_fix import (
    FIX_INSTRUCTIONS, form_problems, missing)
from gene_annotation_episode.episodic_workflow.episode_support.records.hpc.resource_records import (
    SELECTION_SCHEMA, obj)

LAUNCH_FIELDS = ('version', 'job_request', 'immutable_input_versions', 'constraints', 'software_knowledge_refs',
                 'resource_knowledge_refs')
RESOURCE_KINDS = {'launch_api': 'api', 'launch_local': 'local', 'launch_hpc': 'hpc'}
# The return fields every commission selects: the old fact sources and the field that carries their records.
BASE_SELECTION = ('execution_handoff', 'execution_handoffs', 'execution_handoff_refs')
# What each child declares as selectable beyond the facts every commission selects.
EXTRA_FACTS = {'launch_api': ('adapter_facts',), 'launch_local': ('adapter_facts',),
               'launch_hpc': ('adapter_facts',)}
OPEN_RECORD = {'type': 'object'}
INSTRUCTIONS = ('Fill the commission of the resource child: an objective, the chosen resource_selection taken from '
                'resource_capabilities, and an initial_report. A commissioned child completes inside that unit; '
                'its finding and execution handoffs are in the outcome. Its execution handoffs are the facts this '
                'episode returns.\n')


def _schema(slot):
    fields = {'objective': {'type': 'string', 'minLength': 1}, 'resource_selection': SELECTION_SCHEMA,
              'initial_report': OPEN_RECORD}
    if slot in EXTRA_FACTS:
        fields['facts'] = {'type': 'array', 'items': {'type': 'string', 'enum': list(EXTRA_FACTS[slot])}}
    return obj(fields)


def _problems(answer, schema, capabilities):
    rows = form_problems(answer, schema)
    if not rows:
        selected = answer['resource_selection']
        rows = [missing(['resource_selection', name], selected[name], {value[name] for value in capabilities})
                for name in ('resource_id', 'kind') if selected[name] not in {value[name] for value in capabilities}]
    return rows


def _filled(slot, arguments, summary):
    schema = _schema(slot)
    context = {'slot': slot, 'kind': RESOURCE_KINDS[slot], 'scope': summary['scope'],
               'resource_capabilities': arguments['resource_capabilities']}
    answer = episode_model().ask('message_to_child', INSTRUCTIONS, context, schema)
    invalid = _problems(answer, schema, arguments['resource_capabilities'])
    while invalid:
        answer = episode_model().ask('message_to_child', FIX_INSTRUCTIONS,
                                     {'your_answer': answer, 'invalid': invalid}, schema)
        invalid = _problems(answer, schema, arguments['resource_capabilities'])
    return answer


def msg_to_child(slot, arguments, summary):
    if slot not in RESOURCE_KINDS:
        raise LookupError('resource_child_slot_not_owned_by_launch:' + slot)
    filled = _filled(slot, arguments, summary)
    assignment = summary['assignment']
    commission = {name: assignment[name] for name in LAUNCH_FIELDS}
    commission['resource_selection'] = filled['resource_selection']
    if assignment['launch_instructions'] is not None:
        commission['launch_instructions'] = assignment['launch_instructions']
    commission.update(scope=summary['scope'], scope_refs=list(summary['scope_refs']),
                      input_refs=list(summary['input_refs']), completion_target=summary['completion_target'])
    selection = tuple(dict.fromkeys([*BASE_SELECTION, *filled.get('facts', ())]))
    return ChildMessage(objective=filled['objective'],
                        message={'scope': summary['scope'], 'initial_report': filled['initial_report']},
                        assignment=commission, selection=selection)
