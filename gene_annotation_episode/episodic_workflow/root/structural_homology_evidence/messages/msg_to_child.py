"""The commission of the child. A commission is controlled data only: the model chooses among values this episode holds
(``task.structure_search_fields``: a protein sequence of the scope, a database and a bound Foldseek resource of fixed sets, a held model
of the target or the fixed value that tells the child to obtain one, and where the commission ends), and this file builds the
child's assignment, in the child's own form, from those choices and this episode's summary. The model writes no assignment,
objective or message: the objective is this episode's own fixed text and the message is empty. A commission the child does not admit
fails.

Every record the child's code reads is named in a ``record_refs`` field of the assignment: the query subject record and, in
``input_refs``, every held record it names (a subject and its sequence artifact: ``_custody`` over the summary's ``named_refs``).
The decision chooses the step and the resource; the other fields of the commission are filled here by the model (``_commission``).
The child ``partner_cofolding`` is commissioned the same way (``_partner_cofolding``: no model, the ligands named in the assignment).
WHEN A HELD MODEL IS PASSED the row of the data product ``protein_structure_model`` goes in ``model_refs`` and, in ``input_refs``,
the artifact it names (the model file the child stages for the job): a data-product row passed alone does not hold the artifact it
names (``docs/plan/designs/a102_structure_search_episode.md``). When this episode holds an outstanding job of the search that the
commission names (``summary['structure_search_jobs']``), the commission continues it: code passes back, in custody, the records the
child returned for it, its handoff, status and closure rows with everything they name (the model file the job was given and its
identity: a continuation reads its model from the handoff row, so no model is passed), and nothing is submitted again. The credit
units are this episode's ``child_credit_units``: ``handoff_unit`` for the handoff, ``information_unit`` for an estimate held and a
status request that shows something new, ``acquired_record_unit`` for the graded result and ``model_unit`` for a model the child
obtained.

Required return fields: every kind of record the child returns for its job (handoff, status, closure and graded records), so that
this episode holds the job's rows, reads its state from them and can pass them back on a later visit."""
from episode_runtime import ChildMessage

from gene_annotation_episode.episodic_workflow.episode_support.jobs.foldseek_job_route import DATABASES
from gene_annotation_episode.episodic_workflow.episode_support.model_exchange.validity_fix import filled_form
from gene_annotation_episode.episodic_workflow.episode_support.tools.structure_search.structural_homology_evidence import (
    partner_cofolding as cofolding)
from gene_annotation_episode.episodic_workflow.episode_support.tools.structure_search.structural_homology_evidence.structure_search_child import (
    UNTIL)

from ..credit import COFOLDING_SLOT, OBTAIN, available_ligands, offered_cofolding_queries, outstanding, queries, refused

OBJECTIVES = {
    'structure_search': 'Search the target sequence against the structure database through a model of the target on the Foldseek '
                        'structure search server, in this one commission: obtain the model unless one is passed, estimate the '
                        'duration, launch the search and, when the commission goes to its result, monitor it until the service '
                        'has ended it and extract the graded result, and return what it established.',
    COFOLDING_SLOT: 'Co-fold the target with each of the ligand candidates on the PBS resource by Chai-1, in this one commission: '
                    'estimate the duration, launch the job and, when the commission goes to its result, monitor it until the '
                    'service has ended it and extract the graded result, and return what it established.',
}
REQUIRED_RETURN = {
    'structure_search': ('execution_handoff_refs', 'execution_check_refs', 'execution_closure_refs', 'graded_refs'),
    COFOLDING_SLOT: ('execution_handoff_refs', 'execution_check_refs', 'execution_closure_refs', 'graded_refs'),
}


def _custody(references, summary):
    """The held records ``references`` with every held record they name, and those name in turn (the summary's
    ``named_refs``): a pass carries only the records named, and the child's code follows the names (a subject to its sequence, a
    model row to its file)."""
    found, pending = [], list(references)
    while pending:
        reference = pending.pop(0)
        if reference not in found:
            found.append(reference)
            pending.extend(summary['named_refs'].get(reference, []))
    return found


