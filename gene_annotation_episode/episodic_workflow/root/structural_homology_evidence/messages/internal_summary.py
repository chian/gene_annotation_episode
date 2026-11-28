"""Where the episode stands, as a pure function of the loop's view: the commission, one row per completed unit (a child
commission), what the child reported, the graded searches and the models the episode holds, the job rows of the child's jobs, the
candidates with their scores and the controller's yield table.

GROUPING. ``held_groupings`` are the groupings of its candidates the head has kept (``apply_grouping.held_groupings``) and
``grouping_in_force`` is the commission's grouping (``candidate_groups``) once it is kept, else ``None``. The candidate table the
model is shown (``credit_table``) is read under the grouping in force (a candidate that is a group carries ``members``); the
finding keeps ``candidates`` as found, and adds ``grouped_candidates`` (every product candidate of the grouped table, a candidate
in no group as a group of one) while a grouping is in force.

For the commission (``task.structure_search_fields``, ``msg_to_child``) the summary also holds what a commission is chosen from and
built with: ``held_sequences`` (the held records that carry a sequence, each with its molecule), ``model_rows`` (the held data-product
rows of kind ``protein_structure_model``, each with the target it was made from), ``graded_searches`` (the searches graded: what the
decision shows), ``held_searches`` (per target the ``[database, model SHA-256]`` of each graded search, read by the credit's own reader:
what the commission's check refuses to run again), ``structure_search_jobs`` (the child's jobs, read ONLY from the job ledger rows
the head holds: their request, identity, state and rows) and ``partner_cofolding_jobs`` (the same for the child ``partner_cofolding``), ``cofolding_test_rows`` (one row per graded co-folding held:
its source, target, ligands and counts), ``held_ligands`` (per target the ligand candidates the head holds, ``ligand:<id>``, the
leading one first: what a co-folding commission is chosen from) and ``named_refs`` (for each held record, job ledger rows included, the held
records it names: what travels in custody beside it).

For the tools the summary holds ``search_inputs`` (``partner_contacts.partner_search_inputs``, which extends ``site_correspondence.
search_inputs``: each graded search with its raw result, model, hit-metadata product and whether this episode holds them, and for a
``pdb100`` search whether its metadata carries the partner metadata and the partner candidates it makes possible: what a site or a
partner request is checked against). For ``site_correspondence`` it holds ``held_site_tests``
(per target the ``[search source reference, site source]`` pairs graded, read by the credit's own reader) and ``site_test_rows``
(one row per site test held: its source, the search, the site source and the counts of its sheet). For ``partner_contacts`` it holds
``held_partner_analyses`` (per target the search source references analysed, read by the credit's own reader) and
``partner_test_rows`` (one row per analysis held: its source, the search and the counts of its contacts sheet). For
``ligand_transplants`` it holds ``held_transplant_models`` (per target the model references tested, read by the credit's own reader)
and ``transplant_test_rows`` (one row per test held: its source, its model, the outcome and the counts of its sheet). For an RNA
target: ``held_rna_scans`` and ``held_rna_agreements`` (per target the scan source references held, and those whose agreement is
tested, read by the credit's own reader), ``rna_scan_inputs`` (each held scan with its target, database and the families it lists:
what an agreement request is checked against), ``rna_scan_test_rows`` and ``rna_agreement_test_rows`` (one row per test held: its
source, its target and the counts of its sheet).

``returned_refs`` are the record lists ``final_to_parent`` returns (``committed_record_refs``, ``execution_handoff_refs``,
``execution_check_refs``, ``execution_closure_refs``, ``data_product_refs``), each CLOSED UNDER NAMING by
``job_records.returned_with_names`` (the records chosen with everything they name, recursively, among the held records), as every
child's returned lists are: the parent holds what a returned record names."""
from gene_annotation_episode.episodic_workflow.episode_support.grading.structural_homology_evidence.candidate_grouping import (
    member_of)
from gene_annotation_episode.episodic_workflow.episode_support.grading.structural_homology_evidence.candidate_measurements import (
    candidate_table, held_partner_analyses, held_rna_agreements, held_rna_scans, held_searches, held_site_tests, held_sources, held_transplant_models,
    matched_proteins)
