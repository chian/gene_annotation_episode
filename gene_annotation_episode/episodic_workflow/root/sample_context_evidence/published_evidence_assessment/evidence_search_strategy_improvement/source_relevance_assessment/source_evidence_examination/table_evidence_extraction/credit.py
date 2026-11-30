"""Credit: the filling of the grading sheet the leaf saved and nothing else (owner, 2026-11-21: credit is earned through
filling out the grading sheet and nothing else). Counted as soon as a graded sheet is held: the library's ``sheet_amount``
over the sheets of the leaf's own finding, each sheet's own ``evidence_amount`` read through ``records``. ``credit_unit`` of
the commissioned task is the setting that makes the credit comparable with the other axes. A source lead (a model's note)
earns nothing and is returned only as information; a table region read earns nothing; a ``no_applicable_evidence``
declaration saves no sheet and earns nothing. An assessment is accepted only together with its saved contextual grading
sheet (the required grading of ``literature_required_grading`` runs in the same unit), so no accepted interpretation is
credited before its sheet exists. Never bounded, clamped or rescaled here. EXPERT_REVIEW: owner to confirm the measure."""
import math

from method_loop import UNBOUNDED

from gene_annotation_episode.episodic_workflow.episode_support.literature.grading.sample_context_evidence import (
    literature_credit_assignment as scoring)
from gene_annotation_episode.episodic_workflow.episode_support.literature.grading.sample_context_evidence.literature_required_grading import (
    requires_grading)
from gene_annotation_episode.episodic_workflow.episode_support.model_exchange.validity_fix import filled_form
from gene_annotation_episode.episodic_workflow.episode_support.findings.sample_context_evidence.scientific_findings import (
    FindingIdentity)
from gene_annotation_episode.episodic_workflow.episode_support.literature.readers.sample_context_evidence.literature_context_findings import (
    sheet_amount)
from gene_annotation_episode.episodic_workflow.episode_support.records.sample_context_evidence.domain import (
    ContractError, canonical)

VERSION = 'literature_sheet_credit'


def credit_binding(task_key, task):
    """The credit definition the model is shown."""
    return {'kind': VERSION, 'task': task_key, 'credit_unit': task['credit_unit'],
            'unit': 'one_distinct_graded_contextual_observation_in_a_held_sheet', 'revision_credit': False,
            'activity_credit': False, 'lead_credit': False, 'coverage_credit': False, 'annotation_support': 'separate'}


def fill_scoring_form(commit, *, text, goal, item, scope, proposed_annotation_ref, received_fact_display):
    """The start of credit assignment: the model puts the extracted commit into the scoring form (the grading of each
    relevant observation, or the source-grounded no-applicable-evidence declaration), returned as the filled form. ``None`` for a commit that needs no
    grading."""
    if not requires_grading(commit):
        return None
    context = scoring.scoring_context(text=text, item=item, commit=commit, scope=scope,
                                      proposed_annotation_ref=proposed_annotation_ref,
                                      received_fact_display=received_fact_display)
    return filled_form('credit_assignment', scoring.scoring_instructions(text=text, goal=goal), context,
                       scoring.scoring_schema(), scoring.scoring_problems(commit))


def lead_dispositions(summary, records):
    """The latest lead per canonical source for the commissioned annotation: information only. With no lead there is
    nothing to normalize."""
    if not summary['source_leads']:
        return []
    normalizer, current = FindingIdentity(records), {}
    for lead in summary['source_leads']:
        if lead['proposed_annotation_ref'] == summary['proposed_annotation_ref']:
            current[canonical(normalizer.source(lead['source_ref']))] = lead
    return list(current.values())


def credit(summary, records):
    """``credit_unit`` times the evidence amount of the sheets the leaf saved."""
    value = summary['task']['credit_unit'] * sheet_amount(records, summary['finding'])
    if not math.isfinite(value):
        raise ContractError('literature_finite_task_credit_required')
    return value


def max_potential(summary, records, action_type, arguments, ctx):
    """The most the credit can rise if ``action_type`` is the next unit. The one action, ``extract``, saves a sheet that
    counts as many observations as the table region holds, with no finite bound: ``UNBOUNDED``; any other action type is
    not offered and cannot earn."""
    if action_type != 'extract':
        return 0.0
    return UNBOUNDED
