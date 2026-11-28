"""The task: one action, ``extract``, on the next chunk of the assigned source's text. The leaf is commissioned with its
chunks (``spans``, each a byte window of the page's source in the page's representation); each is its own unit. The
decision is code's: the one tool, on the first unread chunk; the model is not asked to choose. The unit, ``extract``, calls
the episode's ``credit.py`` (``save_scoring_sheet``), which asks the model to fill the perturbation form from the chunk and
saves the perturbation sheet through the population route over the custody-scoped store; a refusal of the route
is the unit's ``invalid`` outcome and enters the iterator. A chunk that has been extracted is consumed (nano-graphrag's
processed chunk, ``input_list`` in ``messages/internal_summary.py``) and is never offered again. The leaf has no reasoning
commit, no access tool, no other population and no other task kind; what it computes it computes from the one chunk."""
from episode_runtime import ToolCall

from .credit import save_scoring_sheet

CHILD_SLOTS = {}
SERVICES = ()


def decide(summary, ctx):
    """The extraction of the first unread chunk (``input_list``); a chunk extracted is consumed, so with the list empty the
    yield estimator has ended the episode and a decision asked for is an error."""
    if not summary['input_list']:
        raise LookupError('leaf_input_list_empty:chunk')
    return ToolCall('extract', {'chunk': summary['chunk'], 'page': summary['page'], 'offset': summary['offset'],
                                'scope': summary['scope'], 'assignment': summary['literature_assignment'],
                                'proposed_annotation_ref': summary['proposed_annotation_ref']})


def action(response, summary, records, ctx):
    """``decide`` returns the tool call itself and asks no model, so no answer reaches here."""
    raise TypeError('leaf_decision_asks_no_model')


def extract(arguments, ctx):
    """Fill the scoring form from the chunk, save the perturbation sheet of it; return the route's outcome."""
    return save_scoring_sheet(arguments['chunk'], arguments['page'], arguments['offset'], arguments['scope'],
                              arguments['assignment'], arguments['proposed_annotation_ref'], ctx)


TOOLS = {'extract': extract}


def offered_actions(summary, ctx):
    """The action types offered at this decision: the one tool, ``extract``."""
    return list(TOOLS)
