"""Credit: the page's credit is the filling of the expectation sheet of the commissioned organism, and nothing else. The
credit of one sheet update is the gain it made in the value of the sheet (``organism_expectation_sheet.expectation_gain`` of
the row states after the update over the row states before it: the update of the sheet produces the credit in the same
step). Every update puts only the leaf records not yet on the sheet onto the states the page holds, so one update's credit
is an increment.

The page's credit is ``credit_unit`` times the sum of the credit of its sheet updates, starting from 0.0 before any
update. A row state carries its earlier statements forward, so the value of the sheet never falls and no update's credit
is below 0. What a leaf read or stated earns nothing here until it is on the sheet. A repeat of a held statement, or a
weaker statement from the page's own paper, earns nothing. Nothing is bounded or rescaled."""
import math

from gene_annotation_episode.episodic_workflow.episode_support.literature.forms.organism_expectation_extraction import (
    ROW_KEYS)

ROW_COUNT = sum(len(keys) for keys in ROW_KEYS.values())   # the rows the sheet of one organism can have


def credit(summary, records):
    task = summary['task']
    value = task['credit_unit'] * math.fsum(summary['sheet_update_credits'])
    if not math.isfinite(value):
        raise ValueError('literature_finite_task_credit_required')
    return value


def max_potential(summary, records, action_type, arguments, ctx):
    """The most the episode's credit can rise if ``action_type`` is taken as the next unit (``arguments`` None: over
    every arguments that type can take now). The page's paper is one source, so on every row its statements are one group:
    the row gains at most the strongest strength of that group, at most 1. The sheet of one organism has at most
    ``ROW_COUNT`` rows (every kind with every sub-key), so the credit is at most ``credit_unit`` times ``ROW_COUNT`` and a
    rise is at most that minus the credit held now (not
    below 0). Only a leaf child, ``chunk``, ``table`` or ``report``, and ``update_sheet`` (with a leaf record held; without
    one a sheet update cannot exist) can raise it; ``assess_content`` has max potential 0.
    ``action_type`` is the name the runner records: a tool name (``task.TOOLS``) or a child slot (``task.CHILD_SLOTS``); any other name raises."""
    from . import task as episode_task
    if action_type not in episode_task.TOOLS and action_type not in episode_task.CHILD_SLOTS:
        raise ValueError('max_potential_unknown_action_type:' + repr(action_type))
    if action_type in episode_task.CHILD_SLOTS or (action_type == 'update_sheet' and summary['unused_leaf_record_refs']):
        return max(0.0, summary['task']['credit_unit'] * ROW_COUNT - credit(summary, records))
    return 0.0
