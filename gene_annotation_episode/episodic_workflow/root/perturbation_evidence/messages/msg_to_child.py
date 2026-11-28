"""The commissions of this episode's five children (carried from the old ``to_child_published_evidence_assessment.py``
(role ``literature``), ``to_child_execution_job_submission.py`` (role ``launch``), ``to_child_execution_progress_
assessment.py`` (role ``monitor``), ``to_child_execution_result_acquisition.py`` (role ``results``) and
``to_child_perturbation_evidence.py`` (the recursive role) at 97308b94c).

The old ``prepare_*`` validated the child scope, expanded the report contract form from the fact sources the child
binding required, checked the initial report against the interpretation schema, checked the role against the allowed
children, checked the binding path, materialized the launch instructions and let the child binding's
``prepare_assignment`` build the child's assignment from the model's assignment. Here each child declares what it
returns and this commission selects the fact sources it wants (the old fact-source names: the ones the old
``required_return_sources`` required and the ones the model asks for in ``return_facts``); the assignment is the
child's own: nothing is checked here, a commission the child does not admit fails, and a record this episode does not
hold fails the run. The child's scope is this episode's own (the old model-selected sub-scope is not carried).

``literature``: ``literature_assignment`` from the model's records and the one task, ``verified_source_leads`` (the
task's ``credit_unit`` is this episode's own, where the old child binding filled it), the proposed annotation of this
episode (a child may not change it), the scope and every record this episode names for the child: the question context
and the proposed annotation. No source is named: a paper reaches the chain only through its search.

``launch``: ``execution_launch_assignment`` from the model's arguments, the scope and ``handoff_unit`` which
``task.action`` took from the settings; the resources that already have a usable handoff from earlier launches of this
episode are passed as ``received_handoff_resources`` (the old initial known handoff records).

``monitor``: ``monitor_assignment`` for one job this episode holds as outstanding (``summary['outstanding_jobs']``):
the job's handoff row of the job ledger and the check rows of it this episode holds, passed in custody, the fields
the model asked to be observed and ``information_unit`` which ``task.action`` took from the settings. The model names
the job by its held handoff reference; it writes no assignment.

``results``: ``execution_results_assignment`` (the handoff, named in custody, the selector and the API service of
the original job).

``perturbation_evidence``: the old ``prepare_invocation``: the selection and revision origin of a ``process.revise``
preparation, the proposed annotation inherited from this episode, the records of evidence and the constraints the
model chose (this episode's own when it chose none), this episode's task context, the scope and the records the
child reads through them. The closed-commission replay of the old method is the system's resume."""
from episode_runtime import ChildMessage

from gene_annotation_episode.episodic_workflow.episode_support.jobs.job_progress import FIELDS as JOB_PROGRESS_FIELDS
from gene_annotation_episode.episodic_workflow.episode_support.forms.boundary_validation import (
    ModelOutputError, parse_json_object)
from gene_annotation_episode.episodic_workflow.episode_support.model_exchange.validity_fix import (
    filled_form, missing)
from gene_annotation_episode.episodic_workflow.episode_support.records.perturbation_evidence.domain import REF, obj

LITERATURE_VERSION = 'literature_assignment'
LAUNCH_VERSION = 'execution_launch_assignment'
MONITOR_VERSION = 'monitor_assignment'
RESULTS_VERSION = 'execution_results_assignment'
# The sources the old ``required_return_sources`` of each child binding required, plus the ones that keep this
# episode's summary informed (a launch's completion). A monitor always returns its credit, its finding and its
# check rows (``check_refs``); nothing more of it is required here.
REQUIRED = {'literature': (), 'launch': ('execution_handoff_refs',), 'monitor': (),
            'results': (), 'perturbation_evidence': ('perturbation_evidence_results', 'committed_record_refs')}
ALWAYS = {'literature': (), 'launch': ('execution_completed',), 'monitor': (),
          'results': ('execution_completed',), 'perturbation_evidence': ()}


MONITOR_FIELDS = (*JOB_PROGRESS_FIELDS, 'log_windows')
FACTS = {
    'literature': ('literature_source_lead_dispositions',),
    'launch': ('execution_handoff_refs', 'execution_result_refs', 'execution_completed',
               'bvbrc_appservice_support_refs', 'bvbrc_application_outcomes'),
    'monitor': ('job_returncode', 'job_duration_seconds', 'job_elapsed_seconds', 'stdout_bytes', 'stderr_bytes',
                'log_window_refs', 'event_receipt_refs'),
    'results': ('execution_handoff_refs', 'execution_completed', 'bvbrc_appservice_support_refs',
                'bvbrc_application_outcomes'),
    'perturbation_evidence': ('perturbation_evidence_results', 'committed_record_refs'),
}
TEXT = {'type': 'string', 'minLength': 1}
NULL = {'type': 'null'}
# Strict provider output has no open object: a record whose fields the contract leaves open travels as JSON text.
OPEN_RECORD = {'type': 'string', 'minLength': 1, 'description': 'JSON encoding of one JSON object.'}
OPEN_RECORDS = {'type': 'array', 'items': OPEN_RECORD}
UNIQUE_REFERENCES = {'type': 'array', 'items': REF, 'uniqueItems': True}
# The one literature task the commission carries (the old ``task_schema`` of the published evidence assessment, its
# ``verified_source_leads`` kind): the credit unit is this episode's own.
LITERATURE_TASK = {'evidence_axis': 'A106', 'kind': 'verified_source_leads'}

