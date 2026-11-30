"""Where the investigation stands, as a pure function of the loop's view: the assignment, the organism and the focus
kinds, the provider search run for the query handed over, the hits of its result list and Jev's measurement of them, the
pages commissioned (their credit and the rows of their findings) and the sheet the latest page holds.

The search step's Jev measurement (nano-graphrag ``web_search_binding``: ``assess_page_candidate`` and
``SearchPageProposer``): the assignment names ONE query (``search_query_ref``: a record of the strategy that holds a
provider search request, read through custody); code runs it (the ``run_search`` unit, the operation of
``public.literature.search``) and the retained Europe PMC search response it returns is the result list. A search
result is ONE HIT of that list: its PMCID, provider rank (its position among the distinct publications of the list),
title and a description (journal, year and the abstract the provider returned). Two hits of the same publication are one
result, and an article a page has examined (``examined_article_refs`` of the assignment: the articles the pages of
earlier runs examined and returned, plus this episode's own pages) is not a result any more. ``jev_search_goal`` is the
immutable Search Goal Jev measures them against (the runner's goal record of this episode, as nano-graphrag's
``goal.as_record()``, with the commissioned task, the focus kinds with their plain lines and the organism);
``search_assessment_ref`` is the
assessment the automatic ``assess_search_results`` unit holds, and ``search_planner_context`` is that assessment over the
unprocessed results only with the measured outcomes of the prior pages (``prior_page_outcomes``).

The model picks an unprocessed hit; code obtains its paper (``fetch_search_hit``, the operation of
``public.literature.read``; an article already held is opened without a new fetch) and, when that completed,
commissions the page on the paper (``pending_page``). A hit is done by its pick; a hit whose fetch failed is reported in
``hit_fetches`` with the provider status and is never opened."""
import json

from gene_annotation_episode.episodic_workflow.episode_support.literature.forms.organism_expectation_extraction import (
    KINDS, organism)
from gene_annotation_episode.episodic_workflow.episode_support.literature.grading.organism_expectation_sheet import (
    finding)
from gene_annotation_episode.episodic_workflow.episode_support.literature.readers.search_result_assessment import (
    article_sources, hit_candidate, ranked_hits, search_planner_context, source_kind)
from gene_annotation_episode.episodic_workflow.episode_support.records.own_outcomes import outcome_page
from gene_annotation_episode.episodic_workflow.episode_support.records.progress_views import yield_table

from ..goal import BINDING_PATH, PLANNING_QUESTION, RESULT, UNIT

OUTCOME_PAGE_SIZE = 8        # the number of the episode's own outcomes the model is shown
UNITS = ('run_search', 'assess_search_results', 'fetch_search_hit')
RUN_SEARCH = 'run_search'
ASSESS = 'assess_search_results'
FETCH = 'fetch_search_hit'


def credit_binding(task_key, task):
    """The credit definition the model is shown: the episode's credit is the gain of the expectation sheet of the
    commissioned organism (``credit.py``)."""
    return {'task': task_key, 'credit_unit': task['credit_unit'],
            'unit': 'expectation_sheet_value_gain_of_the_commissioned_organism'}


def search_run(outcomes):
    """Whether the provider search of this episode's query has run: a ``run_search`` unit was made."""
    return any(outcome['kind'] == 'tool' and outcome['tool'] == RUN_SEARCH for outcome in outcomes)


def next_search(parent, outcomes):
    """The query code runs next (nano-graphrag ``web_search_binding``: the search level runs the provider search for the
    query it was handed): the one query of the assignment while no ``run_search`` unit was made; None after."""
    return None if search_run(outcomes) else parent['search']['search_query_ref']


def result_response(outcomes):
    """The retained search response the search this episode ran returned (the sources its unit produced)."""
    return list(dict.fromkeys(ref for outcome in outcomes
                              if outcome['kind'] == 'tool' and outcome['tool'] == RUN_SEARCH
                              for ref in outcome['outcome']['record_refs']))


def consumed_results(outcomes):
    """The search results picked, in the order picked (nano-graphrag ``web_search_binding``: a result taken up is done
    and no longer offered): the hits this episode fetched, whether the fetch completed or failed."""
    return list(dict.fromkeys(outcome['arguments']['arguments']['hit'] for outcome in outcomes
                              if outcome['kind'] == 'tool' and outcome['tool'] == FETCH))