from gene_annotation_episode.episodic_workflow.episode_support.grading.structural_homology_evidence.tool_grading_artifacts import (
    source_tool_grading_entries)
from gene_annotation_episode.episodic_workflow.episode_support.jobs.job_records import (
    named_records, outstanding_jobs, returned_with_names)
from gene_annotation_episode.episodic_workflow.episode_support.records.data_products import products
from gene_annotation_episode.episodic_workflow.episode_support.records.progress_views import yield_table
from gene_annotation_episode.episodic_workflow.episode_support.tools.structure_search.structural_homology_evidence.apply_grouping import (
    TOOL_NAME as GROUPING_TOOL, held_groupings)
from gene_annotation_episode.episodic_workflow.episode_support.tools.structure_search.structural_homology_evidence.foldseek_search import (
    APPLICATION, MODEL_KIND, graded_rows, target_sequence)
from gene_annotation_episode.episodic_workflow.episode_support.tools.structure_search.structural_homology_evidence.ligand_transplants import (
    PROVIDER as TRANSPLANT_PROVIDER)
from gene_annotation_episode.episodic_workflow.episode_support.tools.structure_search.structural_homology_evidence.partner_cofolding import (
    APPLICATION as COFOLDING_APPLICATION, graded_rows as cofolding_rows)
from gene_annotation_episode.episodic_workflow.episode_support.tools.structure_search.structural_homology_evidence.partner_contacts import (
    PARTNERS_PROVIDER, PROVIDER as PARTNER_PROVIDER, partner_search_inputs)
from gene_annotation_episode.episodic_workflow.episode_support.tools.structure_search.structural_homology_evidence.rna_family_scan import (
    PROVIDER as RNA_SCAN_PROVIDER, rna_scan_inputs)
from gene_annotation_episode.episodic_workflow.episode_support.tools.structure_search.structural_homology_evidence.rna_structure_agreement import (
    PROVIDER as RNA_AGREEMENT_PROVIDER)
from gene_annotation_episode.episodic_workflow.episode_support.tools.structure_search.structural_homology_evidence.site_correspondence import (
    PROVIDER as SITE_PROVIDER)
from gene_annotation_episode.episodic_workflow.episode_support.tools.structure_search.structural_homology_evidence.structure_search_child import (
    held_jobs)

LEADING = 10
SITE_TEST_FIELDS = ('search_ref', 'site_source', 'hits_asked', 'hits_with_sites', 'candidates_measured',
                    'candidates_without_site', 'absent_outside_count', 'absent_within_count')
PARTNER_TEST_FIELDS = ('search_ref', 'entries_asked', 'entries_skipped_no_partner', 'entries_too_large', 'entries_not_obtained',
                       'entries_not_asked', 'hits_with_partners', 'candidates_measured', 'partner_candidates_measured')
TRANSPLANT_TEST_FIELDS = ('model_ref', 'outcome', 'hit_count', 'transplant_count', 'additive_count', 'distinct_compound_count',
                          'candidates_measured', 'model_version_differs')
RNA_SCAN_TEST_FIELDS = ('scan_ref', 'database', 'outcome', 'hit_count', 'overlapped_hit_count', 'candidates_measured')
COFOLDING_TEST_FIELDS = ('source_ref', 'ligand_count', 'candidate_count')
RNA_AGREEMENT_TEST_FIELDS = ('scan_ref', 'family_count', 'candidates_measured', 'families_without_pairs', 'consensus_pairs',
                             'pairs_canonical')
