"""Credit: the leaf's own progress in lessening uncertainty, the share of the fields the form asked that this Episode's
records newly state (the library's ``organism_expectation_extraction.field_counts`` and ``newly_stated_share``; the field rule is
``organism_expectation_extraction.stated_fields``). A field is stated when a held record states it (its value is not
None: a field of the kind's form or of the identity block); it is newly stated by the first held record that states it,
and a record held twice (the same ref) is one record. Never bounded, clamped or rescaled. The weighing of the stated
fields belongs to the page, never to this leaf.

The page's gain of its expectation sheet stays the authoritative credit; this share is only the leaf's own progress."""
from gene_annotation_episode.episodic_workflow.episode_support.literature.forms.organism_expectation_extraction import (
    answer_schema, extraction_context, extraction_instructions, keep_leaf_records, newly_stated_share)
from gene_annotation_episode.episodic_workflow.episode_support.model_exchange.experimental_activity_evidence.action_transport import (
    generation_schema)
from gene_annotation_episode.episodic_workflow.episode_support.model_exchange.validity_fix import filled_form

TEXT = 'chunk'   # what the model is told it reads, and the context key of the text


def fill_expectation_form(store, arguments):
    """The start of credit assignment for one named kind: the model fills the kind's form (its entries, each with its
    identity block) from the chunk of ``arguments``, every entry is held as one leaf record through the scoped ``store``
    and the record refs are returned."""
    kind = arguments['kind']
    already_stated = arguments['already_stated_fields']
    answer = filled_form('credit_assignment',
                         extraction_instructions(kind, text=TEXT, continuing=bool(already_stated)),
                         extraction_context(kind, arguments['taxon_id'], arguments['chunk'], already_stated,
                                            arguments['not_yet_stated_fields'], text=TEXT),
                         generation_schema(answer_schema(kind, arguments['taxon_id'])), lambda answer: [])
    return keep_leaf_records(store, arguments, answer)


def credit(summary, records):
    return newly_stated_share(summary['counts'])


def max_potential(summary, records, action_type, arguments, ctx):
    """The most the credit can rise if ``action_type`` with ``arguments`` is taken as the next unit.

    The episode has one action, ``extract``, whatever its arguments: it holds one record for each entry of each kind the model named (none when it named none),
    and the credit is newly_stated / asked, the share of the asked fields that the held records state. That share is a
    fraction of the fields the form asked, so it never exceeds 1 (a field is counted once however many records state it, and
    the asked count of a record is at least the fields it states). A new record can therefore raise it only up to 1, so the
    most it can add is what is not yet earned, 1 - credit(summary, records), and no less than 0 once every asked field is
    stated. The bound is the same for every arguments (the answer is the model's, so no argument narrows it). Any other
    action type is not one this episode offers and cannot earn: 0."""
    if action_type != 'extract':
        return 0.0
    return max(0.0, 1.0 - credit(summary, records))
