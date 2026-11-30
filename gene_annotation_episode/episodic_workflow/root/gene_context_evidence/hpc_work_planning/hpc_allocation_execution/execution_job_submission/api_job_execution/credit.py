"""Credit: the operational credit of the API job. A usable original handoff earns the handoff unit once, and each
record the service operations acquired earns the acquired-record unit (the two positive units of the old
configuration, ``handoff_unit`` and ``acquired_record_unit``). The units and the counts come from the tools'
outcomes through the summary: the episode's credit has no services and no settings.

Credit is not bounded here. It may pass the commissioned target when the operations acquire records beyond the
handoff (the completion controller then raises)."""


from method_loop import UNBOUNDED


def max_potential(summary, records, action_type, arguments, ctx):
    """The capabilities and the lookups earn nothing; an operation or a wait can acquire any number of records."""
    if action_type in ('api_operation', 'wait_for_service_job'):
        return UNBOUNDED
    return 0.0


def credit(summary, records):
    units = summary['credit_units']
    if units is None:
        return 0.0
    handoff = units['handoff_unit'] if summary['handoff_established'] else 0.0
    return handoff + units['acquired_record_unit'] * summary['acquired_record_count']