def search_hits(response_refs, records):
    """The distinct hits of the result list the search this episode ran returned, each with its provider rank
    (``ranked_hits``). A result list that is not a retained search response fails."""
    contents = []
    for ref in response_refs:
        source = records.get(ref)
        if source_kind(source) != 'search_response':
            raise ValueError('search_result_is_not_a_search_response:' + ref)
        contents.append(records.get_artifact(source['artifact_ref']))
    return ranked_hits(contents)


def hit_fetches(outcomes):
    """What each fetch of a hit came to, for the model: the hit, the unit's status and, when the provider refused,
    its status code; a hit whose fetch did not complete is never opened."""
    return [{'hit': outcome['arguments']['arguments']['hit'], 'status': outcome['outcome']['status'],
             'provider_status': (outcome['outcome']['feedback'] or {}).get('code')}
            for outcome in outcomes if outcome['kind'] == 'tool' and outcome['tool'] == FETCH]


def page_of(records, source_ref):
    """The page the child is commissioned on, from the source record alone: its text representation when the source
    holds one, else its original bytes, with that representation's artifact; no earlier delivery is held for a source
    the search just returned. The model does not type any of these."""
    source = records.get(source_ref)
    representation = 'text' if source.get('text_ref') is not None else 'original'
    return {'source_ref': source_ref, 'representation': representation,
            'artifact_ref': source['text_ref' if representation == 'text' else 'artifact_ref'],
            'prior_delivery_refs': []}


def pending_page(last, records):
    """The page commission code makes straight after a fetch that completed: the paper that was fetched for the hit the
    model picked; None at every other point."""
    if last is None or last['kind'] != 'tool' or last['tool'] != FETCH or last['outcome']['status'] != 'completed':
        return None
    return {'hit': last['arguments']['arguments']['hit'],
            'page': page_of(records, last['outcome']['result']['source_ref'])}


def search_goal(view, task, task_key, commissioned, focus_kinds):
    """The immutable Search Goal Jev measures every result against (nano-graphrag: ``EpisodeGoal.for_grain(search_grain,
    parent=strategy goal, objective=...)`` and ``goal.as_record()``). The runner already built this episode's goal as
    the child of its commissioner's goal with the commission's objective (``view.goal``); its record is carried as it is
    (goal id, parent goal id, objective, result contract, root task context), with this episode's grain (binding path,
    unit, result), what the commission requests (the commissioned task and the focus kinds, each with its plain line:
    a statement of one of these kinds about the genome) and the subject the statements are about (the organism: its
    taxon id, its scientific name and the names of its lineage)."""
    return {**view.goal.as_record(), 'grain': {'binding_path': BINDING_PATH, 'unit': UNIT, 'result': RESULT},
            'requested_results': {'task_key': task_key, 'task_kind': task['kind'], 'focus_kinds': focus_kinds},
            'subject': commissioned}


def prior_page_outcomes(children, ranks):
    """The compact measured outcome of each page, in the order commissioned (nano-graphrag ``record_page_outcome``): the
    result it was handed and its provider rank, how it ended, its units, its credit and the number of rows of the sheet
    after it."""
    return [{'result_id': outcome['arguments']['hit'], 'provider_rank': ranks.get(outcome['arguments']['hit']),
             'ended_by': outcome['completion']['ended_by'],
             'units_consumed': outcome['completion']['units_consumed'], 'credit': outcome['report']['credit'],
             'sheet_rows': len(outcome['report']['rows'])}
            for outcome in children]


