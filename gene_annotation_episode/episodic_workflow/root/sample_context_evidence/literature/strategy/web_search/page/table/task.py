"""The task: the leaf extraction of ONE table region (a byte window of a source that holds a table), for the organism the arm is commissioned on. The page has not read the table, so the commission names the organism (``taxon_id``), not a
kind. At each decision the model NAMES the kinds of statement about a genome the table makes for that organism, from the fixed list (each shown with
its plain line) or none (the library's ``kind_request`` and ``kind_call``). The unit, ``extract``, then has the model
fill the named kind's form with its identity block, quote-only, through this episode's ``credit.fill_expectation_form``; code holds the immutable
leaf record, which carries the kind named. A table for which no kind is named is done without a record. The leaf extraction is the
library's (``organism_expectation_extraction``), called with this episode's pieces: the text is called the table (``TEXT``) and
the model is told how a table states a value (``READING``). The leaf weighs nothing: the page turns the leaf
records of its chunk, table and report children into statements of its sheet.

The selection is a byte window only. The expectation ref is ``kind:source:offset-end`` of
the window, and ``kind:key:source:offset-end`` for a kind with a sub-key. The window is the leaf's one input unit (``input_list``): it is named and extracted once and then consumed
(nano-graphrag's selected table region), never offered again. The naming and the fill are the model calls of one unit, so
the item is one unit and the yield estimator's item count is the table regions to do. Every kind the table region states is
named and filled within the one unit: one record per kind, and for a kind with a sub-key (a feature type, a special
feature, a rank and a molecule) one record for each entry of its form."""
from gene_annotation_episode.episodic_workflow.episode_support.literature.forms.organism_expectation_extraction import (
    ExtractionRefused, kind_call, kind_request, kind_schema)
from gene_annotation_episode.episodic_workflow.episode_support.model_exchange.experimental_activity_evidence.action_transport import (
    decode_response, generation_schema)
from gene_annotation_episode.episodic_workflow.episode_support.model_exchange.validity_fix import form_problems, valid_answer

from .credit import fill_expectation_form

CHILD_SLOTS = {}
SERVICES = ()
TEXT = 'table'   # what the model is told it reads, and the context key of the text
READING = (
    '\nThe table states a value in a cell: the value belongs to the row and the column the cell is in, so read each value '
    'with its row label and its column heading, and take its unit from the cell or, when the cell has none, from the '
    'heading of its column. A quote is a span of the table text exactly as written; when the value alone occurs more than '
    'once, extend the quote along its row until it occurs once.')


def decide(summary, ctx):
    """The naming of the kinds the table states while it is unread (``input_list``); once it has been extracted the
    table region is consumed and is never offered again: the input list is empty and the episode's yield estimator ends
    it, so a decision asked for with an empty input list is an error."""
    if not summary['input_list']:
        raise LookupError('leaf_input_list_empty:' + TEXT)
    return kind_request(summary['taxon_id'], summary['table'], text=TEXT)


def action(response, summary, records, ctx):
    """An answer that cannot be made into a command gets a validity fix: the same naming asked again in a valid form."""
    schema = kind_schema()
    response = valid_answer('decide', response, generation_schema(schema),
                            lambda answer: form_problems(decode_response(answer, schema), schema))
    return kind_call(response, summary['taxon_id'], summary['table'], summary['already_stated_fields'],
                     summary['not_yet_stated_fields'], source_ref=summary['source_ref'], offset=summary['offset'],
                     limit=summary['limit'])


async def extract(arguments, ctx):
    """The table is extracted once per kind named, one after the other: this credit's ``fill_expectation_form`` has the model fill each form and
    holds each entry of it as one record. Returns the record refs and the kinds named. A text for which no kind was named holds no record."""
    kinds = arguments['kinds']
    record_refs = []
    for kind in kinds:
        try:
            record_refs.extend(fill_expectation_form(ctx.store, arguments, kind, text=TEXT, reading=READING))
        except ExtractionRefused as refusal:   # a quote not found fails the unit; it still enters the iterator
            return {'status': 'invalid', 'kinds': [], 'record_refs': [],
                    'feedback': {'category': 'quote_not_found', 'code': str(refusal)}}
    return {'status': 'completed', 'kinds': kinds, 'record_refs': record_refs}


TOOLS = {'extract': extract}


def offered_actions(summary, ctx):
    """The action types offered at this decision: the one tool, ``extract``."""
    return list(TOOLS)
