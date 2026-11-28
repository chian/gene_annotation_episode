"""The commission of the source relevance assessment child (the search). The parent states what the child takes in its
own assignment: the search assignment ``search_assignment``: ONE search, ``search_query_ref``, the reference of a
record this episode wrote (the query text itself never travels: the child reads the record through custody and runs
the provider search for it), with the records that give the question its context, the commissioned literature task,
the proposed annotation, the A108 components the parent wants returned, the scope and the records the child reads.

Carried from the old ``to_child_source_relevance_assessment.py`` (child role ``literature_search``): the old child
assignment held the returned search results the model named; nano-graphrag's search receives a query, so it holds the
one query and the child runs the search itself. The old expanded return contract is the ``selection`` of fields now.

Records (decision T5, name every record the child reads): the written search, the question-context records, the
proposed annotation and the hypothesis and scope subjects the summary names, and the records the parent received for
the task.

Selection: this episode returns the commissioned task's answer, so it asks the child for the source-lead dispositions
and, when its own assignment requests A108 components, for the cells of the requested families.

A commission that is wrong (a selection the child does not declare, a search this episode did not write, a task the
child's form does not admit) raises in the child's form, in custody or here and fails the run: nothing here checks it."""
from episode_runtime import ChildMessage
from method_loop import episode_model

from gene_annotation_episode.episodic_workflow.episode_support.model_exchange.validity_fix import (
    FIX_INSTRUCTIONS, form_problems)
from gene_annotation_episode.episodic_workflow.episode_support.records.sample_context_evidence.domain import obj

from ..goal import GOAL

LEADS = 'literature_source_lead_dispositions'
GRADING_CELLS = 'literature_a108_grading_cells'
AGGREGATION_CELLS = 'literature_a108_aggregation_cells'
REQUESTED_GRADING = 'requested_a108_grading_components'
REQUESTED_AGGREGATION = 'requested_a108_aggregation_components'


def selected_fields(task, assignment):
    """The selectable fields of the child's return this commission wants."""
    selection = [LEADS]
    if assignment.get(REQUESTED_GRADING):
        selection.append(GRADING_CELLS)
    if assignment.get(REQUESTED_AGGREGATION):
        selection.append(AGGREGATION_CELLS)
    return tuple(selection)


OBJECTIVE = {'type': 'string', 'minLength': 1,
             'description': 'What the child should look for in the results of the search and why'}
OBJECTIVE_FORM = obj({'objective': OBJECTIVE})
OBJECTIVE_INSTRUCTIONS = ('Hand the search to the search child with the objective of its work: what the child should '
                          'look for in the results of the search and why.')


def objective(arguments, summary):
    """The sender's choice of what to ask the child to look for, filled by the model in the form of the commission."""
    context = {'goal': GOAL, 'literature_assignment': summary['literature_assignment'],
               'written_searches': summary['written_searches'], 'child_returns': summary['child_reports'],
               'search_query_ref': arguments['search_query_ref']}
    answer = episode_model().ask('message_to_child', OBJECTIVE_INSTRUCTIONS, context, OBJECTIVE_FORM)
    while True:
        rows = form_problems(answer, OBJECTIVE_FORM)
        if not rows:
            return answer['objective']
        answer = episode_model().ask('message_to_child', FIX_INSTRUCTIONS, {'your_answer': answer, 'invalid': rows},
                                     OBJECTIVE_FORM)


def msg_to_child(slot, arguments, summary):
    if slot != 'source_relevance_assessment':
        raise LookupError('no_such_child_slot:' + slot)
    assignment = summary['literature_assignment']
    child = {'version': 'search_assignment',
             'question_context_refs': assignment['question_context_refs'],
             'search_query_ref': arguments['search_query_ref'],
             'literature_task': summary['task'], 'proposed_annotation_ref': summary['proposed_annotation_ref'],
             **{name: assignment[name] for name in (REQUESTED_GRADING, REQUESTED_AGGREGATION)
                if assignment.get(name)},
             'scope': summary['scope'],
             'received_record_refs': list(dict.fromkeys([
                 arguments['search_query_ref'], *assignment['question_context_refs'],
                 summary['proposed_annotation_ref'], *summary['proposed_annotation_subject_refs'],
                 *summary['scope']['subject_refs'], *summary['received_record_refs']]))}
    return ChildMessage(objective=objective(arguments, summary), message={'scope': summary['scope']},
                        assignment=child, selection=selected_fields(summary['task'], assignment))