LEADING_PARTNERS = 20
LEADING_FAMILIES = 20
# What the model is shown of a completed or failed tool unit (the tool's own result fields, numbers and a failure code).
RESULT_FIELDS = {GROUPING_TOOL: ('failure_code', 'group_count', 'member_count', 'discrimination_before', 'discrimination_after'),
                 'site_correspondence': ('failure_code', 'hits_asked', 'hits_with_sites', 'candidates_measured',
                                         'candidates_without_site', 'request_count'),
                 'partner_contacts': ('failure_code', 'entries_asked', 'entries_skipped_no_partner', 'entries_too_large',
                                      'entries_not_asked', 'hits_with_partners', 'product_candidates_measured',
                                      'partner_candidates_measured', 'stopped', 'batch_count'),
                 'ligand_transplants': ('failure_code', 'alphafill_outcome', 'hit_count', 'transplant_count', 'additive_count',
                                        'candidates_measured', 'model_version_differs'),
                 'rna_family_scan': ('failure_code', 'rna_scan_outcome', 'hit_count', 'overlapped_hit_count', 'candidates_measured',
                                     'families_in_database'),
                 'rna_structure_agreement': ('failure_code', 'family_count', 'candidates_measured', 'families_without_pairs',
                                             'consensus_pairs', 'pairs_canonical')}
# The record types that carry a sequence: what the target of a search is chosen from.
SEQUENCE_RECORD_TYPES = ('input', 'reference', 'product')


def _of(target, vocabularies, limit):
    """The candidates of one target of the candidate table of the given vocabularies: name, score and sheets, the leading one first."""
    return [{'vocabulary': row['vocabulary'], 'name': row['name'], 'score': row['score'], 'sheets': row['sheets'],
             **({'members': row['members']} if 'members' in row else {})}
            for row in target['candidates'] if row['vocabulary'] in vocabularies][:limit]


def _leading(target):
    """The leading product candidates of one target (at most ``LEADING``)."""
    return _of(target, ('product',), LEADING)


def _grouped(target):
    """Every product candidate of one target of the grouped table, the leading one first: ``{members, score, sheets}``; a candidate that
    is a group lists its members, a candidate in no group is a group of one."""
    return [{'members': row['members'] if 'members' in row else [member_of({'identifier': None, **row})],
             'score': row['score'], 'sheets': row['sheets']}
            for row in target['candidates'] if row['vocabulary'] == 'product']


def _partners(target):
    """The partner candidates of one target (ligand and nucleic_acid; at most ``LEADING_PARTNERS``), the leading one first. The name
    of a ligand is its chemical component id; a nucleic acid is dna or rna."""
    return _of(target, ('ligand', 'nucleic_acid'), LEADING_PARTNERS)


def _families(target):
    """The RNA family candidates of one target (at most ``LEADING_FAMILIES``), the leading one first. The name of a family is its Rfam
    identifier."""
    return _of(target, ('rna_family',), LEADING_FAMILIES)


def _counts(target):
    """The candidates of one target per kind (vocabulary)."""
    return {kind: sum(row['vocabulary'] == kind for row in target['candidates'])
            for kind in ('product', 'ligand', 'nucleic_acid', 'rna_family')}


def partner_test_rows(records):
    """One row per analysis the episode holds, from its source and the counts of its retained contacts sheet."""
    rows = []
    for source in records.list('source'):
        if source['provider'] != PARTNER_PROVIDER:
            continue
        (entry,) = source_tool_grading_entries(records, source['id'])
        sheet = entry['grading']['sheet']
        rows.append({'source_ref': source['id'], 'query_ref': source['operand_refs'][0], **{key: sheet[key] for key in (
            'entries_asked', 'entries_skipped_no_partner', 'entries_too_large', 'entries_not_obtained', 'entries_not_asked',
            'hits_with_partners', 'candidates_measured')}, 'search_ref': sheet['search_source_ref'],
            'partner_candidates_measured': None})
    by_search = {}
    for source in records.list('source'):
        if source['provider'] == PARTNERS_PROVIDER:
            (entry,) = source_tool_grading_entries(records, source['id'])
            by_search[entry['grading']['sheet']['contacts_source_ref']] = entry['grading']['sheet']['candidates_measured']
    for row in rows:
        row['partner_candidates_measured'] = by_search[row['source_ref']]
    return rows


