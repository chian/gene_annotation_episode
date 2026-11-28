"""The A108 scoring form of an extraction: what an episode's ``credit.py`` asks the model to fill from the extracted
commit (the ``evidence_processing``: the purpose-specific grader's input for each relevant observation, or the
source-grounded ``no_applicable_evidence`` declaration), the instruction text, the context the model is shown and the
check of the names the filled form uses. The filled form is saved with the commit by ``literature_leaf_extraction.extract``
(``literature_required_grading.execute``)."""
import json

from gene_annotation_episode.episodic_workflow.episode_support.literature.grading.sample_context_evidence import (
    literature_required_grading as required_grading)
from gene_annotation_episode.episodic_workflow.episode_support.literature.inputs.literature_grading_inputs import (
    grading_population_schema)
from gene_annotation_episode.episodic_workflow.episode_support.literature.prompts.literature_prompt import (
    _GRADER_TABLE)
from gene_annotation_episode.episodic_workflow.episode_support.literature.readers.sample_context_evidence.literature_context_findings import (
    GRADING_INSTRUCTIONS)
from gene_annotation_episode.episodic_workflow.episode_support.model_exchange.validity_fix import missing
from gene_annotation_episode.episodic_workflow.episode_support.records.sample_context_evidence.domain import (
    obj, source_location_inputs)

SCORING = ('The extraction of the {text} is given as extracted_commit; its rows that define an alias are listed in '
           'commit_aliases (reference them in the grading arguments as "@alias"). The {text} is shown as segments, each '
           'with its exact half-open UTF-8 byte interval [start, end) in the source representation. Fill the '
           'evidence_processing of the extraction: the grading of each relevant observation, saved in the same action as '
           'the extraction, or the source-grounded no_applicable_evidence declaration when the {text} contains no '
           'applicable contextual observation. A source anchor or a witness selects the source (and its artifact or '
           'representation) and the interval taken from the segments shown; the host reads and stores the exact '
           'quotation. You give no quotation. '
           'Missing quantities, controls or organism/strain/sample links are unresolved inputs to the grader, never a '
           'reason to skip it or to invent a value. Do not manufacture target support.')
GRADER_GUIDANCE = '\nGraders (the grader_type of a grading):\n'


def scoring_instructions(*, text, goal):
    """The instruction text for filling the scoring form: the leaf's goal, what is given, the grading instructions of the
    axis with the grader table."""
    return goal + '\n\n' + SCORING.format(text=text) + GRADING_INSTRUCTIONS + GRADER_GUIDANCE + _GRADER_TABLE


def scoring_schema():
    """The scoring form (every property required): the ``evidence_processing``, its gradings carrying the grader's input
    form, every input projected through ``source_location_inputs``."""
    processing = required_grading.processing_schema(source_location_inputs(grading_population_schema()))
    processing['description'] = ('Required when interpreting examined evidence. A no-applicable result contains no '
                                 'assessments or annotation conclusions; any retained raw observations must be anchored '
                                 'within its authenticated examined source spans.')
    return source_location_inputs(obj({'evidence_processing': processing}))


def commit_aliases(commit):
    """The aliases the rows of the extracted commit define."""
    return sorted({row['alias'] for rows in commit.values() if isinstance(rows, list)
                   for row in rows if isinstance(row, dict) and 'alias' in row})


def scoring_context(*, text, item, commit, scope, proposed_annotation_ref, received_fact_display):
    """What the model is shown to fill the scoring form: the item (as segments), the claim and the records it may refer to,
    the extracted commit and its aliases."""
    return {'scope': scope, 'proposed_annotation_ref': proposed_annotation_ref, text: item,
            'literature_received_fact_display': received_fact_display, 'extracted_commit': commit,
            'commit_aliases': commit_aliases(commit)}


def _named_aliases(value, at, reference_position=False):
    if reference_position and isinstance(value, str) and value.startswith('@'):
        yield at, value[1:]
    elif isinstance(value, dict):
        for key, child in value.items():
            yield from _named_aliases(child, [*at, key], key in ('ref', 'dependencies') or key.endswith('_ref')
                                      or key.endswith('_refs'))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from _named_aliases(child, [*at, index], reference_position)


def scoring_problems(commit):
    """The ``problems`` of ``filled_form`` for the scoring form of ``commit``: a grading whose arguments are not a JSON
    object, and an alias a grading names that no row of the commit defines."""
    aliases = commit_aliases(commit)

    def problems(answer):
        processing = answer['evidence_processing']
        rows = []
        if processing['kind'] != 'graded':
            return rows
        for index, grading in enumerate(processing['gradings']):
            at = ['evidence_processing', 'gradings', index, 'arguments']
            try:
                arguments = json.loads(grading['arguments'])
            except ValueError:
                arguments = None
            if not isinstance(arguments, dict):
                rows.append({'at': at, 'rule': 'json_object_required'})
                continue
            rows.extend(missing([*at, *place], '@' + name, aliases)
                        for place, name in _named_aliases(arguments, []) if name not in aliases)
        return rows
    return problems