def internal_summary(view):
    parent = view.parent_input
    search, task = parent['search'], parent['task']
    records = view.records
    children = [outcome for outcome in view.outcomes if outcome['kind'] == 'child']
    # The input list (nano-graphrag's input-list paradigm): the hits of the result list of the query, in the order the
    # search returned them, that this episode has not picked and whose article no page has examined (a page of an
    # earlier run, named by ``examined_article_refs`` of the assignment, or a page of this episode). A hit picked is
    # done; the list shrinks by one per hit picked, and once it is empty no hit is offered (``task.offered_actions``).
    # The yield estimator does not pass it as items (``items=None``), so an empty list ends no episode: the
    # accumulation controller (``ADAPTIVE_CONTROL``, no cost) stops after the control's ``streak_length`` flat units in
    # a row (expected next credit's upper bound at or below the adaptive gamma, once the control's ``window_size``
    # attempted, ``subsample_size`` observed).
    consumed = consumed_results(view.outcomes)
    hits = search_hits(result_response(view.outcomes), records)
    examined = set(parent['examined_article_refs']) | {outcome['arguments']['page']['source_ref']
                                                      for outcome in children}
    held = article_sources(records)
    candidates = [hit_candidate(hit) for hit in hits if not examined.intersection(held.get(hit['pmcid'], ()))]
    input_list = [item['result_id'] for item in candidates if item['result_id'] not in consumed]
    # Jev's measurement of the search results (nano-graphrag ``SearchPageProposer``): held once by the automatic
    # ``assess_search_results`` unit; the planner sees it for the unprocessed results only.
    assessed = [outcome for outcome in view.outcomes if outcome['kind'] == 'tool' and outcome['tool'] == ASSESS]
    assessment_ref = assessed[-1]['outcome']['assessment_ref'] if assessed else None
    assessment = None if assessment_ref is None else json.loads(records.get_artifact(assessment_ref))
    page_outcomes = prior_page_outcomes(children, {hit['pmcid']: hit['provider_rank'] for hit in hits})
    last = view.outcomes[-1] if view.outcomes else None
    # The organism the model and Jev are shown (its taxon id, its scientific name and the names of its lineage) and the
    # focus kinds of the commission, each with its plain line.
    commissioned = organism(parent['taxon_id'])
    focus_kinds = {kind: KINDS[kind] for kind in parent['focus_kinds']}
    assignment = {**search, 'literature_task': task, 'taxon_id': parent['taxon_id'],
                  'focus_kinds': parent['focus_kinds']}
    # The page child returns the whole expectation sheet as it stands after it, starting from the states this episode
    # passed to it: the latest page's states are the current sheet. Before any page returned, the sheet is the one this
    # episode was given (the states its commissioner passed).
    sheet_state_refs = children[-1]['report']['sheet_state_refs'] if children else parent['sheet_state_refs']
    return {
        'literature_assignment': assignment, 'search': search,
        'task': task, 'task_key': parent['task_key'], 'taxon_id': parent['taxon_id'],
        'organism': commissioned, 'focus_kinds': focus_kinds,
        'scope': parent['scope'],
        'own_literature_outcomes': outcome_page(view.outcomes, offset=0, limit=OUTCOME_PAGE_SIZE,
                                                tools=UNITS, tool_of=lambda outcome: outcome.get('tool')),
        'literature_goal_plan': {'objective': view.goal.as_record()['objective'],
                                 'taxon_id': parent['taxon_id'],
                                 'commissioned_result': task,
                                 'progress_definition': credit_binding(parent['task_key'], task),
                                 'planning_question': PLANNING_QUESTION},
        'credit_binding': credit_binding(parent['task_key'], task),
        'held_record_refs': sorted(records.refs()),
        'last_local_outcome': (None if last is None else {'tool': last['tool'], 'outcome': last['outcome']}
                               if last['kind'] == 'tool' else {'slot': last['slot'], 'report': last['report']}),
        'input_list': input_list, 'consumed_inputs': consumed,
        'hit_fetches': hit_fetches(view.outcomes), 'pending_page': pending_page(last, records),
        'pending_search': next_search(parent, view.outcomes),
        'examined_article_refs': [outcome['arguments']['page']['source_ref'] for outcome in children],
        'search_result_candidates': candidates,
        'jev_search_goal': search_goal(view, task, parent['task_key'], commissioned, focus_kinds),
        'search_assessment_ref': assessment_ref,
        'prior_page_outcomes': page_outcomes,
        'search_planner_context': (None if assessment is None
                                   else search_planner_context(assessment, input_list, page_outcomes)),
        'units_consumed': view.units_consumed,
        'action_yields': (None if view.controller_state is None
                          else yield_table(view.controller_state, forecast_unit='credit')),
        'child_returns': [{'slot': outcome['slot'], 'credit': outcome['report']['credit'],
                           'rows': outcome['report']['rows']}
                          for outcome in children],
        'sheet_state_refs': sheet_state_refs,
        'given_sheet_state_refs': list(parent['sheet_state_refs']),
        # The sheet as it stands: the finding code reads from the row states this episode holds.
        'finding': finding(records, sheet_state_refs, parent['taxon_id']),
    }
