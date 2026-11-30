"""Where the head stands, as a pure function of the loop's view: the organism it is commissioned on (its taxon id, its
scientific name and its lineage), the commissions of the literature child it made (the focus kinds of each and the
head's credit after it), the row states of the expectation sheet it holds (those the latest commission returned, or the
states it was given before any), the finding code reads from them, the kinds no row holds yet and the controller
state."""
from gene_annotation_episode.episodic_workflow.episode_support.literature.forms.organism_expectation_extraction import (
    KINDS, organism)
from gene_annotation_episode.episodic_workflow.episode_support.literature.grading.organism_expectation_sheet import (
    expectation_gain, finding)
from gene_annotation_episode.episodic_workflow.episode_support.records.progress_views import yield_table


def internal_summary(view):
    parent = view.parent_input
    records = view.records
    taxon_id, given = parent['taxon_id'], parent['sheet_state_refs']
    children = [outcome for outcome in view.outcomes if outcome['kind'] == 'child']
    # The literature child returns the whole expectation sheet as it stands after it, starting from the states this
    # episode passed to it: the latest return is the current sheet. Before any commission returned, the sheet is the
    # one this episode was given.
    sheet_state_refs = children[-1]['report']['sheet_state_refs'] if children else given
    held = finding(records, sheet_state_refs, taxon_id)
    return {
        'taxon_id': taxon_id,
        # The organism the model is shown: its taxon id, its scientific name and the names of its lineage.
        'organism': organism(taxon_id),
        'scope': parent['scope'],
        'held_record_refs': sorted(records.refs()),
        # The commissions made, in order: the focus kinds of each and the head's credit after it (what the sheet the
        # commission returned has over the sheet the head was given).
        'commissions': [{'focus_kinds': outcome['arguments']['focus_kinds'],
                         'credit_after': expectation_gain(records, outcome['report']['sheet_state_refs'], given,
                                                          taxon_id)}
                        for outcome in children],
        'sheet_state_refs': sheet_state_refs,
        'given_sheet_state_refs': list(given),
        # The sheet as it stands: the finding code reads from the row states, and the kinds no row holds yet.
        'finding': held,
        'kinds_without_row': [kind for kind in KINDS if all(row['kind'] != kind for row in held['rows'])],
        'units_consumed': view.units_consumed,
        'action_yields': (None if view.controller_state is None
                          else yield_table(view.controller_state, forecast_unit='credit')),
    }
