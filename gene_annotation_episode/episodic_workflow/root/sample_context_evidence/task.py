"""The task: the organism information head. Each unit is one commission of the literature child; the model's one
choice is the focus of that commission: the kinds of expectation (one or more of the fixed list ``KINDS``) the child
looks for. The model is shown the organism, the kinds with their plain lines, the finding so far (the rows the sheet
holds), the kinds no row holds yet, its earlier commissions (the focus of each and the credit after it) and the yield
table. It runs no search, obtains or reads no paper and commits no reasoning: the literature chain below does the
searching and the reading, and the update of the expectation sheet is automatic, in the page.

Child. The one slot is the literature investigation. ``messages/msg_to_child.py`` builds the whole commission by code
from the focus the model chose. A child is a unit like any other: what it earns in this episode is this episode's own
credit. The task always offers a unit and never ends the Episode: only the yield controller does."""
from episode_runtime import ChildCall, ModelRequest

from gene_annotation_episode.episodic_workflow.episode_support.forms.boundary_validation import ModelOutputError
from gene_annotation_episode.episodic_workflow.episode_support.literature.forms.organism_expectation_extraction import (
    KINDS)
from gene_annotation_episode.episodic_workflow.episode_support.model_exchange.experimental_activity_evidence.action_transport import (
    decode_response, generation_schema)
from gene_annotation_episode.episodic_workflow.episode_support.model_exchange.presentation import extend_context
from gene_annotation_episode.episodic_workflow.episode_support.model_exchange.validity_fix import (
    form_problems, valid_answer)
from gene_annotation_episode.episodic_workflow.episode_support.records.experimental_activity_evidence.domain import (
    obj)

CHILD_SLOTS = {
    'literature': 'sample_context_evidence/literature',
}
TOOLS = {}
SERVICES = ()

# What the model answers with: the focus of the next commission of the literature child.
FOCUS_SCHEMA = obj({'focus_kinds': {'type': 'array', 'items': {'enum': list(KINDS)}, 'minItems': 1,
                                    'uniqueItems': True,
                                    'description': 'The kinds of expectation the next commission of the literature '
                                                   'child looks for: one or more of context.kinds, each once'}})

INSTRUCTIONS = (
    'THIS EPISODE: organism information. The system collects what published papers state about the genome of ONE '
    'organism (context.organism: its NCBI taxon id, its scientific name and its lineage, the names of the groups that '
    'contain it from the widest down to the organism itself), as expectations of fixed kinds (context.kinds: each '
    'kind with its plain line). The expectations are held on a sheet, one row per kind and sub-key. '
    'context.finding.rows is the sheet as it stands: for each row its kind, its sub-key, its value, the counts of its '
    'statements, of their sources, of the statements measured on sequenced genomes and of the statements whose '
    'subject is unresolved, and the expectation itself. context.kinds_without_row lists the kinds no row holds yet.\n'
    'YOUR CHOICE: each decision commissions the literature child once. You choose its focus (focus_kinds): one or more '
    'of the listed kinds, the kinds of expectation that commission looks for. The child has searches written and run '
    'for the focus, has papers opened and has them read; a paper that is read is recorded for every kind it states, '
    'not only for the focus. You run no search and read no paper yourself.\n'
    'CREDIT: your credit is the gain in the value of the sheet over the sheet you were given. A row gains the '
    'strength of the strongest statement of its first source, less from each further independent source, and '
    'nothing from a repeat of a source it holds; a statement is stronger the closer its organism or group is to your '
    'organism in the taxonomy, when it was measured on sequenced genomes the paper names, and the narrower its value '
    'is. context.commissions lists your earlier commissions in order: the focus of each and your credit after it.\n'
    'What returns to your parent is your credit, the rows of the sheet and the references of the persisted row '
    'states; no prose of yours is returned. Choosing a focus does not end your work: only the numerical controller '
    'does.')


def offered_actions(summary, ctx):
    """The action types offered at this decision: the literature slot."""
    return list(CHILD_SLOTS)


def decide(summary, ctx):
    """Ask the model for the focus of the next commission, shown the organism, the kinds with their plain lines, the
    finding so far, the kinds no row holds yet, its earlier commissions and the yield table."""
    context = {'organism': summary['organism'], 'kinds': KINDS, 'finding': summary['finding'],
               'kinds_without_row': summary['kinds_without_row'], 'commissions': summary['commissions']}
    context = extend_context(context, {'action_yields': summary['action_yields']},
                             conflict='initial_binding_context_field_conflict')
    return ModelRequest('REASONING', INSTRUCTIONS, context, generation_schema(FOCUS_SCHEMA))


def action(response, summary, records, ctx):
    """Turn the model's answer into one commission of the literature child with the focus it chose. An answer that
    cannot be made into a command gets a validity fix. What ``msg_to_child`` builds is not checked here: a wrong
    commission fails where the child is built."""
    def problems(answer):
        try:
            decoded = decode_response(answer, FOCUS_SCHEMA)
        except ModelOutputError:
            return [{'at': [], 'rule': 'answer_does_not_parse'}]
        return form_problems(decoded, FOCUS_SCHEMA)

    response = valid_answer('decide', response, generation_schema(FOCUS_SCHEMA), problems)
    decoded = decode_response(response, FOCUS_SCHEMA)
    return ChildCall('literature', {'focus_kinds': decoded['focus_kinds']})
