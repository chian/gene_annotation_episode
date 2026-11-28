"""The task: one action, ``extract``, on ONE table region (a byte window of the page's source that holds a table). The
leaf's one form is the perturbation form the scoring is made from, so no model is asked here: ``decide`` names the one step
with the table and the commission's facts, and the unit, ``extract``, calls the episode's ``credit.py`` function that asks
the model to fill the form and saves the perturbation sheet through the population route over the custody-scoped store; a
refusal of the route is the unit's ``invalid`` outcome and enters the iterator. The region is the leaf's one input unit
(``input_list``): once extracted it is consumed (nano-graphrag's selected table region) and never offered again. The leaf has
no reading tool for a sheet's rows, no reasoning commit, no other population and no other task kind."""
from episode_runtime import ToolCall

from .credit import perturbation_scoring

CHILD_SLOTS = {}
SERVICES = ()


def decide(summary, ctx):
    """The extraction of the table region while it is unread (``input_list``); once extracted it is consumed, the yield
    estimator ends the episode, and a decision asked for with an empty input list is an error."""
    if not summary['input_list']:
        raise LookupError('leaf_input_list_empty:table')
    return ToolCall('extract', {'table': summary['table'], 'page': summary['page'], 'offset': summary['offset'],
                                'scope': summary['scope'], 'literature_assignment': summary['literature_assignment'],
                                'proposed_annotation_ref': summary['proposed_annotation_ref']})


def action(response, summary, records, ctx):
    raise LookupError('no_model_answer_to_act_on')


def extract(arguments, ctx):
    """The one unit: the episode's credit code fills the table's scoring form and saves its sheet."""
    return perturbation_scoring(arguments, ctx)


TOOLS = {'extract': extract}


def offered_actions(summary, ctx):
    """The action types offered at this decision: the one tool, ``extract``."""
    return list(TOOLS)