def _structure_search(arguments, summary):
    """The assignment of one structure search: the query and its sequence in custody, the database, the resource, ``until``, the
    four credit units, the held model (its row in ``model_refs``, the row and the artifact it names in custody) when one is
    passed, and, when the commission continues an outstanding job of the same search, the records of that job passed back."""
    query, units = arguments['query_ref'], summary['child_credit_units']
    named = [ref for ref in _custody([query], summary) if ref != query]
    assignment = {'query_refs': [query], 'database': arguments['database'], 'resource_id': arguments['resource_id'],
                  'until': arguments['until'], 'handoff_unit': units['handoff_unit'],
                  'information_unit': units['information_unit'], 'graded_unit': units['acquired_record_unit'],
                  'model_unit': units['model_unit']}
    held = [job for job in summary['structure_search_jobs'] if job['outstanding'] and job['resource_id'] == arguments['resource_id']
            and job['identity']['query_ref'] == query and job['identity']['database'] == arguments['database']]
    if held:
        (job,) = held
        rows = [job['handoff_ref'], *job['check_refs'], *job['closure_refs']]
        assignment.update(handoff_refs=[job['handoff_ref']], check_refs=job['check_refs'], closure_refs=job['closure_refs'],
                          known_ended=job['known_ended'],
                          input_refs=list(dict.fromkeys([*named, *(ref for ref in _custody(rows, summary) if ref not in rows)])))
    elif arguments['model_ref'] != OBTAIN:
        model = arguments['model_ref']
        assignment.update(model_refs=[model], input_refs=list(dict.fromkeys(
            [*named, *(ref for ref in _custody([model], summary) if ref != model)])))
    else:
        assignment['input_refs'] = named
    return assignment


def _partner_cofolding(arguments, summary):
    """The assignment of one co-folding: the query and its sequence in custody, the ligands, the resource, ``until``, the three
    credit units (the child has no model: no ``model_unit``) and, when the commission continues an outstanding job of the same
    co-folding, the records of that job passed back (its handoff, status and closure rows with everything they name)."""
    query, units = arguments['query_ref'], summary['child_credit_units']
    named = [ref for ref in _custody([query], summary) if ref != query]
    assignment = {'query_refs': [query], 'ligands': list(arguments['ligands']), 'resource_id': arguments['resource_id'],
                  'until': arguments['until'], 'handoff_unit': units['handoff_unit'],
                  'information_unit': units['information_unit'], 'graded_unit': units['acquired_record_unit']}
    held = [job for job in summary['partner_cofolding_jobs'] if job['outstanding'] and job['resource_id'] == arguments['resource_id']
            and job['identity']['query_ref'] == query and set(job['identity']['ligands']) == set(arguments['ligands'])]
    if held:
        (job,) = held
        rows = [job['handoff_ref'], *job['check_refs'], *job['closure_refs']]
        assignment.update(handoff_refs=[job['handoff_ref']], check_refs=job['check_refs'], closure_refs=job['closure_refs'],
                          known_ended=job['known_ended'],
                          input_refs=list(dict.fromkeys([*named, *(ref for ref in _custody(rows, summary) if ref not in rows)])))
    else:
        assignment['input_refs'] = named
    return assignment


PARKED_TEXT = ('A parked job is always finished: this episode does not end while one is parked; once its expected remaining '
               'seconds have passed, or when none of your other actions is worth its cost, code commissions its continuation '
               '(until extracted) as the next unit without asking you; before then you may do other work worth its cost.')
INSTRUCTIONS = {
    'structure_search': (
        'Fill the four fields of the commission of the child structure_search (its resource_id is given): query_ref (a protein '
        'sequence of your scope; targets gives the molecule of each), database (the structure database; afdb-swissprot holds '
        'AlphaFold models of reviewed UniProt entries), model_ref (a model of that target in held_models, passed to the child as '
        'it is, or obtain_one: the child then obtains a model itself, from a source of its own choosing) and until. What until '
        'means: with until launched the child estimates the duration, launches the search and returns at once; the search then '
        'keeps running at the service, you can use your other actions while it runs, and the child is said to be parked. '
        + PARKED_TEXT + ' With until extracted the child follows the search to its end, waiting between status requests for as '
        'long as the search takes, and extracts the result into the graded sheet; it is also how a parked search is continued: '
        'while structure_search_jobs shows a search of the target as outstanding, commissioning the child again with the same '
        'query, database and resource, the model that search was given and until extracted continues that search and submits '
        'nothing (code passes back the records the child returned). A search of the same target, database and model that is '
        'graded, or that failed, is not commissioned again.'),
    COFOLDING_SLOT: (
        'Fill the three fields of the commission of the child partner_cofolding (its resource_id is given): query_ref (a protein '
        'sequence of your scope), ligands (two to four distinct ligand:<chemical component id> candidates from the ligand '
        'candidates you hold for that query, in cofoldable_ligands) and until. What until means: with until launched the child '
        'estimates the duration, launches the job and returns at once; the job then keeps running on the cluster, you can use '
        'your other actions while it runs, and the child is said to be parked. ' + PARKED_TEXT + ' With until extracted the '
        'child follows the job to its end, waiting between status requests for as long as it takes, and extracts the result into '
        'the graded sheet; it is also how a parked job is continued: while partner_cofolding_jobs shows a job of the query with '
        'these ligands as outstanding, commissioning the child again with the same query, ligands and resource and until '
        'extracted continues that job and submits nothing (code passes back the records the child returned). A ligand already '
        'co-folded for the query is not commissioned again.'),
}


