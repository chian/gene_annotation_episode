"""Where the investigation stands, as a pure function of the loop's view: the assignment, the organism and the focus
kinds, the first page of the
episode's own record readings, the goal plan, the returns of the children commissioned (their credit and the rows of
their findings) and the sheet the latest return holds.

The strategy child is offered whenever the episode runs: it is handed this episode's objective only and writes its own
searches (nano-graphrag's run hands a strategy its objective), so this episode keeps no list of searches and no
papers."""
from gene_annotation_episode.episodic_workflow.episode_support.literature.forms.organism_expectation_extraction import (
    KINDS, organism)
from gene_annotation_episode.episodic_workflow.episode_support.literature.grading.organism_expectation_sheet import (
    finding)
from gene_annotation_episode.episodic_workflow.episode_support.records.own_outcomes import outcome_page
from gene_annotation_episode.episodic_workflow.episode_support.records.progress_views import yield_table

from ..goal import GOAL as PLANNING_QUESTION

OUTCOME_PAGE_SIZE = 8        # the number of the episode's own outcomes the model is shown
READ_TOOLS = ('state_query',)


def credit_binding(task_key, task):
    """The credit definition the model is shown: the episode's credit is the gain of the expectation sheet of the
    commissioned organism (``credit.py``)."""
    return {'task': task_key, 'credit_unit': task['credit_unit'],
            'unit': 'expectation_sheet_value_gain_of_the_commissioned_organism'}


def internal_summary(view):
    parent = view.parent_input
    literature, task = parent['literature'], parent['task']
    records = view.records
    children = [outcome for outcome in view.outcomes if outcome['kind'] == 'child']
    last = view.outcomes[-1] if view.outcomes else None
    assignment = {**literature, 'literature_task': task, 'taxon_id': parent['taxon_id'],
                  'focus_kinds': parent['focus_kinds']}
    # The strategy child returns the whole expectation sheet as it stands after it, starting from the states this
    # episode passed to it: the latest return is the current sheet. Before any child returned, the sheet is the one
    # this episode was given (the states its commissioner passed).
    sheet_state_refs = children[-1]['report']['sheet_state_refs'] if children else parent['sheet_state_refs']
    return {
        # What the investigation is for: the organism (its taxon id, its scientific name and the names of its lineage)
        # and the focus kinds of the commission, each with its plain line.
        'organism': organism(parent['taxon_id']),
        'focus_kinds': {kind: KINDS[kind] for kind in parent['focus_kinds']},
        'literature_assignment': assignment, 'literature': literature,
        'task': task, 'task_key': parent['task_key'], 'taxon_id': parent['taxon_id'],
        'scope': parent['scope'],
        'own_literature_outcomes': outcome_page(view.outcomes, offset=0, limit=OUTCOME_PAGE_SIZE,
                                                tools=READ_TOOLS, tool_of=lambda outcome: outcome.get('tool')),
        'literature_goal_plan': {'objective': view.goal.as_record()['objective'],
                                 'taxon_id': parent['taxon_id'],
                                 'commissioned_result': task,
                                 'progress_definition': credit_binding(parent['task_key'], task),
                                 'planning_question': PLANNING_QUESTION},
        'credit_binding': credit_binding(parent['task_key'], task),
        'held_record_refs': sorted(records.refs()),
        'last_local_outcome': (None if last is None else {'tool': last['tool'], 'outcome': last['outcome']}
                               if last['kind'] == 'tool' else {'slot': last['slot'], 'report': last['report']}),
        # The articles the pages of this episode's strategy children examined, passed to each later strategy child.
        'examined_article_refs': list(dict.fromkeys(ref for outcome in children
                                                    for ref in outcome['report']['examined_article_refs'])),
        'units_consumed': view.units_consumed,
        'action_yields': (None if view.controller_state is None
                          else yield_table(view.controller_state, forecast_unit='credit')),
        'child_returns': [{'slot': outcome['slot'], 'objective': outcome['message']['objective'],
                           'credit': outcome['report']['credit'], 'rows': outcome['report']['rows']}
                          for outcome in children],
        'sheet_state_refs': sheet_state_refs,
        'given_sheet_state_refs': list(parent['sheet_state_refs']),
        # The sheet as it stands: the finding code reads from the row states this episode holds.
        'finding': finding(records, sheet_state_refs, parent['taxon_id']),
    }
