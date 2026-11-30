"""Credit: the commissioned task's credit, ``credit_unit`` for the verified source of the original question (the old
``LiteratureTaskCredit`` rule for ``verified_source_leads``: one unit per verified source; revision, activity and repeated
reading earn nothing). The leaf has one source. It is verified when a chunk of it has been extracted and the population
route saved the perturbation sheet: the route authenticated every quotation of the sheet against the source's bytes
(``lead_source_refs``, ``messages/internal_summary.py``). Never bounded, clamped or rescaled here.

The start of the credit assignment is here: ``save_scoring_sheet`` takes the chunk that was read, asks the model to fill the
perturbation scoring form from it (the library's ``literature_leaf_extraction``: quotations only, every quotation found once
in the chunk), and saves the sheet through the population route over the store of the unit that calls it."""
from gene_annotation_episode.episodic_workflow.episode_support.literature.forms.perturbation_evidence.literature_leaf_extraction import (
    perturbation_extraction, quotation_problems, scoring_context, scoring_envelope, scoring_instructions, scoring_schema)
from gene_annotation_episode.episodic_workflow.episode_support.model_exchange.validity_fix import filled_form

from .goal import GOAL, ROLE

TEXT = 'chunk'   # what the model is told it reads, and the context key of the text


def save_scoring_sheet(chunk, page, offset, scope, assignment, proposed_annotation_ref, ctx):
    """Fill the scoring form from the chunk and save the perturbation sheet; return the route's outcome."""
    answer = filled_form('credit_assignment', scoring_instructions(TEXT), scoring_context(chunk, text=TEXT),
                         scoring_schema(), quotation_problems(chunk))
    envelope = scoring_envelope(answer, chunk, page=page, offset=offset, scope=scope, assignment=assignment,
                                proposed_annotation_ref=proposed_annotation_ref)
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