def structure_search_options(summary):
    """The commissions of ``structure_search`` that can run now, one option per (target, database) not a repeat: the models held
    for the target (``obtain_one`` while it has none), or, while a search of the pair is outstanding, only its own model and
    ``until`` ``extracted`` (the job is continued)."""
    options = []
    for query in queries(summary):
        held = [row['id'] for row in summary['model_rows'] if row['query_ref'] == query]
        for database in DATABASES:
            job = outstanding(summary, query, database)
            if job:
                models = [row['id'] for row in summary['model_rows'] if row['settings']['sha256'] == job['identity']['model_sha256']]
                until = ['extracted']
            else:
                models = [model for model in held or [OBTAIN] if not refused(summary, query, database, model)]
                until = list(UNTIL)
            if models:
                options.append({'type': 'object', 'additionalProperties': False,
                                'required': ['query_ref', 'database', 'model_ref', 'until'],
                                'properties': {'query_ref': {'type': 'string', 'enum': [query]},
                                               'database': {'type': 'string', 'enum': [database]},
                                               'model_ref': {'type': 'string', 'enum': models},
                                               'until': {'type': 'string', 'enum': until}}})
    return options


def _cofolding_form(summary):
    return [{'type': 'object', 'additionalProperties': False, 'required': ['query_ref', 'ligands', 'until'],
             'properties': {'query_ref': {'type': 'string', 'enum': [query]},
                            'ligands': {'type': 'array', 'minItems': cofolding.LIGAND_COUNT[0],
                                        'maxItems': min(cofolding.LIGAND_COUNT[1], len(available_ligands(summary, query))),
                                        'items': {'type': 'string', 'enum': available_ligands(summary, query)}},
                            'until': {'type': 'string', 'enum': list(UNTIL)}}}
            for query in offered_cofolding_queries(summary)]


FORMS = {'structure_search': structure_search_options, COFOLDING_SLOT: _cofolding_form}


def _context(slot, summary):
    """What filling the commission of ``slot`` needs: the targets, the models and searches held, the child's jobs and the ligands
    held."""
    if slot == COFOLDING_SLOT:
        return {'targets': summary['targets'],
                'cofoldable_ligands': {query: available_ligands(summary, query) for query in offered_cofolding_queries(summary)},
                'cofolding_tests': summary['cofolding_test_rows'],
                'partner_cofolding_jobs': [{'query_ref': job['identity']['query_ref'], 'ligands': job['identity']['ligands'],
                                            'resource_id': job['resource_id'], 'outstanding': job['outstanding']}
                                           for job in summary['partner_cofolding_jobs']]}
    return {'targets': summary['targets'],
            'held_models': [{'row_ref': row['id'], 'query_ref': row['query_ref'], 'origin': row['settings']['origin'],
                             'residues': row['settings']['residues_covered'], 'mean_plddt': row['settings']['mean_plddt']}
                            for row in summary['model_rows']],
            'graded_searches': [{key: row[key] for key in ('source_ref', 'query_ref', 'database', 'hit_count', 'named_count',
                                                           'candidate_count')} for row in summary['graded_searches']],
            'structure_search_jobs': [{'query_ref': job['identity']['query_ref'], 'database': job['identity']['database'],
                                      'resource_id': job['resource_id'], 'outstanding': job['outstanding']}
                                     for job in summary['structure_search_jobs']]}


def _commission(slot, arguments, summary):
    """The commission of ``slot``: the arguments as they are when they already hold it (the resume of a parked job, code's own),
    else the arguments' resource and the form the model fills."""
    if 'query_ref' in arguments:
        return arguments
    schema = {'type': 'object', 'additionalProperties': False, 'required': ['commission'],
              'properties': {'commission': {'anyOf': FORMS[slot](summary)}}}
    context = {**_context(slot, summary), 'resource_id': arguments['resource_id']}
    answer = filled_form('message_to_child', INSTRUCTIONS[slot], context, schema, lambda answer: [])
    return {**arguments, **answer['commission']}


ASSIGNMENTS = {'structure_search': _structure_search, COFOLDING_SLOT: _partner_cofolding}


def msg_to_child(slot, arguments, summary):
    return ChildMessage(objective=OBJECTIVES[slot], message={},
                        assignment=ASSIGNMENTS[slot](_commission(slot, arguments, summary), summary),
                        selection=REQUIRED_RETURN[slot])
