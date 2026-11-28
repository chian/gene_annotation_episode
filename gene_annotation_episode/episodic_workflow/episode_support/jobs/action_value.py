"""The action-value calculation: is a costly action worth it, and is a cheaper one about as good?

These are pure functions that inform the model's pick of a costly action (a job launch, a child commission). They
are not a yield estimator and decide no stopping, and they refuse nothing.

The model states its prediction with the pick: the candidate annotations it compares, its present support for
each (``current_support``, summing to one) and, for each possible outcome of the action, its probability and the
support after it (``support_after``). The action is valued by how well it tells the candidates apart:

- ``discrimination(prediction)``: the expected fall in uncertainty about which candidate is right, as a fraction
  of the present uncertainty (entropy of the support). One when every outcome settles the question, zero when no
  outcome changes the support;
- ``expected_gain(band, d, correction)``: the kind's typical gain band (``{'low', 'typical', 'high'}``, from the
  estimate table's ``kind_statistics`` or the episode's settings) times ``d`` times the kind's correction;
"""
from __future__ import annotations

import math

TOLERANCE = 1e-9


def _distribution(values, what):
    if (not isinstance(values, (list, tuple)) or not values
            or any(type(value) not in (int, float) or not math.isfinite(value) or value < 0 for value in values)
            or abs(math.fsum(values) - 1) > TOLERANCE):
        raise ValueError(what + '_must_be_nonnegative_numbers_summing_to_one')
    return list(values)


def entropy(support):
    """The entropy (natural logarithm) of a support vector."""
    return -math.fsum(value * math.log(value) for value in _distribution(support, 'support') if value > 0)


def discrimination(prediction):
    """The expected fractional fall in entropy of the candidates' support over the predicted outcomes."""
    present = entropy(prediction['current_support'])
    outcomes = prediction['outcomes']
    _distribution([outcome['probability'] for outcome in outcomes], 'outcome_probabilities')
    if any(len(outcome['support_after']) != len(prediction['current_support']) for outcome in outcomes):
        raise ValueError('support_after_must_have_one_number_per_candidate')
    if present == 0:
        return 0.0
    after = math.fsum(outcome['probability'] * entropy(outcome['support_after']) for outcome in outcomes)
    return (present - after) / present


def definitive_outcomes(prediction, definitive_support):
    """The labels of the outcomes whose support gives one candidate at least ``definitive_support``."""
    return [outcome['label'] for outcome in prediction['outcomes']
            if max(_distribution(outcome['support_after'], 'support_after')) >= definitive_support]


def expected_gain(band, d, correction):
    """The gain expected of an action of a kind with the gain band ``band``: ``{'value', 'lower', 'upper'}``."""
    scale = d * correction
    return {'value': band['typical'] * scale, 'lower': band['low'] * scale, 'upper': band['high'] * scale}


__all__ = ['definitive_outcomes', 'discrimination', 'entropy', 'expected_gain']
