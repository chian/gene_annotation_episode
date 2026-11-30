"""The task: the leaf extraction of a source in document order, window after window, for the organism the arm is commissioned on. The
page has not read the source, so the commission names the organism (``taxon_id``), not a kind. Unit k is
asked, with the text of the k-th window (``messages/internal_summary.py``), to NAME the kinds of statement about a genome that window makes for that organism, from the
fixed list (each shown with its plain line) or none (the library's ``kind_request`` and
``kind_call``). The unit, ``extract``, then fills the named kind's form with its identity block, quote-only,
through the episode's ``credit.py`` (``fill_expectation_form``); code holds the immutable leaf record of that window, which carries the kind named. A window for which no kind is named
is done without a record. The expectation ref is ``kind:source:offset-end`` of the window, and ``kind:key:source:offset-end`` for a kind with a sub-key, so each window's record
is its own. The windows are the page's remaining prose chunks in document order (``windows`` of the commission); each is
read once and removed from the input list (``input_list``), never re-read. The naming and the fill are the model calls of
one unit, so a window is one unit and the yield estimator's item count (the windows) is the windows to do. Every kind a
window states is named and filled within its unit: one record per kind, and for a kind with a sub-key one record for each entry of its form. The leaf weighs nothing: the page turns the leaf records of its chunk, table and report
children into statements of its sheet."""
from gene_annotation_episode.episodic_workflow.episode_support.literature.forms.organism_expectation_extraction import (
    ExtractionRefused, kind_call, kind_request, kind_schema)
from gene_annotation_episode.episodic_workflow.episode_support.model_exchange.validity_fix import valid_answer

from .credit import TEXT, fill_expectation_form

CHILD_SLOTS = {}
SERVICES = ()


def decide(summary, ctx):
    """The naming of the kinds the first unread window states (``input_list``); a read window is consumed and never
    offered again. With every window read the input list is empty and the episode's yield estimator ends it, so a decision
    asked for with an empty input list is an error."""
    if not summary['input_list']:
        raise LookupError('leaf_input_list_empty:' + TEXT)
    return kind_request(summary['taxon_id'], summary['window'], text=TEXT)


def action(response, summary, records, ctx):
    """An answer that cannot be made into a command (it does not fit the naming's schema) gets a validity fix."""
    response = valid_answer('decide', response, kind_schema(), lambda answer: [])
    return kind_call(response, summary['taxon_id'], summary['window'], summary['already_stated_fields'],
                     summary['not_yet_stated_fields'], source_ref=summary['source_ref'], offset=summary['offset'],
                     limit=summary['limit'])


async def extract(arguments, ctx):
    """For every kind named, one after the other, the episode's ``credit.py`` fills the form and holds each entry of it as one record
    (``fill_expectation_form``). Returns the record refs and the kinds named. A text for which no kind was named holds no record."""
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
    """The action types offered at this decision: the one tool, ``extract``."""
    return list(TOOLS)
