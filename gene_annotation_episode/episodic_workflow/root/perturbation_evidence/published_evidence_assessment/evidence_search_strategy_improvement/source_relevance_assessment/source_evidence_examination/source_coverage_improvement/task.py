"""The task: one action, ``extract``, on the next window of the assigned source read in document order (nano-graphrag's
``ReportWindowSource``: the remaining text read in document order, each window once). The leaf is commissioned with its
windows in order (``spans``); unit k is asked, with the text of the k-th window, to fill the perturbation form (the library's
``literature_leaf_extraction``: quotations only, every quotation found once in the window). ``decide`` is the ``extract`` call itself. The unit, ``extract``, has ``credit.py`` fill the form and saves the perturbation sheet through the population route over
the custody-scoped store; a refusal of the route is the unit's ``invalid`` outcome and enters the iterator. A window that has
been extracted is consumed (``input_list`` in ``messages/internal_summary.py``) and never offered again. The leaf has no
reading tool, no reasoning commit, no other population and no other task kind."""
from method_loop import ToolCall

from .credit import perturbation_sheet_from_text
from .goal import GOAL, ROLE

CHILD_SLOTS = {}
SERVICES = ()
TEXT = 'window'   # what the model is told it reads, and the context key of the text


def decide(summary, ctx):
    """The extraction of the first unread window (``input_list``); a window extracted is consumed, so with the list empty
    the yield estimator has ended the episode and a decision asked for is an error. The leaf has the one action, so the
    decision is that call itself; the model is asked in ``credit.py``, which fills the form the sheet is made from."""
    if not summary['input_list']:
        raise LookupError('leaf_input_list_empty:' + TEXT)
    return ToolCall('extract', {'content': summary['window'], 'page': summary['page'], 'offset': summary['offset'],
                                'scope': summary['scope'], 'assignment': summary['literature_assignment'],
                                'proposed_annotation_ref': summary['proposed_annotation_ref']})


def action(response, summary, records, ctx):
    raise TypeError('leaf_decision_asks_no_model')


def extract(arguments, ctx):
    """Save the perturbation sheet of the window; return the route's outcome."""
    return perturbation_sheet_from_text(arguments['content'], ctx, ROLE, GOAL, text=TEXT, page=arguments['page'],
                                        offset=arguments['offset'], scope=arguments['scope'],
                                        assignment=arguments['assignment'],
                                        proposed_annotation_ref=arguments['proposed_annotation_ref'])


TOOLS = {'extract': extract}


def offered_actions(summary, ctx):
    """The action types offered at this decision: the one tool, ``extract``."""
    return list(TOOLS)
