"""Credit: what the expectation sheet this head holds (the row states its latest literature commission returned) has
over the sheet it was given, for the commissioned organism (``organism_expectation_sheet.expectation_gain``; the sheet it
was given is empty when it was given none). Counted as soon as a returned sheet is held; nothing the model writes turns
it on or off. A repeat of a held statement or a weaker statement from a source already on a row adds nothing, and it
never falls. A child's returned credit is never added. Never bounded, clamped or rescaled."""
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
    """The most the credit can rise if the action ``action_type`` is the next unit.

    * ``literature``: a further paper can always add. A row the sheet does not hold yet gains the strength of its first
      source, and a row it holds gains from every further independent source that source's strength divided by its
      rank among the row's sources; the number of papers the child's searches reach has no finite bound, so nothing
      held now bounds the rise: ``UNBOUNDED``."""
    if action_type == 'literature':
        return UNBOUNDED
    raise LookupError('no_such_action_type:' + str(action_type))
