"""The task: one action, ``extract``, on one chunk of a source's text.

The chunk is the leaf's one input unit (``input_list``): it is extracted once and then consumed (nano-graphrag's processed
chunk), never offered for a re-extraction. The model is asked once, with the chunk shown as segments with their exact byte
offsets, for the axis's extraction form: the typed commit of what the chunk reports, and the source lead of the commission. The
grading of the commit (the scoring form, from which the subscoring sheet is saved in the same unit) is filled by the model
in ``credit.py`` (``fill_scoring_form``), which the ``extract`` unit calls before it saves.
The leaf has no access tool and no population tool, and no reasoning commit that assesses anything: its one unit is the
library's ``extract`` (``literature_leaf_extraction``), called with this episode's pieces: the text is called the chunk
(``TEXT``) and the goal is this episode's. There is no model call after the extraction."""
from episode_runtime import ToolCall

from gene_annotation_episode.episodic_workflow.episode_support.literature.forms.sample_context_evidence.literature_leaf_extraction import (
    extract as extract_item, extraction_call, extraction_request, selection_schema)
from gene_annotation_episode.episodic_workflow.episode_support.literature.grading.sample_context_evidence.literature_required_grading import (
    requires_grading)
from gene_annotation_episode.episodic_workflow.episode_support.forms.sample_context_evidence.communication import plain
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
TEXT = 'chunk'   # what the model is told it reads, and the context key of the text


def extract(arguments, ctx):
    """The unit: the typed commit of the chunk, graded through the scoring form of ``credit.py`` and held through the
    custody-scoped store."""
    commit = plain(arguments['arguments'])['commit']
    processing = None
    if requires_grading(commit):
        processing = fill_scoring_form(text=TEXT, item=arguments['item'], commit=commit, scope=arguments['scope'],
                                       proposed_annotation_ref=arguments['proposed_annotation_ref'],
                                       received_fact_display=arguments['received_fact_display'])
    return extract_item(arguments, ctx, processing)


TOOLS = {'extract': extract}


def decide(summary, ctx):
    return extraction_request(summary, ctx, goal=GOAL, text=TEXT)


def action(response, summary, records, ctx):
    """An answer that cannot be made into a command gets a validity fix."""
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
