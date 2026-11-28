"""The commissions of the two children: a narrower A108 sample-context investigation by this binding itself (slot
``sample_context_evidence``, the old child role of that name) and the assessment of published evidence (slot
``published_evidence_assessment``, the old child role ``literature``).

Carried from the old ``to_child_sample_context_evidence.py`` and ``to_child_published_evidence_assessment.py`` (and the
child assignment of ``from_parent.py``). The old preparers took the objective (``selection.goal``), the purpose, the
expanded report schema, the initial report and ``selection.assignment``; the objective and the purpose are the
commission's ``objective`` and the ``purpose`` of its ``message`` now, and the report schema is the ``selection`` of
the child's selectable return fields (README 3b C4). The recursion's assignment is the old ``_ASSIGNMENT``: the
selection the model copied from ``process_revise`` (with its ``revision_origin`` when it is an alternative approach),
the evidence references the model names, and the proposed annotation, the constraints and the context (with the
evidence task) which the old ``prepare_assignment`` inherited from the parent (``child_proposed_annotation_differs_from_original_task``);
the literature assignment is the old ``literature_assignment`` (the question context, the sources, the commissioned
task, the proposed annotation and the requested grading and aggregation components). The child scope is the model's
(within the parent scope: the Store admits it); ``received_record_refs`` names every record the child reads and
``evidence_refs`` and the lists do not name (decision T5): the proposed annotation, the hypothesis and subjects it
names, the scope subjects, the sources of the task with their artifacts and the records the parent received.

A commission that is wrong (a selection the child does not declare, a record this episode does not hold, a task the
child's form does not admit) raises in the child's form, in custody or here and fails the run: nothing here checks it.
The old checks of the commission (scope within the parent scope, each required return source once, the initial report
valid against the schema, the role allowed) are not carried."""
from episode_runtime import ChildMessage

from gene_annotation_episode.episodic_workflow.episode_support.literature.readers.sample_context_evidence.literature_aggregation import (
    COMPONENTS as AGGREGATION_COMPONENTS)
from gene_annotation_episode.episodic_workflow.episode_support.literature.storage.literature_grading_storage import (
    COMPONENTS as GRADING_COMPONENTS)
from gene_annotation_episode.episodic_workflow.episode_support.model_exchange.validity_fix import (
    filled_form, missing)
from gene_annotation_episode.episodic_workflow.episode_support.records.sample_context_evidence.construction_records import (
    REVISION_ORIGIN_VERSION, SELECTION_VERSION)
from gene_annotation_episode.episodic_workflow.episode_support.records.sample_context_evidence.domain import (
    REF, obj)

COMMITTED = 'committed_record_refs'
REQUESTED_GRADING = 'requested_a108_grading_components'
REQUESTED_AGGREGATION = 'requested_a108_aggregation_components'
ARTIFACT_KEYS = ('artifact_ref', 'text_ref', 'stdout_ref', 'stderr_ref')
LITERATURE_FIELDS = ['literature_source_lead_dispositions',
                     'literature_a108_grading_cells', 'literature_a108_aggregation_cells']
LITERATURE_VERSION = 'literature_local_task'

INTEGER = {'type': 'integer', 'minimum': 0}
POSITIVE = {'type': 'integer', 'minimum': 1}
TEXT = {'type': 'string', 'minLength': 1}
SHA256 = {'type': 'string', 'pattern': '^[a-f0-9]{64}$'}
RESOURCES = ['api', 'local', 'hpc']