COMMISSION = {
    'literature': 'Commission the search of the published literature for evidence that bears on the assigned '
                  'question: the records that give the question context (question_context_refs). The chain '
                  'searches, picks and examines the papers itself; you hand it no paper. It returns its credit, '
                  'the controlled features of its graded sheets and, selected, the sources it verified as leads.',
    'launch': 'Commission the launch of permitted concrete execution requests on explicit resource ids: requests '
              '(resource_id -> request), the immutable input versions, the constraints, optionally a pinned '
              'launch-instruction selection and the records the job inputs name (record_refs). It returns the '
              'references of the usable handoffs.',
    'monitor': 'Commission one check of the progress of a job you hold as outstanding: requested_fields (what the '
               'monitor may observe of it). It returns its credit, what it found of the job (its state, whether '
               'its results are available) and its check records; return_facts selects its measurements.',
    'results': 'Commission the acquisition of the original results of a launched job through its handoff '
               '(handoff_ref, a handoff this episode holds), a selector naming which results and the API service of '
               'the original job. It returns the retained result records.',
    'perturbation_evidence': 'Commission a child of this process: copy result.selection and revision_origin of a '
                             'process_revise preparation into it, with the records of evidence and the constraints '
                             'the child investigates under. It returns its credit, finding and, selected, its '
                             'process results and committed records.',
}
INSTRUCTIONS = ('Fill the form of the commission to the child. `commission` says what the child does and what the '
                'form asks; `held_record_refs` are the records you hold; `own_outcomes` are your own earlier outcomes.')
FORMS = {
    'literature': lambda summary, job: obj({'question_context_refs': UNIQUE_REFERENCES,
                                            'return_facts': facts('literature')}),
    'launch': lambda summary, job: obj({'requests': OPEN_RECORD, 'immutable_input_versions': OPEN_RECORDS,
                                        'constraints': OPEN_RECORD, 'launch_instructions': {'anyOf': [OPEN_RECORD, NULL]},
                                        'record_refs': UNIQUE_REFERENCES, 'return_facts': facts('launch')}),
    'monitor': lambda summary, job: obj({'requested_fields': {'type': 'array', 'items': {'enum': list(MONITOR_FIELDS)},
                                                              'uniqueItems': True},
                                         'return_facts': facts('monitor')}),
    'results': lambda summary, job: obj({'handoff_ref': REF, 'selector': OPEN_RECORD, 'service': TEXT,
                                         'return_facts': facts('results')}),
    'perturbation_evidence': lambda summary, job: obj({
        'selection': OPEN_RECORD, 'revision_origin': OPEN_RECORD,
        'evidence_refs': {'anyOf': [UNIQUE_REFERENCES, NULL]}, 'constraints': {'anyOf': [OPEN_RECORD, NULL]},
        'return_facts': facts('perturbation_evidence')}),
}
EXTRA_CONTEXT = {
    'literature': lambda summary, job: {'proposed_annotation_ref': summary['proposed_annotation_ref']},
    'launch': lambda summary, job: {'handoff_resources': summary['handoff_resources']},
    'monitor': lambda summary, job: {'job': {name: job[name] for name in (
        'handoff_ref', 'job', 'resource_id', 'kind', 'submitted_at', 'latest_check')}},
    'results': lambda summary, job: {'handoff_refs': summary['handoff_refs']},
    'perturbation_evidence': lambda summary, job: {
        'last_local_outcome': summary['last_local_outcome'], 'evidence_refs': summary['evidence_refs'],
        'constraints': summary['constraints']},
}
NAMED_RECORDS = {'literature': ('question_context_refs',), 'launch': ('record_refs',), 'results': ('handoff_ref',),
                 'perturbation_evidence': ('evidence_refs',)}


OPEN_FIELDS = {'literature': (), 'launch': ('requests', 'immutable_input_versions', 'constraints', 'launch_instructions'),
               'monitor': (), 'results': ('selector',),
               'perturbation_evidence': ('selection', 'revision_origin', 'constraints')}


def facts(slot):
    return {'type': 'array', 'items': {'enum': list(FACTS[slot])}, 'uniqueItems': True}


def decoded(value):
    """An open record as the JSON text it travelled in (an array of them, or null, as the field is)."""
    if value is None:
        return None
    if isinstance(value, list):
        return [parse_json_object(item) for item in value]
    return parse_json_object(value)


