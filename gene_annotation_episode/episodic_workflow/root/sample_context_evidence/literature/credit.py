"""Credit: what the expectation sheet this episode holds (the row states its latest strategy child returned) has over
the sheet it was given, for the commissioned organism (``organism_expectation_sheet.expectation_gain``; the sheet it was
given is empty when it was given none). Counted as soon as a returned sheet is held; nothing the model writes turns it on
or off. A repeat of a held statement or a weaker statement from a source already on a row adds nothing, and it never
falls. A child's returned credit is information in the summary and is never added. Never bounded, clamped or rescaled."""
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

    * ``strategy``: the child can return statements on rows the sheet does not hold yet or stronger ones on rows it
      holds, by an amount nothing held now bounds (the number of sources it can reach has no finite bound):
      ``UNBOUNDED``.
    * ``state_query``: it only reads records this episode holds and changes no sheet: 0."""
    if action_type == 'strategy':
        return UNBOUNDED
    if action_type == 'state_query':
        return 0.0
    raise LookupError('no_such_action_type:' + str(action_type))
