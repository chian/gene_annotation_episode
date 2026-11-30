"""The task: one action, ``extract``, on one chunk of a source's text.

The commission names the organism the arm is commissioned on (``taxon_id``), not a kind: the page has not read the
chunk. At each decision the model NAMES the kinds of statement about a genome the chunk makes for that organism, from the fixed list (each shown with
its plain line) or none (the library's ``kind_request`` and ``kind_call``). The unit, ``extract``, then calls the
episode's credit code (``credit.fill_expectation_form``), which has the model fill the named kind's form with its identity block,
quote-only, and holds the record through the custody-scoped store; the record carries the kind named. A chunk
for which no kind is named is done without a record. Code picks the form by the named kind; turning the records into
statements of the sheet belongs to the page's update. The leaf extraction is the library's (``organism_expectation_extraction``),
called with this episode's pieces: the text is called the chunk (``TEXT``) and has no reading sentence of its own.

The chunk is the leaf's one input unit (``input_list``): it is named and extracted once and then consumed
(nano-graphrag's processed chunk), never offered again. The naming and the fill are the model calls of one unit, so the
item is one unit and the yield estimator's item count is the chunks to do. Every kind the chunk states is named: a chunk
that states two kinds gives two records, both filled within the one unit, and a kind with a sub-key (a feature type, a
special feature, a rank and a molecule) gives one record for each entry of its form. There is no model call after the
extraction."""
from gene_annotation_episode.episodic_workflow.episode_support.literature.forms.organism_expectation_extraction import (
    ExtractionRefused, kind_call, kind_request, kind_schema)
from gene_annotation_episode.episodic_workflow.episode_support.model_exchange.experimental_activity_evidence.action_transport import (
    generation_schema)
from gene_annotation_episode.episodic_workflow.episode_support.model_exchange.validity_fix import valid_answer

from .credit import TEXT, fill_expectation_form

CHILD_SLOTS = {}
SERVICES = ()


def decide(summary, ctx):
    """The naming of the kinds the chunk states while it is unread (``input_list``); once it has been extracted the
    chunk is consumed and is never offered again: the input list is empty and the episode's yield estimator ends it, so a
    decision asked for with an empty input list is an error."""
    if not summary['input_list']:
        raise LookupError('leaf_input_list_empty:' + TEXT)
    return kind_request(summary['taxon_id'], summary['chunk'], text=TEXT)


def action(response, summary, records, ctx):
    """An answer that cannot be made into a command (it does not fit the naming's schema) gets a validity fix first."""
    schema = kind_schema()
    response = valid_answer('decide', response, generation_schema(schema), lambda answer: [])
    return kind_call(response, summary['taxon_id'], summary['chunk'], summary['already_stated_fields'],
                     summary['not_yet_stated_fields'], source_ref=summary['source_ref'], offset=summary['offset'],
                     limit=summary['limit'])


async def extract(arguments, ctx):
    """One filling of the form of every kind named, one after the other, by the episode's credit code (``fill_expectation_form``): each entry of a form is held as one record. Returns the record refs and the kinds named. A text for which no kind was named holds no record."""
    record_refs = []
    for kind in arguments['kinds']:
        try:
            record_refs.extend(fill_expectation_form(ctx.store, {**arguments, 'kind': kind}))
        except ExtractionRefused as refusal:   # a quote not found fails the unit; it still enters the iterator
            return {'status': 'invalid', 'kinds': [], 'record_refs': [],
                    'feedback': {'category': 'quote_not_found', 'code': str(refusal)}}
    return {'status': 'completed', 'kinds': list(arguments['kinds']), 'record_refs': record_refs}


TOOLS = {'extract': extract}


def offered_actions(summary, ctx):
    """The action types offered at this decision: the one tool, ``extract`` (``decide`` always asks for the naming)."""
    return list(TOOLS)