def filled(slot, arguments, summary):
    """The commission form of the child, filled by the model: asked here, checked against its schema and the records
    this episode holds, and asked again in a valid form while it does not fit. Its open records are decoded."""
    job = None
    if slot == 'monitor':
        job = {item['handoff_ref']: item for item in summary['outstanding_jobs']}[arguments['handoff_ref']]
    schema = FORMS[slot](summary, job)
    context = {'commission': COMMISSION[slot], 'held_record_refs': summary['held_record_refs'],
               'own_outcomes': summary['own_outcomes'], **EXTRA_CONTEXT[slot](summary, job)}
    held = summary['held_record_refs']

    def problems(answer):
        invalid = []
        for field in OPEN_FIELDS[slot]:
            try:
                decoded(answer[field])
            except ModelOutputError:
                invalid.append({'at': [field], 'rule': 'json_object_text'})
        for field in NAMED_RECORDS.get(slot, ()):
            value = answer[field]
            if value is None:
                continue
            for index, reference in (enumerate(value) if isinstance(value, list) else [(None, value)]):
                if reference not in held:
                    invalid.append(missing([field] + ([] if index is None else [index]), reference, held))
        return invalid

    form = filled_form('message_to_child', INSTRUCTIONS, context, schema, problems)
    return {key: decoded(value) if key in OPEN_FIELDS[slot] else value for key, value in form.items()}


def selection(slot, form, *extra):
    """The selected return fields: those the old binding required, those this episode's summary reads and those
    the model asked for, once each and in a fixed order."""
    return tuple(dict.fromkeys((*REQUIRED[slot], *ALWAYS[slot], *extra, *form['return_facts'])))


def literature(arguments, summary, form):
    task = {**LITERATURE_TASK, 'credit_unit': summary['task']['credit_unit']}
    received = [*form['question_context_refs'], summary['proposed_annotation_ref']]
    assignment = {'version': LITERATURE_VERSION, 'question_context_refs': form['question_context_refs'],
                  'literature_task': task, 'proposed_annotation_ref': summary['proposed_annotation_ref'],
                  'scope': summary['scope'], 'received_record_refs': list(dict.fromkeys(received))}
    return assignment, selection('literature', form, 'literature_source_lead_dispositions')


def launch(arguments, summary, form):
    assignment = {'version': LAUNCH_VERSION, 'requests': form['requests'],
                  'immutable_input_versions': form['immutable_input_versions'],
                  'constraints': form['constraints'], 'scope': summary['scope'],
                  'handoff_unit': arguments['handoff_unit']}
    if form['launch_instructions'] is not None:
        assignment['launch_instructions'] = form['launch_instructions']
    assignment['record_refs'] = form['record_refs']
    if summary['handoff_resources']:
        assignment['received_handoff_resources'] = summary['handoff_resources']
    return assignment, selection('launch', form)


def monitor(arguments, summary, form):
    """The commission of the monitor for one outstanding job. The job is passed as records in custody, never by
    name: the handoff row of the job ledger this episode holds and the check rows of that job it holds (earlier
    monitors returned them in ``check_refs``), as the baseline of the new check. A handoff this episode does not
    hold as an outstanding job fails here with its ``KeyError``."""
    job = {item['handoff_ref']: item for item in summary['outstanding_jobs']}[arguments['handoff_ref']]
    assignment = {'version': MONITOR_VERSION, 'handoff_refs': [job['handoff_ref']],
                  'known_progress_refs': job['record_refs'][1:], 'dependency_handoff_refs': [],
                  'requested_fields': list(form['requested_fields']),
                  'information_unit': arguments['information_unit']}
    return assignment, selection('monitor', form)


def results(arguments, summary, form):
    assignment = {'version': RESULTS_VERSION, 'handoff_ref': [form['handoff_ref']],
                  'selector': form['selector'], 'service': form['service']}
    return assignment, selection('results', form)


def own_kind(arguments, summary, form):
    evidence = summary['evidence_refs'] if form['evidence_refs'] is None else form['evidence_refs']
    assignment = {'selection': form['selection'], 'proposed_annotation_ref': summary['proposed_annotation_ref'],
                  'evidence_refs': evidence,
                  'constraints': summary['constraints'] if form['constraints'] is None else form['constraints'],
                  'context': summary['context'], 'revision_origin': form['revision_origin'],
                  'scope': summary['scope'],
                  'received_record_refs': list(dict.fromkeys([summary['proposed_annotation_ref'], *evidence,
                                                              *summary['received_record_refs']]))}
    return assignment, selection('perturbation_evidence', form)


COMMISSIONS = {'literature': literature, 'launch': launch, 'monitor': monitor, 'results': results,
               'perturbation_evidence': own_kind}
# No text passes: the objective is fixed by the slot and the message is empty (controlled messaging).
OBJECTIVES = {'literature': 'assess_published_evidence', 'launch': 'launch_execution_requests',
              'monitor': 'assess_execution_progress', 'results': 'acquire_execution_results',
              'perturbation_evidence': 'revise_perturbation_process'}


def msg_to_child(slot, arguments, summary):
    assignment, selected = COMMISSIONS[slot](arguments, summary, filled(slot, arguments, summary))
    return ChildMessage(objective=OBJECTIVES[slot], message={},
                        assignment=assignment, selection=selected)
