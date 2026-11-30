"""Credit: what the expectation sheet this episode holds (the row states its latest page child returned) has over the
sheet it was given, for the commissioned organism (``organism_expectation_sheet.expectation_gain``; the sheet it was given
is empty when it was given none). Counted as soon as a returned sheet is held; nothing the model writes turns it on or
off. A repeat of a held statement or a weaker statement from a source already on a row adds nothing, and it never falls.
A child's returned credit is information in the summary and is never added. Never bounded, clamped or rescaled."""
from method_loop import UNBOUNDED
import math

from gene_annotation_episode.episodic_workflow.episode_support.literature.grading.organism_expectation_sheet import (
    expectation_gain)


def credit(summary, records):
    value = expectation_gain(records, summary['sheet_state_refs'], summary['given_sheet_state_refs'],
                             summary['taxon_id'])
    if not math.isfinite(value):
        raise ValueError('literature_finite_task_credit_required')
    return value


def max_potential(summary, records, action_type, arguments, ctx):
    """The most the credit can rise if ``action_type`` is taken as the next unit. A call the episode does not offer
    earns 0. The page child can return statements on rows the sheet does not hold yet or stronger ones on rows it holds
    (it can acquire and read new sources), by an amount nothing held now bounds: ``UNBOUNDED``. The provider search,
    Jev's measurement and the pick of a hit change no sheet: 0."""
    from .task import offered_actions
    if action_type not in offered_actions(summary, ctx):
        return 0.0
    if action_type == 'page':
        return UNBOUNDED
    return 0.0
