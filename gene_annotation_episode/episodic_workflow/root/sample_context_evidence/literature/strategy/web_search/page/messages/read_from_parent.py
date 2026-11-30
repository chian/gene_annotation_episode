"""What the parent (the search) gives: the page assignment ``page_assignment`` (the ONE paper the search's picked hit
named, in one of its representations, with its artifact), the commissioned literature task (``verified_source_leads``,
the only task), the organism the arm is commissioned on (its NCBI taxon id), the references of the articles already
examined, the Store scope of the commission and the records passed in custody. This is the only place the assignment is
read.

``scope`` and ``received_record_refs`` are fields of the runner: the commission names both. Any other task kind is a
wrong commission and fails (rule 1)."""
import json
import math

from method_loop import ChoiceField, DeclaredField, Field, RecordForm

from gene_annotation_episode.episodic_workflow.episode_support.records.experimental_activity_evidence.domain import (
    ContractError, obj, validate_schema)

VERSION = 'literature_local_task'
REPRESENTATIONS = ('text', 'original', 'stdout', 'stderr')

# The commissioner's objective (``message['objective']``): one value of this fixed vocabulary and nothing else
# (controlled messaging: no text of the commissioner's model reaches this episode's model). The value says where the
# commissioner expects the statements about the organism's genome in the assigned paper.
OBJECTIVES = {
    'evidence_in_table': "What this paper states about the organism's genome is reported in a table, a sheet or a "
                         'tabular block of numbers of this paper.',
    'evidence_in_passages': "What this paper states about the organism's genome is stated in particular passages of the "
                            'running text of this paper.',
    'evidence_location_unknown': "Where this paper states anything about the organism's genome, or whether it states "
                                 'anything, is not known.',
}

ASSIGNMENT_FORM = RecordForm({
    'version': DeclaredField('text', 'The page assignment version', 'page_assignment'),
    'source_ref': Field('text', 'The one paper to examine'),
    'representation': ChoiceField('text', 'The representation of the paper that is examined', REPRESENTATIONS),
    'artifact_ref': Field('text', "The paper's artifact for that representation"),
    'question_context_refs': Field('record_refs', 'Records giving the assigned question its context'),
    'prior_delivery_refs': Field('record_refs', 'Records delivered by earlier examinations of this paper'),
    'examined_article_refs': Field('record_refs', 'The article sources already examined by earlier pages',
                                   required=False),
    'literature_task': Field('record', 'The commissioned literature task: its kind (verified_source_leads), '
                             'evidence_axis A108 and credit_unit'),
    'taxon_id': Field('integer', 'The NCBI taxon id of the organism the arm is commissioned on'),
    'sheet_state_refs': Field('record_refs', 'The persisted row states of the expectation sheet the commissioner holds '
                              'before this page (one record per row, the whole sheet), passed in custody; absent for '
                              'the first page of a sheet', required=False),
    'scope': Field('record', 'The Store scope of the commission'),
    'received_record_refs': Field('record_refs', 'The paper, its artifact, the sources it derives from and the records '
                                  'of the commissioned task, passed in custody'),
})


def task_schema():
    """The commissioned task and its explicit local credit unit: ``verified_source_leads`` only."""
    yield_settings = obj({'kind': {'enum': ['accumulation', 'remaining_commissioned_credit']},
                          'cutoff': {'type': 'number', 'minimum': 0},
                          'uncertainty_alpha': {'type': 'number', 'exclusiveMinimum': 0, 'exclusiveMaximum': 1}})
    base = {'version': {'const': VERSION}, 'evidence_axis': {'const': 'A108'},
            'credit_unit': {'type': 'number', 'exclusiveMinimum': 0}, 'yield_settings': yield_settings,
            'kind': {'const': 'verified_source_leads'}}
    return obj(base, required=[key for key in base if key != 'yield_settings'])


def task_key(task):
    return task['evidence_axis'] + ':' + task['kind']


def read_from_parent(assignment, message):
    """The parent input: the commissioner's objective (its vocabulary value and this episode's meaning of it; a
    value outside ``OBJECTIVES`` is a wrong commission and fails here), the page, the task, the organism's taxon id,
    the scope and the passed records."""
    task = json.loads(json.dumps(assignment['literature_task']))
    validate_schema(task, task_schema())
    if type(task['credit_unit']) not in (int, float) or not math.isfinite(task['credit_unit']):
        raise ContractError('literature_finite_task_credit_unit_required')
    page = {name: assignment[name] for name in ('version', 'source_ref', 'representation', 'artifact_ref',
                                                'question_context_refs', 'prior_delivery_refs')}
    return {'objective': {'value': message['objective'], 'meaning': OBJECTIVES[message['objective']]},
            'page': page, 'task': task, 'task_key': task_key(task),
            'taxon_id': assignment['taxon_id'],
            'examined_article_refs': list(assignment['examined_article_refs'])
            if 'examined_article_refs' in assignment else [],
            'scope': assignment['scope'], 'received_record_refs': assignment['received_record_refs'],
            'sheet_state_refs': list(assignment['sheet_state_refs']) if 'sheet_state_refs' in assignment else []}