def transplant_test_rows(records):
    """One row per ligand-transplants test the episode holds, from its source and the counts of its retained sheet."""
    rows = []
    for source in records.list('source'):
        if source['provider'] != TRANSPLANT_PROVIDER:
            continue
        (entry,) = source_tool_grading_entries(records, source['id'])
        sheet = entry['grading']['sheet']
        rows.append({'source_ref': source['id'], 'query_ref': source['operand_refs'][0],
                     # model_version_differs is absent when AlphaFill has no entry (nothing to compare)
                     **{key: sheet[key] for key in TRANSPLANT_TEST_FIELDS if sheet[key] is not None}})
    return rows


def rna_scan_test_rows(records):
    """One row per RNA family scan the episode holds, from its source and the counts of its retained sheet."""
    rows = []
    for source in records.list('source'):
        if source['provider'] != RNA_SCAN_PROVIDER:
            continue
        (entry,) = source_tool_grading_entries(records, source['id'])
        sheet = entry['grading']['sheet']
        rows.append({'source_ref': source['id'], 'query_ref': source['operand_refs'][0], 'scan_ref': source['id'],
                     **{key: sheet[key] for key in RNA_SCAN_TEST_FIELDS if key != 'scan_ref'}})
    return rows


def rna_agreement_test_rows(records):
    """One row per RNA structure agreement test the episode holds, from its source and the counts of its retained sheet."""
    rows = []
    for source in records.list('source'):
        if source['provider'] != RNA_AGREEMENT_PROVIDER:
            continue
        (entry,) = source_tool_grading_entries(records, source['id'])
        sheet = entry['grading']['sheet']
        rows.append({'source_ref': source['id'], 'query_ref': source['operand_refs'][0], 'scan_ref': sheet['scan_source_ref'],
                     'family_count': sheet['family_count'], 'candidates_measured': sheet['candidates_measured'],
                     'families_without_pairs': sheet['families_without_pairs'],
                     'consensus_pairs': sum(row['consensus_pairs'] for row in sheet['rows']),
                     'pairs_canonical': sum(row['pairs_canonical'] for row in sheet['rows'])})
    return rows


def site_test_rows(records):
    """One row per site test the episode holds, from its source and the counts of its retained sheet."""
    rows = []
    for source in records.list('source'):
        if source['provider'] != SITE_PROVIDER:
            continue
        (entry,) = source_tool_grading_entries(records, source['id'])
        sheet = entry['grading']['sheet']
        rows.append({'source_ref': source['id'], 'query_ref': source['operand_refs'][0],
                     'search_ref': sheet['search_source_ref'], 'site_source': sheet['site_source'],
                     'hits_asked': sheet['hits_asked'], 'hits_with_sites': sheet['hits_with_sites'],
                     'candidates_measured': sheet['candidates_measured'],
                     'candidates_without_site': sheet['candidates_without_site'],
                     'absent_outside_count': sum(row['absent_outside_count'] for row in sheet['hits']),
                     'absent_within_count': sum(row['absent_within_count'] for row in sheet['hits'])})
    return rows


from ..credit import OBTAIN


def _commission(outcome, units):
    """The commission of a child unit as made: the arguments when they hold it (the resume of a parked job), else the arguments
    with the fields the message to the child filled, read from the assignment sent (a continued search has the model of the
    earlier unit of the same query and database)."""
    arguments, assignment = outcome['arguments'], outcome['message']['assignment']
    if 'query_ref' in arguments:
        return arguments
    (query,) = assignment['query_refs']
    if outcome['slot'] == 'partner_cofolding':
        return {**arguments, 'query_ref': query, 'ligands': assignment['ligands'], 'until': assignment['until']}
    if 'model_refs' in assignment:
        (model,) = assignment['model_refs']
    elif 'handoff_refs' in assignment:
        model = next(unit['arguments']['model_ref'] for unit in reversed(units) if unit['kind'] == 'child'
                     and unit['slot'] == outcome['slot'] and unit['arguments']['query_ref'] == query
                     and unit['arguments']['database'] == assignment['database'])
    else:
        model = OBTAIN
    return {**arguments, 'query_ref': query, 'database': assignment['database'], 'model_ref': model, 'until': assignment['until']}


