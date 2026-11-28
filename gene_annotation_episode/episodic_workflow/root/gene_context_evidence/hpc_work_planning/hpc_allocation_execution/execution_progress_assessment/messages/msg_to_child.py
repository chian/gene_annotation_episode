"""The commission of a child monitor, carried from ``to_child_execution_progress_assessment.py``
(``prepare_dependency_request``): a monitor assignment whose target is one exposed direct dependency of this
monitor's own target and whose permitted committed record types do not exceed its own. The only child is this
episode's own kind (slot ``monitor``).

The refusal ``monitor_child_target_not_exposed_direct_dependency`` is kept as the error this function raises while
it builds the commission. The child's fields and record types are asked of the model here, limited to this
monitor's own. The parent selects the child's return fields it needs: the progress observation identities and
their snapshots."""
from episode_runtime import ChildMessage
from method_loop import episode_model

from gene_annotation_episode.episodic_workflow.episode_support.model_exchange.validity_fix import (
    FIX_INSTRUCTIONS, form_problems)
from gene_annotation_episode.episodic_workflow.episode_support.records.gene_context_evidence.domain import (
    ContractError, obj)

INSTRUCTIONS = ('Commission an ordinary monitor for one exposed direct dependency of the assigned target; '
                'requested_fields are the exposed fields it may observe and permitted_committed_record_types are '
                'the record types whose committed records it may return; neither may exceed your own.')


def _commission_schema(summary):
    return obj({'requested_fields': {'type': 'array', 'uniqueItems': True,
                                     'items': {'enum': list(summary['requested_fields'])}},
                'permitted_committed_record_types': {'type': 'array', 'uniqueItems': True,
                                                     'items': {'enum': list(summary['permitted_committed_record_types'])}}})


def msg_to_child(slot, arguments, summary):
    if slot != 'monitor':
        raise ValueError('monitor_child_slot_unknown:' + repr(slot))
    handle = arguments['dependency_handle']
    if handle not in [row['handle'] for row in summary['monitor_direct_dependencies']]:
        raise ContractError('monitor_child_target_not_exposed_direct_dependency')
    schema = _commission_schema(summary)
    context = {'dependency': next(row for row in summary['monitor_direct_dependencies'] if row['handle'] == handle),
               'target_handle': summary['target_handle'], 'own_requested_fields': summary['requested_fields'],
               'own_permitted_committed_record_types': summary['permitted_committed_record_types']}
    answer = episode_model().ask('message_to_child', INSTRUCTIONS, context, schema)
    invalid = form_problems(answer, schema)
    while invalid:
        answer = episode_model().ask('message_to_child', FIX_INSTRUCTIONS,
                                     {'your_answer': answer, 'invalid': invalid}, schema)
        invalid = form_problems(answer, schema)
    return ChildMessage(
        objective='Investigate which further exposed progress information is useful for the direct dependency '
                  + handle + ' of ' + summary['target_handle'] + '; no descendant traversal, fanout, cadence or '
                  'depth is prescribed.',
        message={'launch_instructions': summary['launch_instructions']},
        assignment={'version': 'monitor_assignment', 'target_handle': handle,
                    'requested_fields': list(answer['requested_fields']),
                    'known_progress_refs': [], 'permitted_committed_record_types': list(
                        answer['permitted_committed_record_types']),
                    'information_unit': summary['information_unit']},
        selection=('monitoring_progress_refs', 'monitoring_progress_snapshots'))
