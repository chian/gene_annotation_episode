"""The validity fix of a model's answer (the owner, 2026-11-27: "a fix for a bad answer is different than a decision
gate. that's merely a return for fix judge or a fixing LLM call. That is allowed as part of task.py (which should have
an LLM call to make sure commands are valid)").

An episode's ``action`` calls these when the answer cannot be made into a command at all: it does not fit the schema
it was asked in, or it names what does not exist. The fixing call shows the model its own answer and what is invalid
in it, and asks for the same command in a valid form. Nothing here judges the choice: whether a valid command is worth
taking, is a repeat or comes in the wrong order is the model's decision and is never looked at here."""
from jsonschema import Draft202012Validator

from method_loop import FixRequest

FIX_INSTRUCTIONS = (
    'Your answer could not be made into a command. `your_answer` is what you gave; `invalid` lists what is wrong with '
    'its form (`at`: where in the answer, `rule`: what it must satisfy, `choose_from`: the values that exist, when '
    'there are such). Give the SAME command again in a valid form. Do not choose a different action: repair only '
    'what `invalid` names.')


def form_problems(answer, schema):
    """Where ``answer`` does not fit ``schema``: one row per fault, ``{'at': [path], 'rule': the schema keyword it
    breaks}``, in a fixed order; empty when it fits."""
    return [{'at': [str(part) for part in error.absolute_path], 'rule': str(error.validator)}
            for error in sorted(Draft202012Validator(schema).iter_errors(answer),
                                key=lambda error: ([str(part) for part in error.absolute_path], str(error.validator)))]


def missing(at, value, existing):
    """One row for a value the answer names at ``at`` that does not exist: ``existing`` are the values that do."""
    return {'at': list(at), 'rule': 'names_what_does_not_exist', 'named': value, 'choose_from': sorted(existing)}


def fix_request(role, schema, answer, invalid):
    """The fixing call for ``answer`` with the faults ``invalid`` (rows of ``form_problems`` and ``missing``): the same
    role and output schema as the decision's own request."""
    return FixRequest(role, FIX_INSTRUCTIONS, {'your_answer': answer, 'invalid': invalid}, schema)