def internal_summary(view):
    records, parent = view.records, view.parent_input
    units, child_reports, handoff_refs, check_refs, closure_refs, graded = [], [], [], [], [], []
    for position, outcome in enumerate(view.outcomes):
        if outcome['kind'] == 'tool':
            result = outcome['outcome']
            units.append({'position': position, 'kind': 'tool', 'tool': outcome['tool'], 'status': result['status'],
                          'arguments': outcome['arguments'], 'record_refs': list(result['record_refs']),
                          'result': {key: result[key] for key in RESULT_FIELDS[outcome['tool']] if key in result}})
            graded.extend(ref for ref in result.get('graded_refs', []) if ref not in graded)
            continue
        report = outcome['report']
        units.append({'position': position, 'kind': 'child', 'slot': outcome['slot'], 'status': 'completed',
                      'arguments': _commission(outcome, units), 'child_state': report['finding'].get('state'),
                      'credit': report['credit'], 'record_refs': list(report['record_refs']),
                      # the child returned parked (its job launched, not extracted: the job children set ``parked`` true
                      # then and only then): the unit's outcome is pending (``credit.outcome_pending``)
                      'parked': report['finding'].get('parked') is True})
        child_reports.append({'slot': outcome['slot'], **report})
        for found, name in ((handoff_refs, 'handoff_refs'), (check_refs, 'check_refs'), (closure_refs, 'closure_refs'),
                            (graded, 'graded_refs')):
            found.extend(ref for ref in report[name] if ref not in found)
    held = [ref for ref in records.refs() if not ref.startswith('row_')]
    held_sequences = {ref: records.get(ref).get('molecule') for ref in held
                      if ref.split('_')[0] in SEQUENCE_RECORD_TYPES and records.get(ref).get('sequence_ref')}
    scope = parent['scope']
    targets = [{'target_ref': ref, 'molecule': held_sequences.get(ref), 'length': len(target_sequence(records, ref))}
               for ref in scope['subject_refs'] if ref in held_sequences]
    sequence_of = {records.get(ref)['sequence_ref']: ref for ref in held_sequences}
    model_rows = [{**row, 'query_ref': next(sequence_of[ref] for ref in row['used'] if ref in sequence_of)}
                  for row in products(records, MODEL_KIND)]
    groupings = held_groupings(records)
    in_force = parent['candidate_groups'] if parent['candidate_groups'] in groupings else None
    found = candidate_table(records, scope, held_sources(records))
    table = found if in_force is None else candidate_table(records, scope, held_sources(records), in_force)
    behind = matched_proteins(records, scope, held_sources(records))
    searches = graded_rows(records)
    site_rows = site_test_rows(records)
    partner_rows = partner_test_rows(records)
    transplant_rows = transplant_test_rows(records)
    rna_scan_rows = rna_scan_test_rows(records)
    rna_agreement_rows = rna_agreement_test_rows(records)
    cofolding_test_rows = cofolding_rows(records)
    held_products = products(records)
    findings = []
    for target in targets:
        ref = target['target_ref']
        row, mine = found['targets'][ref], [item for item in searches if item['query_ref'] == ref]
        model = next((item for item in model_rows if item['query_ref'] == ref), None)
        findings.append({
            'target_ref': ref, 'molecule': target['molecule'], 'search_count': len(mine),
            'hit_count': sum(item['hit_count'] for item in mine), 'named_count': sum(item['named_count'] for item in mine),
            'not_asked_count': sum(item['not_asked_count'] for item in mine),
            'candidate_count': _counts(row)['product'],
            'candidates': [{**candidate, **behind[ref][candidate['name']]} for candidate in _leading(row)],
            **({} if in_force is None else {'grouped_candidates': _grouped(table['targets'][ref])}),
            'ligand_candidate_count': _counts(row)['ligand'], 'nucleic_acid_candidate_count': _counts(row)['nucleic_acid'],
            'partner_candidates': _partners(row),
            'partner_tests': [{key: item[key] for key in PARTNER_TEST_FIELDS} for item in partner_rows if item['query_ref'] == ref],
            'site_tests': [{key: item[key] for key in SITE_TEST_FIELDS} for item in site_rows if item['query_ref'] == ref],
            'transplant_tests': [{key: item[key] for key in TRANSPLANT_TEST_FIELDS if key in item} for item in transplant_rows
                                 if item['query_ref'] == ref],
            'cofolding_tests': [{key: item[key] for key in COFOLDING_TEST_FIELDS} for item in cofolding_test_rows
                                if item['query_ref'] == ref],
            'rna_family_candidate_count': _counts(row)['rna_family'], 'rna_family_candidates': _families(row),
            'rna_scan_tests': [{key: item[key] for key in RNA_SCAN_TEST_FIELDS} for item in rna_scan_rows if item['query_ref'] == ref],
            'rna_agreement_tests': [{key: item[key] for key in RNA_AGREEMENT_TEST_FIELDS} for item in rna_agreement_rows
                                    if item['query_ref'] == ref],
            **({} if model is None else {'model_origin': model['settings']['origin'],
                                         'model_residues': model['settings']['residues_covered'],
                                         'model_mean_plddt': model['settings']['mean_plddt']})})
    return {**parent,
            'path_depth': len(view.path),
            'units': units, 'child_reports': child_reports,
            'returned_refs': {name: returned_with_names(records, refs) for name, refs in (
                ('committed_record_refs', graded), ('execution_handoff_refs', handoff_refs),
                ('execution_check_refs', check_refs), ('execution_closure_refs', closure_refs),
                ('data_product_refs', [row['id'] for row in held_products]))},
            'held_record_refs': held, 'held_sequences': held_sequences, 'targets': targets,
            'model_rows': model_rows, 'graded_searches': searches,
            'search_inputs': partner_search_inputs(records), 'site_test_rows': site_rows, 'partner_test_rows': partner_rows,
            'transplant_test_rows': transplant_rows, 'rna_scan_test_rows': rna_scan_rows,
            'rna_agreement_test_rows': rna_agreement_rows, 'cofolding_test_rows': cofolding_test_rows,
            'held_groupings': groupings, 'grouping_in_force': in_force,
            'held_ligands': {ref: [row['vocabulary'] + ':' + row.get('identifier', row['name']) for row in target['candidates']
                                   if row['vocabulary'] == 'ligand'] for ref, target in found['targets'].items()},
            'rna_scan_inputs': rna_scan_inputs(records),
            'held_rna_scans': {target: list(refs) for target, refs in held_rna_scans(records, scope, held_sources(records)).items()},
            'held_rna_agreements': {target: list(refs) for target, refs in held_rna_agreements(
                records, scope, held_sources(records)).items()},
            'held_transplant_models': {target: list(refs) for target, refs in held_transplant_models(
                records, scope, held_sources(records)).items()},
            'held_partner_analyses': {target: list(refs) for target, refs in held_partner_analyses(
                records, scope, held_sources(records)).items()},
            'held_site_tests': {target: [list(pair) for pair in pairs] for target, pairs in held_site_tests(
                records, scope, held_sources(records)).items()},
            'held_searches': {target: [list(pair) for pair in pairs] for target, pairs in held_searches(
                records, scope, held_sources(records)).items()},
            'structure_search_jobs': held_jobs(records, APPLICATION),
            'partner_cofolding_jobs': held_jobs(records, COFOLDING_APPLICATION),
            'named_refs': {ref: named_records(records, ref) for ref in records.refs()},
            # the held handoffs whose closure is not held (``job_records.outstanding_jobs``): a child's job counts until the
            # closure it returns is held
            'outstanding_handoff_count': len(outstanding_jobs(records)),
            'data_products': [{'row_ref': row['id'], 'kind': row['kind'], 'edam_data': row['edam_data'],
                               'edam_format': row['edam_format'], 'locations': row['locations'],
                               'settings': row['settings']} for row in held_products],
            'credit_table': {ref: {'candidate_counts': _counts(row), 'products': _leading(row), 'partners': _partners(row),
                                   'rna_families': _families(row),
                                   'tests': row['tests']} for ref, row in table['targets'].items()},
            'findings': findings,
            'yield_table': (None if view.controller_state is None
                            else yield_table(view.controller_state, forecast_unit='differential_credit'))}
