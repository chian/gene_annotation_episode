"""The task: one action, ``extract``, on the next window of a source's text in document order.

The commissioned windows are the leaf's input list, in the order assigned: each extract unit takes the first window still
on it and consumes it (nano-graphrag's processed window), never offered for a re-extraction. The model is asked once per
window, with the window shown as segments with their exact byte offsets, for the axis's extraction form: the typed commit of
what the window reports and the source lead of the commission. The grading of that commit (the subscoring sheet saved in
the same unit, the cell rows of the grading components the parent requested, or the source-grounded no-applicable-evidence
declaration) is filled by ``credit.py`` (``fill_scoring_form``) before the unit saves. The leaf has no access tool, no
population tool and no reasoning commit that assesses anything: its one unit is the library's ``extract``
(``literature_leaf_extraction``), called with this episode's pieces: the text is called the window (``TEXT``) and the goal
is this episode's. There is no model call after the last window."""
from episode_runtime import ToolCall

from gene_annotation_episode.episodic_workflow.episode_support.literature.forms.sample_context_evidence.literature_leaf_extraction import (
    extract as extract_item, extraction_call, extraction_request, selection_schema)
from gene_annotation_episode.episodic_workflow.episode_support.forms.sample_context_evidence.boundary_validation import (
    ModelOutputError)
from gene_annotation_episode.episodic_workflow.episode_support.model_exchange.sample_context_evidence.action_transport import (
    decode_response, generation_schema)
from gene_annotation_episode.episodic_workflow.episode_support.model_exchange.validity_fix import (
    form_problems, valid_answer)

from .credit import fill_scoring_form
from .goal import GOAL

CHILD_SLOTS = {}
SERVICES = ()
TEXT = 'window'   # what the model is told it reads, and the context key of the text


def extract(arguments, ctx):
    """The unit: the typed commit of the next window, graded by the credit assignment of ``credit.py`` and held through the
    custody-scoped store."""
    return extract_item(arguments, ctx, fill_scoring_form(arguments, TEXT))


TOOLS = {'extract': extract}


def decide(summary, ctx):
    return extraction_request(summary, ctx, goal=GOAL, text=TEXT)


def action(response, summary, records, ctx):
    """An answer that cannot be made into a command (it does not fit the extraction schema) gets a validity fix."""
    schema = selection_schema(summary['reasoning_schema'])

    def problems(answer):
        try:
            return form_problems(decode_response(answer, schema), schema)
        except ModelOutputError:
            return [{'at': [], 'rule': 'answer_does_not_parse'}]

    response = valid_answer('decide', response, generation_schema(schema), problems)
    call = extraction_call(response, summary)
    return ToolCall(call.name, {**call.arguments, 'item': summary['item'],
                                'received_fact_display': summary['literature_received_fact_display']})


def offered_actions(summary, ctx):
    """The one action type offered: ``extract``."""
    return list(TOOLS)
