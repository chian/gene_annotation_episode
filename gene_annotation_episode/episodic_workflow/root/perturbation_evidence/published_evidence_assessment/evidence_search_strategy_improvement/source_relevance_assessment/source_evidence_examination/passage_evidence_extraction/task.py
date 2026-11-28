"""The task: one action, ``extract``, on the next chunk of the assigned source's text. The leaf is commissioned with its
chunks (``spans``, each a byte window of the page's source in the page's representation); each is its own unit. The model is
asked, with the chunk, to fill the perturbation form (the library's ``literature_leaf_extraction``: quotations only, every
quotation found once in the chunk). ``action`` makes the call of the answer as given; an answer that does not fit the form gets a validity fix. The unit,
``extract``, saves the perturbation sheet through the population route over the custody-scoped store; a refusal of the route
is the unit's ``invalid`` outcome and enters the iterator. A chunk that has been extracted is consumed (nano-graphrag's
processed chunk, ``input_list`` in ``messages/internal_summary.py``) and is never offered again. The leaf has no reasoning
commit, no access tool, no other population and no other task kind; what it computes it computes from the one chunk."""
from copy import deepcopy

from gene_annotation_episode.episodic_workflow.episode_support.literature.forms.perturbation_evidence.literature_leaf_extraction import (
    answer_schema, extraction_call, extraction_request, perturbation_extraction)
from gene_annotation_episode.episodic_workflow.episode_support.forms.boundary_validation import ModelOutputError
from gene_annotation_episode.episodic_workflow.episode_support.model_exchange.perturbation_evidence.action_transport import (
    decode_response, generation_schema)
from gene_annotation_episode.episodic_workflow.episode_support.model_exchange.validity_fix import fix_request, form_problems

from .goal import GOAL, ROLE

CHILD_SLOTS = {}
SERVICES = ()
TEXT = 'chunk'   # what the model is told it reads, and the context key of the text


def decide(summary, ctx):
    """The extraction of the first unread chunk (``input_list``); a chunk extracted is consumed, so with the list empty the
    yield estimator has ended the episode and a decision asked for is an error."""
    if not summary['input_list']:
        raise LookupError('leaf_input_list_empty:' + TEXT)
    return extraction_request(summary['chunk'], text=TEXT)


def action(response, summary, records, ctx):
    """The ``extract`` call of the answer; an answer that cannot be made into a command gets a validity fix."""
    schema = answer_schema()
    try:
        invalid = form_problems(decode_response(response, schema), schema)
    except ModelOutputError:
        invalid = [{'at': [], 'rule': 'answer_does_not_parse'}]
    if invalid:
        return fix_request('REASONING', generation_schema(deepcopy(schema)), response, invalid)
    return extraction_call(response, summary['chunk'], page=summary['page'], offset=summary['offset'],
                           scope=summary['scope'], assignment=summary['literature_assignment'],
                           proposed_annotation_ref=summary['proposed_annotation_ref'])


def extract(arguments, ctx):
    """Save the perturbation sheet of the answer; return the route's outcome."""
    return perturbation_extraction(arguments, ctx, ROLE, GOAL)


TOOLS = {'extract': extract}


def offered_actions(summary, ctx):
    """The action types offered at this decision: the one tool, ``extract``."""
    return list(TOOLS)