def scope_schema(held):
    """A Store scope within this scope, in the closed form ``Store.validate_scope`` admits (BINDING_CONTRACT.md, C1),
    with the optional parts only when the scope held has them."""
    properties = {'subject_refs': {'type': 'array', 'minItems': 1, 'items': REF,
                                   'description': 'Subject references of this scope the child investigates.'}}
    if held.get('segments'):
        segment = {'target_ref': REF, 'start': INTEGER, 'end': POSITIVE, 'unit': REF}
        if any('member_ref' in item for item in held['segments']):
            segment['member_ref'] = REF
        properties['segments'] = {'type': 'array', 'minItems': 1,
                                  'description': 'Original-coordinate intervals; one or more per subject.',
                                  'items': obj(segment)}
    if held.get('read_selection_refs'):
        properties['read_selection_refs'] = {'type': 'array', 'minItems': 1, 'items': REF,
                                             'description': 'Read selections of library subjects in this scope.'}
    return {**obj(properties), 'description': 'A Store scope within this scope.'}


def option_schema(slot, prefix):
    """The old ``_ref_schema``: a pinned option reference."""
    return obj({'version': {'const': 'sample_context_evidence_option_ref'}, 'library_id': SHA256,
                'slot': {'const': slot}, 'option_id': {'type': 'string', 'pattern': '^' + prefix + '[0-9]+$'},
                'entry_sha256': SHA256})


AXIS_REF = option_schema('evidence_axis', 'A')
AXIS_REF['properties']['option_id'] = {'const': 'A108'}
THOUGHT_REF = option_schema('thought_pattern', 'P')
TOOL_INFO = obj({'name': TEXT, 'resources': {'enum': RESOURCES}, 'description': TEXT, 'instructions': TEXT})
CHILD_SELECTION = obj({'version': {'const': SELECTION_VERSION}, 'evidence_axis': AXIS_REF,
                       'thought_pattern': THOUGHT_REF,
                       'child_tool_info': {'type': 'array', 'items': TOOL_INFO, 'uniqueItems': True}})
REVISION_ORIGIN = obj({'version': {'const': REVISION_ORIGIN_VERSION},
                       'parent_invocation_ref': {'type': 'string', 'pattern': '^scientific_invocation_[a-f0-9]{24}$'},
                       'preparation_operation_ref': {'type': 'string', 'pattern': '^operation_[a-f0-9]{24}$'}})
HELD_REFS = {'type': 'array', 'items': REF, 'uniqueItems': True}


def literature_task_schema():
    """The commissioned A108 literature task (private copy of the old ``goal.task_schema`` of ``literature``)."""
    return obj({'version': {'const': LITERATURE_VERSION}, 'evidence_axis': {'const': 'A108'},
                'credit_unit': {'type': 'number', 'exclusiveMinimum': 0}, 'kind': {'const': 'verified_source_leads'}})


SELF_ARGUMENTS = obj({
    'objective': TEXT, 'purpose': TEXT,
    'selection': CHILD_SELECTION, 'evidence_refs': HELD_REFS,
    'revision_origin': {'anyOf': [REVISION_ORIGIN, {'type': 'null'}]},
    'return_fields': {'type': 'array', 'uniqueItems': True, 'items': {'enum': [COMMITTED]}}})
LITERATURE_ARGUMENTS = obj({
    'objective': TEXT, 'purpose': TEXT,
    'assignment': obj({
        'question_context_refs': HELD_REFS, 'literature_task': literature_task_schema(),
        'requested_a108_grading_components': {'type': 'array', 'uniqueItems': True,
                                              'items': {'enum': list(GRADING_COMPONENTS)}},
        'requested_a108_aggregation_components': {'type': 'array', 'uniqueItems': True,
                                                  'items': {'enum': list(AGGREGATION_COMPONENTS)}}}),
    'return_fields': {'type': 'array', 'uniqueItems': True, 'items': {'enum': LITERATURE_FIELDS}}})
FORMS = {'sample_context_evidence': SELF_ARGUMENTS, 'published_evidence_assessment': LITERATURE_ARGUMENTS}
INSTRUCTIONS = {
    'sample_context_evidence': 'Fill the commission of a narrower A108 sample-context investigation over a sub-scope '
                               'of this scope; it returns its credit and the findings it retained. For an alternative '
                               'approach copy selection and revision_origin from process_revise (revision_proposals). '
                               "Copy both result.selection and revision_origin into that child's commission to "
                               'identify it as an alternative approach.',
    'published_evidence_assessment': 'Fill the commission of the A108 literature chain for the proposed annotation: its '
                                     'strategy writes the searches, its search runs each one and picks a paper, its '
                                     'page examines the paper and the findings are graded there. You search for, fetch '
                                     'and read no paper yourself; it returns its credit and the findings it '
                                     'retained.',
}


