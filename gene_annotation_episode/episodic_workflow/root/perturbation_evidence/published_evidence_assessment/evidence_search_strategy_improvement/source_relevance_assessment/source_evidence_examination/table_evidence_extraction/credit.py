"""Credit: the commissioned task's credit, ``credit_unit`` for the verified source of the original question (the old
``LiteratureTaskCredit`` rule for ``verified_source_leads``: one unit per verified source; revision, activity and repeated
reading earn nothing). The leaf has one source. It is verified when a chunk of it has been extracted and the population
route saved the perturbation sheet: the route authenticated every quotation of the sheet against the source's bytes
(``lead_source_refs``, ``messages/internal_summary.py``). Never bounded, clamped or rescaled here.

The start of credit assignment is here too: ``perturbation_scoring`` asks the model, with the table, to fill the perturbation
form (the library's ``literature_leaf_extraction``: quotations only, every quotation found once in the table; the model is
told how a table states a value, ``READING``) and has the sheet saved through the population route over the custody-scoped
store. A refusal of the route is the unit's ``invalid`` outcome."""
from gene_annotation_episode.episodic_workflow.episode_support.literature.forms.perturbation_evidence.literature_leaf_extraction import (
    perturbation_extraction, quotation_problems, scoring_context, scoring_envelope, scoring_instructions, scoring_schema)
from gene_annotation_episode.episodic_workflow.episode_support.model_exchange.validity_fix import filled_form

from .goal import GOAL, ROLE

TEXT = 'table'   # what the model is told it reads, and the context key of the text
READING = (
    '\nThe table states a value in a cell: the value belongs to the row and the column the cell is in, so read each value '
    'with its row label and its column heading, and take its unit from the cell or, when the cell has none, from the '
    'heading of its column. A quotation is a span of the table text exactly as written; when the value alone occurs more '
    'than once, extend the quotation along its row until it occurs once.')


def perturbation_scoring(arguments, ctx):
    """Fill the perturbation form from the table of ``arguments`` with the model, and save the sheet of the filled form;
    return the route's outcome."""
    table = arguments['table']
    answer = filled_form('credit_assignment', scoring_instructions(TEXT, READING), scoring_context(table, text=TEXT),
                         scoring_schema(), quotation_problems(table))
    envelope = scoring_envelope(answer, table, page=arguments['page'], offset=arguments['offset'],
                                scope=arguments['scope'], assignment=arguments['literature_assignment'],
                                proposed_annotation_ref=arguments['proposed_annotation_ref'])
    return perturbation_extraction(envelope, ctx, ROLE, GOAL)



def credit(summary, records):
    return summary['task']['credit_unit'] * len(summary['lead_source_refs'])


def max_potential(summary, records, action_type, arguments, ctx):
    """The most the credit can rise if ``action_type`` is the next unit: the leaf has one source, so an ``extract`` can add
    at most the unit not yet earned, whatever its arguments (``credit_unit`` less the credit, no less than 0); any other
    action type is not offered and cannot earn: 0."""
    if action_type != 'extract':
        return 0.0
    return max(0.0, summary['task']['credit_unit'] - credit(summary, records))
