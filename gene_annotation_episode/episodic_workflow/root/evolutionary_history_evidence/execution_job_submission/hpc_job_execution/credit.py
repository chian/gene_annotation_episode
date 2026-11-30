"""Credit: the assignment's own practical requirement credit, from the summary.

The summary projects the assignment's progress requirements over the receipts of this Episode's commands (the
sum of the credits of the original requirement keys currently satisfied). It is cumulative and signed: losing a
previously established fact lowers it. It is never bounded, clamped or rescaled."""
import math


def credit(summary, records):
    return summary['progress']['credit']


def max_potential(summary, records, action_type, arguments, ctx):
    """The most the credit can rise if ``exec_command`` is the next unit: the credits of the requirements not
    satisfied now, each of which one command can satisfy (each credit is at least zero)."""
    return math.fsum(item['credit'] for item in summary['progress']['requirements'] if not item['satisfied'])