def source_records(custody, source_ref):
    """The source, its artifacts, the sources it derives from and theirs, by the custody the summary lists."""
    named, pending = [], [source_ref]
    while pending:
        current = pending.pop()
        if current in named:
            continue
        named.append(current)
        entry = custody[current]
        named.extend(entry[key] for key in ARTIFACT_KEYS if entry.get(key) is not None)
        pending.extend(entry.get('parent_source_refs') or ())
    return named


def passed_records(summary, scope, sources):
    """Every record a child reads that the commission's lists do not name."""
    custody = summary['held_source_custody']
    return list(dict.fromkeys([
        *(ref for source in sources for ref in source_records(custody, source)),
        *summary['received_record_refs'], summary['proposed_annotation_ref'],
        *summary['proposed_annotation_subject_refs'], *scope['subject_refs']]))


def commission(slot, summary):
    """The form of the commission, filled by the model; a named record this episode does not hold gets a fix."""
    schema = FORMS[slot]
    schema = {**schema, 'properties': {**schema['properties'], 'scope': scope_schema(summary['scope'])},
              'required': [*schema['required'], 'scope']}
    context = {'scope': summary['scope'], 'selection': summary['selection'],
               'proposed_annotation_ref': summary['proposed_annotation_ref'],
               'evidence_task': summary['evidence_task'], 'visible_record_refs': summary['held_record_refs'],
               'known_assessment_refs': summary['known_assessment_refs'],
               'revision_proposals': summary['revision_proposals']}

    def problems(answer):
        at, refs = (['evidence_refs'], answer['evidence_refs']) if slot == 'sample_context_evidence' else (
            ['assignment', 'question_context_refs'], answer['assignment']['question_context_refs'])
        return [missing(at + [str(index)], ref, summary['held_record_refs'])
                for index, ref in enumerate(refs) if ref not in summary['held_record_refs']]

    return filled_form('message_to_child', INSTRUCTIONS[slot], context, schema, problems)


def msg_to_child(slot, arguments, summary):
    arguments = commission(slot, summary)
    scope = arguments['scope']
    if slot == 'sample_context_evidence':
        assignment = {'selection': arguments['selection'],
                      'proposed_annotation_ref': summary['proposed_annotation_ref'],
                      'evidence_refs': arguments['evidence_refs'], 'constraints': summary['constraints'],
                      'context': summary['context'],
                      **({'revision_origin': arguments['revision_origin']}
                         if arguments.get('revision_origin') is not None else {}),
                      'scope': scope, 'received_record_refs': passed_records(summary, scope, [])}
        selection = tuple(dict.fromkeys([COMMITTED, *arguments['return_fields']]))
    elif slot == 'published_evidence_assessment':
        given = arguments['assignment']
        assignment = {'version': 'literature_assignment',
                      'question_context_refs': given['question_context_refs'],
                      'literature_task': given['literature_task'],
                      'proposed_annotation_ref': summary['proposed_annotation_ref'],
                      **{name: given[name] for name in (REQUESTED_GRADING, REQUESTED_AGGREGATION) if given[name]},
                      'scope': scope,
                      'received_record_refs': passed_records(summary, scope, [])}
        assignment['received_record_refs'] = list(dict.fromkeys(
            [*assignment['received_record_refs'], *given['question_context_refs']]))
        selection = tuple(arguments['return_fields'])
    return ChildMessage(objective=arguments['objective'], message={'purpose': arguments['purpose'], 'scope': scope},
                        assignment=assignment, selection=selection)
