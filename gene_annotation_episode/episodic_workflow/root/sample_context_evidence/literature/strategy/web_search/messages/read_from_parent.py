"""What the parent gives: the search assignment ``search_assignment`` (the records that give the assigned question its
context and ONE query: ``search_query_ref``, a record of the strategy that holds the provider search request, read
through custody), the commissioned literature task (the one kind, ``verified_source_leads``), the organism the arm is
commissioned on (its NCBI taxon id), the kinds of expectation this commission looks for (``focus_kinds``), the persisted
row states of the expectation sheet, the articles already examined, the Store scope of the commission and the records
passed in custody. This is the only place the assignment is read.

``scope`` and ``received_record_refs`` are fields of the runner: the commission names both. Any other task kind is a
wrong commission and fails (rule 1)."""
import json
import math

from method_loop import DeclaredField, Field, RecordForm, SubsetField

from gene_annotation_episode.episodic_workflow.episode_support.literature.forms.organism_expectation_extraction import (
    KINDS)
from gene_annotation_episode.episodic_workflow.episode_support.records.experimental_activity_evidence.domain import (
    ContractError, obj, validate_schema)

VERSION = 'literature_local_task'

ASSIGNMENT_FORM = RecordForm({
    'version': DeclaredField('text', 'The search assignment version', 'search_assignment'),
    'question_context_refs': Field('record_refs', 'Records giving the assigned question its context'),
    'search_query_ref': Field('text', 'The query to run: the record of the strategy that holds one provider search '
                              'request, whose results are to be assessed for their relevance to the assigned '
                              'question'),
    'literature_task': Field('record', 'The commissioned literature task: its kind (verified_source_leads), '
                             'evidence_axis A108 and credit_unit'),
    'taxon_id': Field('integer', 'The NCBI taxon id of the organism the arm is commissioned on'),
    'focus_kinds': SubsetField('text', 'The kinds of expectation this commission looks for (at least one): the hits '
                               'are measured against them', tuple(KINDS)),
    'sheet_state_refs': Field('record_refs', 'The persisted row states of the expectation sheet the commissioner holds '
                              'before this run (one record per row, the whole sheet), passed on to its first page; '
                              'absent for the first run of a sheet', required=False),
    'examined_article_refs': Field('record_refs', 'The article sources a page of an earlier run of this literature '
                                   'search already examined: their hits are not offered again; absent when none was',
                                   required=False),
    'scope': Field('record', 'The Store scope of the commission'),
    'received_record_refs': Field('record_refs', 'The query and its artifact and the records '
                                  'of the commissioned task, and every record the commissions to the child will name, '
                                  'passed in custody'),
})


def task_schema():
    """The commissioned task and its explicit local credit unit: the one kind, ``verified_source_leads``."""
    yield_settings = obj({'kind': {'enum': ['accumulation', 'remaining_commissioned_credit']},
                          'cutoff': {'type': 'number', 'minimum': 0},
                          'uncertainty_alpha': {'type': 'number', 'exclusiveMinimum': 0, 'exclusiveMaximum': 1}})
    properties = {'version': {'const': VERSION}, 'evidence_axis': {'const': 'A108'},
                  'credit_unit': {'type': 'number', 'exclusiveMinimum': 0}, 'yield_settings': yield_settings,
                  'kind': {'const': 'verified_source_leads'}}
    return obj(properties, required=[key for key in properties if key != 'yield_settings'])


def task_key(task):
    """``<axis>:<name>`` where the name is the kind."""
    return task['evidence_axis'] + ':' + task['kind']


def read_from_parent(assignment, message):
    """The parent input: the search assignment, the task, the organism's taxon id, the focus kinds, the scope and the
    passed records."""
    task = json.loads(json.dumps(assignment['literature_task']))
    validate_schema(task, task_schema())
    if type(task['credit_unit']) not in (int, float) or not math.isfinite(task['credit_unit']):
        raise ContractError('literature_finite_task_credit_unit_required')
    search = {name: assignment[name] for name in ('version', 'question_context_refs', 'search_query_ref')}
    return {'search': search, 'task': task, 'task_key': task_key(task),
            'taxon_id': assignment['taxon_id'], 'focus_kinds': list(assignment['focus_kinds']),
            'examined_article_refs': list(assignment['examined_article_refs'])
            if 'examined_article_refs' in assignment else [],
            'scope': assignment['scope'], 'received_record_refs': assignment['received_record_refs'],
            'sheet_state_refs': list(assignment['sheet_state_refs']) if 'sheet_state_refs' in assignment else [],
            'message': message}
