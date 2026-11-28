"""Where the launch stands: the commissioner's launch assignment, what each commissioned route child returned,
the resources whose usable handoff is held and the controller's forecast (the old ``LaunchDecisionState`` and
``LaunchInternalSummary.decision_context``, as a pure function of the view).

A child unit's outcome is ``{'kind': 'child', 'slot', 'arguments': {'resource_id'}, 'report', ...}`` with the
report ``read_from_child`` made."""
from gene_annotation_episode.episodic_workflow.episode_support.records.progress_views import yield_table


def internal_summary(view):
    parent_input = view.parent_input
    commissioned, handed_off, handoff_refs = [], [], []
    for outcome in view.outcomes:
        report = outcome['report']
        commissioned.append({'resource_id': outcome['arguments']['resource_id'], 'slot': outcome['slot'],
                             'handoff_refs': report['handoff_refs'], 'completed': report['completed'],
                             'child_credit': report['child_credit'], 'child_finding': report['child_finding']})
        if report['handoff_refs']:
            handed_off.append(outcome['arguments']['resource_id'])
            handoff_refs.extend(report['handoff_refs'])
    initial = list(parent_input['handed_off_resource_ids'])
    summary = {**parent_input,
               'initial_handed_off_resource_ids': initial,
               'handed_off_resource_ids': list(dict.fromkeys([*initial, *handed_off])),
               'commissioned': commissioned,
               'handoff_refs': sorted(dict.fromkeys(handoff_refs)),
               'controller': yield_table(view.controller_state, forecast_unit='one commissioned job request')}
    return summary
