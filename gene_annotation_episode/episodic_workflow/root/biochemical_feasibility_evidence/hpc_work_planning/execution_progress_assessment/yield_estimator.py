"""Continuation, carried from the old ``yield_estimator.py`` (``MonitorEpisodeYield.yield_controller`` and
``_monitor_information_yield``; README 7b: the monitor's information yield is the accumulation controller) and
``configuration.py`` (``MonitorConfiguration``).

The old monitor had two modes. With its own yield settings (exactly ``{kind: 'information_accumulation', cutoff >=
0, uncertainty_alpha in (0, 1)}``) it opened ``YieldController(epoch, initial_credit, cutoff,
YieldParameters(uncertainty_alpha=...))``; without them asking for the controller raised
``monitor_private_yield_binding_not_enabled``. Now: ``settings`` is this episode's entry of the run's
``continuation`` collaborator, ``{'cost': <number, >= 0>, 'parameters': {'uncertainty_alpha': ...}}``; an entry
without them raises the same error, but neither value reaches the controller. The controller is the accumulation
controller, a port of nano-graphrag's EstimatorController, configured by this Episode with its own ``CONTROL`` (the
shared fixed control ``FIXED_CONTROL`` with this episode's own window and minimum observed units); it takes no cost.
After at least the control's ``window_size`` units attempted and
``subsample_size`` observed it fits nano-graphrag's
yield model; a unit is flat when the upper bound of the expected next marginal (hypervolume) credit is at or below
gamma, fixed at 0.06; it stops after the control's ``streak_length`` flat units in a row. ``items`` is ``None``, so no item count ends it. Nothing
else ends this Episode."""
import math

from yield_control import AccumulationControl, AccumulationYieldController, FIXED_CONTROL

CONTROL = AccumulationControl(FIXED_CONTROL.threshold, FIXED_CONTROL.gamma, FIXED_CONTROL.rho,
                              streak_length=FIXED_CONTROL.streak_length,
                              window_size=2, subsample_size=2, alpha=FIXED_CONTROL.alpha)


def yield_controller(initial_credit, settings, parent_input):
    if 'cost' not in settings or 'parameters' not in settings:
        raise ValueError('monitor_private_yield_binding_not_enabled')
    cost, parameters = settings['cost'], settings['parameters']
    if isinstance(cost, bool) or not isinstance(cost, (int, float)) or not math.isfinite(cost) or cost < 0:
        raise ValueError('monitor_information_yield_values_invalid')
    alpha = parameters.get('uncertainty_alpha') if isinstance(parameters, dict) else None
    if isinstance(alpha, bool) or not isinstance(alpha, (int, float)) or not 0 < alpha < 1:
        raise ValueError('monitor_information_yield_values_invalid')
    return AccumulationYieldController('monitor', initial_credit, CONTROL, items=None)
