"""Continuation: the forecast controller (``ForecastYieldController``) over the differential credit. The credit (``credit.py``)
is a sum that grows with every admitted candidate annotation and every differential and has no fixed maximum, but every
action the head offers has a ceiling (``credit.ceiling``: the most the credit can rise if that action is the next unit). The
forecast of an offered action is therefore a formula, not the model's estimate: the share of its ceiling such actions realized
before (this episode's units and the estimate ledger's history of the kind ``structural_homology_evidence:<action type>``)
times the ceiling. The episode stops when no offered action's forecast exceeds its expected seconds times the exchange rate
and no parked job is owed its continuation (``yield_control``, section ``ForecastYieldController``; the design is
``docs/plan/designs/forecast_yield_controller.md``).

The controller is opened through the library's ``checked_yield_declaration`` (the declaration for the task key
``A102:a102_structural_correspondence`` as ``read_from_parent`` reads it must name exactly this credit definition,
``A102DifferentialCredit().as_record()``, and the kind ``forecast``) and ``open_yield_controller``, which takes the
declaration's ``parameters`` (the estimator's settings), ``cost`` (``exchange_rate``, ``job_kinds``) and
``forget_old_rows``. The run's continuation declares
``exchange_rate`` 0.006, ``forget_old_rows`` true and ``job_kinds`` ``{}``. PROVISIONAL: 0.006 is A101's value (the owner on a
first figure: "you have to start somewhere that's fine"); it is A101's rate for A101's credit scale and is to be re-derived from
A102's own resolved forecast rows after the first real runs (``docs/plan/designs/a102_head.md``). It reads what
``read_from_parent`` produced (the task key), never the assignment; the declarations are this episode's settings
(``settings['yield_bindings']``).

The definition each action's learned shares are on (``forecast_definitions``: per action type, the digest of the credit
definition record and that action's own ceiling name, ``credit.CEILINGS``) is handed to the controller.

The forecast of a step is a weighting of the math and the ledger: this episode's math estimate
(``accumulation_math(CONTROL)``: the accumulation yield estimator's fit over this run's units of the step, with this
episode's own ``CONTROL``) and the ledger's history of the step, the ledger counting by how much of it there is
(``ledger_strength_rows``); with no such history it is the math alone."""
from gene_annotation_episode.episodic_workflow.episode_support.configuration.yield_declarations import (
    checked_yield_declaration, forecast_definitions, open_yield_controller)
from yield_control import ADAPTIVE_CONTROL, AccumulationControl, accumulation_math, expected_seconds_from_history

from .credit import CEILINGS, A102DifferentialCredit


# How much of the ledger's history of a step gives the ledger half of that step's forecast; the declaration's
# ``parameters`` may state ``ledger_strength_rows`` in place of this value.
LEDGER_STRENGTH_ROWS = 2.0
# This episode's own settings of the accumulation yield estimator, whose fit is its math estimate.
CONTROL = AccumulationControl(ADAPTIVE_CONTROL.threshold, ADAPTIVE_CONTROL.gamma, ADAPTIVE_CONTROL.rho,
                              streak_length=ADAPTIVE_CONTROL.streak_length, window_size=2, subsample_size=2,
                              alpha=ADAPTIVE_CONTROL.alpha)


def yield_controller(initial_credit, settings, parent_input):
    projector = A102DifferentialCredit()
    declaration = checked_yield_declaration(settings['yield_bindings'], parent_input['yield_task'],
                                            credit_definition=projector.as_record(),
                                            yield_method=projector.yield_method, code_prefix='scientific')
    return open_yield_controller(declaration['kind'], epoch='structural_homology_evidence', initial_credit=initial_credit,
                                 parameters={'ledger_strength_rows': LEDGER_STRENGTH_ROWS, **declaration['parameters']},
                                 cost=declaration['cost'],
                                 cost_estimator=expected_seconds_from_history,
                                 math_estimate=accumulation_math(CONTROL),
                                 forget_old_rows=declaration['forget_old_rows'],
                                 definition=forecast_definitions(projector.as_record(), CEILINGS))
