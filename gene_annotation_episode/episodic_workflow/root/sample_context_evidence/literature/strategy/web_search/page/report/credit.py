"""Credit: the leaf's own progress, the share of the asked fields the held leaf records of all the windows newly state (the
library's ``organism_expectation_extraction.newly_stated_share`` over ``field_counts``: a field counts once, at the first record
that states it). Reading a window earns nothing by itself. Never clamped or rescaled. The page's gain of its expectation
sheet stays the authoritative credit."""
from gene_annotation_episode.episodic_workflow.episode_support.literature.forms.organism_expectation_extraction import (
    answer_schema, extraction_context, extraction_instructions, keep_leaf_records, newly_stated_share)
from gene_annotation_episode.episodic_workflow.episode_support.model_exchange.validity_fix import filled_form

TEXT = 'window'   # what the model is told it reads, and the context key of the text


def fill_expectation_form(store, arguments):
    """The start of credit assignment: the model fills the form of ``arguments['kind']`` (its entries, each with its
    identity block) from the window, quote-only, and every entry of the filled form is held as one leaf record of the
    window through the scoped ``store``. Returns the record refs."""
    kind = arguments['kind']
    already_stated = arguments['already_stated_fields']
    answer = filled_form('credit_assignment',
                         extraction_instructions(kind, text=TEXT, continuing=bool(already_stated)),
                         extraction_context(kind, arguments['taxon_id'], arguments['chunk'], already_stated,
                                            arguments['not_yet_stated_fields'], text=TEXT),
                         answer_schema(kind, arguments['taxon_id']), lambda answer: [])
    return keep_leaf_records(store, arguments, answer)


def credit(summary, records):
    return newly_stated_share(summary['counts'])


def max_potential(summary, records, action_type, arguments, ctx):
    """The most the credit can rise if ``action_type`` is the next unit: the share never exceeds 1, so an ``extract`` (of the
    next window) can add at most what is not yet earned (1 - credit, no less than 0) whatever its arguments; any other action
    type is not offered and cannot earn: 0."""
    if action_type != 'extract':
        return 0.0
    return max(0.0, 1.0 - credit(summary, records))
