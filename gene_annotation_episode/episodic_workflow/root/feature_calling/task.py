"""The task of the feature calling head: one request the model fills, one check, and the commission of the child that
does it.

Every decision the model chooses one database search of one sequence it holds, by the child ``bvbrc_blast`` (one BLAST
search at the BV-BRC service, followed from its launch to its graded result; a search takes minutes, so it is a child and
can be left running and come back to). The model chooses the sequence to search, the program, the database, the service
and whether to wait for the result now. What a hit says about the features of the sequence is not the model's to judge:
the child's extract step grades the result and keeps the claims in the same unit, and this head's credit reads them.

The schema offers each field only from its fixed set, and the model's choice runs as given.

The model is the router: it chooses what to ask next from what is held so far (the feature calls, the claims that wait
for one, what each search found and what each costs). It never ends the episode: the forecast yield controller does, when
no search left is worth its cost. A search left running is finished before the episode ends (``resume_action``).

Words: the QUERY is the sequence the root was given, and nothing else is called that. What a search is run on is the
SEARCHED sequence (``searched_ref``); the search library's own argument for it is named ``query_ref``."""
from episode_runtime import ChildCall, ModelRequest, ToolCall

from gene_annotation_episode.domain import obj
from gene_annotation_episode.episodic_workflow.episode_support.forms.sequence_homology_evidence.boundary_validation import (
    ModelOutputError)
from gene_annotation_episode.episodic_workflow.episode_support.model_exchange.presentation import extend_context
from gene_annotation_episode.episodic_workflow.episode_support.model_exchange.validity_fix import (
    form_problems, valid_answer)
from gene_annotation_episode.episodic_workflow.episode_support.model_exchange.sequence_homology_evidence.action_transport import (
    decode_response, generation_schema)
from gene_annotation_episode.episodic_workflow.episode_support.records.progress_views import time_accounting
from gene_annotation_episode.episodic_workflow.episode_support.tools.similarity_search.blast_search import (
    PROGRAM_UNITS)
from gene_annotation_episode.episodic_workflow.episode_support.tools.similarity_search.sequence_homology_evidence import (
    bvbrc_blast_search as bvbrc)
from gene_annotation_episode.episodic_workflow.episode_support.tools.similarity_search.sequence_homology_evidence.bvbrc_job_child import (
    seconds_between)

from gene_annotation_episode.episodic_workflow.episode_support.tools.sequence_features.infernal_call_keeping import (
    keep_infernal_calls)
from gene_annotation_episode.episodic_workflow.episode_support.tools.sequence_features.prodigal_gene_calls import (
    MODE_CODES, SEARCHED_MOLECULES as PRODIGAL_LETTERS, prodigal_gene_calls, prodigal_mode)
from gene_annotation_episode.episodic_workflow.episode_support.tools.structure_search.structural_homology_evidence.rna_family_scan import (
    rna_family_scan)

from .goal import GOAL

HEAD = 'feature_calling'
SEARCH = 'bvbrc_blast'
CHILD_SLOTS = {SEARCH: 'feature_calling/bvbrc_blast'}
SERVICES = ('job_access',)
# The tools, named by their program. Each is one fixed call that ends within the turn: run, grade and keep in the unit.
PRODIGAL = 'prodigal_find_genes'
CMSCAN = 'cmscan_find_rna_genes'
# The genetic code Prodigal is given. The owner, 2026-11-25: "i don't think you usually need to test different genetic
# codes"; "i wouldn't say it's only offered on the default code, but you definitely shouldn't gain credit for a different
# genetic code. you can only gain credit on one or another. you can't shift codes in one genome, so it's kind of like an
# organismal taxa". So every code the tool can take is offered, the default named to the model, and findings under
# different codes are alternatives in the sheet of feature calls: only the better supported code counts
# (``feature_candidates``, "ONE READING OF THE WHOLE SEQUENCE"), so another code gains only by being the better one.
DEFAULT_GENETIC_CODE = 11
GENETIC_CODES = tuple(sorted({*MODE_CODES['meta'], *MODE_CODES['single']}))


def offered_codes(summary, ref):
    """The genetic codes a Prodigal run on the sequence ``ref`` may be given: those the mode of its length can take, the
    default first."""
    codes = MODE_CODES[prodigal_mode(summary['sequence_lengths'][ref])]
    return sorted(codes, key=lambda code: (code != DEFAULT_GENETIC_CODE, code))
# The letters of a sequence cmscan is given here (it reads a T as a U and searches both strands).
CMSCAN_LETTERS = ('dna', 'rna')
DESCRIPTIONS = {
    PRODIGAL: ('Prodigal: find the protein genes of a DNA sequence from the sequence itself (codon usage, start codons, '
               'ribosome binding sites); it compares the sequence with nothing. For each gene it gives the coding '
               'sequence with its strand and its first and last letter (the stop codon included) and its own confidence. '
               'It is a tool that states a feature WITH its ends: a gene that runs off an edge of the sequence is given '
               'without that end. It is run under one genetic code (genetic_codes: the default, and which codes a '
               'sequence of each length can take). A sequence has one genetic code: findings under different codes '
               'are alternatives, only the better supported one counts, and a run under another code gains only if '
               'it is the better one, which is rare. It cannot say what a gene does, and it '
               'calls genes in any DNA, so a call alone is weak; a search that lands inside a call is what supports it. '
               'Under a second. Fields: searched_ref, code.'),
    CMSCAN: ('Infernal cmscan with the covariance models of Rfam: find RNA genes (tRNA, rRNA, other non-coding RNAs) and '
             'structured regulatory elements of RNA (riboswitches, leaders, ribosome entry sites, frameshift elements) '
             'on both strands, each hit at or above its family\'s own threshold, with its positions and '
             'strand. It states a feature WITH its ends unless the hit is cut off by an edge of the sequence. It says '
             'nothing of protein genes, and finding nothing only means no family of the database matches. Seconds to '
             'minutes with the length of the sequence. Fields: searched_ref, database, resource_id (a local resource).'),
}
# The programs that search with a nucleotide sequence: this head makes no search with a protein.
PROGRAMS = tuple(sorted(program for program, units in PROGRAM_UNITS.items() if units[0] == 'nt'))
# The databases this head searches at the BV-BRC service, by the name a commission gives: the protein databases of its
# two genome sets (named by the set) and the nucleotide databases of the same sets (named ``<set>.ffn``: the
# genes as DNA; a genome sequence has no feature type, so its database states no feature). The set is this head's own: it is what the model is
# offered.
DATABASES = {**bvbrc.PRECOMPUTED_DATABASES,
             **{name: entry for name, entry in bvbrc.NUCLEOTIDE_DATABASES.items() if entry['db_type'] == 'ffn'}}
SEARCH_FIELDS = ('searched_ref', 'program', 'database', 'resource_id', 'until')

INSTRUCTIONS = """You are finding out which features a sequence holds: what type of thing lies where on it, and on which strand. Nothing about the sequence is known beforehand.

Each step you choose one thing, as `selection`: a database search (the child `bvbrc_blast` with a `searched_ref` (a sequence you hold), a `program`, a `database`, a `resource_id` (a BV-BRC service of `bound_resources`) and `until`), or one run of one of the `tools` with its fields.

Two kinds of statement come back. A feature call says a feature of a type lies from here to there on a strand: the tools make these. A claim says only that some letters lie inside a feature of a type, read a certain way: a search makes these. A claim that lies wholly inside a feature call of its type, strand and reading frame sits in that call and adds to its score; a claim with no call to sit in waits.

What a search gives. A search compares the sequence with known sequences and returns the ones it resembles. A hit says that a stretch of your sequence lies inside a feature of the hit's type, on which strand and, for a search against proteins, in which reading frame. It finds a part of a feature: it says where the feature starts or ends only when the alignment reaches the first or the last position of the known sequence. Code turns the hits into such claims when the result is fetched; you do not grade them.

What you are shown:
- `held_sequences`: the sequences you can search, with their length and letters.
- `programs` and `databases`: each program with the letters it takes and the letters it searches, each database with the letters it holds and its type: `faa` the proteins of its genomes, `ffn` their genes as DNA. A program must take the letters of the searched sequence and the database must hold what the program searches.
- `searches`: the searches already sent, each with its state. A search that is still running is continued by commissioning it again with the same program, database and service and `until` `extracted`; it is not sent a second time. A search already extracted would return the same result, so its forecast is zero.
- `until`: `extracted` follows the search to its graded result. `launched` sends the search and returns at once; the service runs one search of a sequence at a time, so while it runs no other search of that sequence can be sent, and the only thing left to do with it is to continue it.
- `feature_calls`: the candidate feature calls found so far for each sequence, the highest score first: type, positions, strand, score, and the calls that compete with it for the same letters. `waiting_claims`: the claims that no feature call includes yet: type, strand, positions, which end they claim, and their support. A waiting claim is real evidence that has no feature call to sit in yet.
- `action_yields`: what each offered action is forecast to earn against its cost in time. You do not set these numbers and you do not end the episode; it ends when nothing left is worth its cost.

Choose what will tell you most for its cost given what is held: a database not yet searched, a program that reads the sequence another way, a tool that could give waiting claims a feature call to sit in, a search that could support a call or tell two competing calls apart. Answer with the selection only."""


def bound_resources(ctx):
    """The resources bound to the job service, each with its kind (read through the service's read handle, so the read
    is recorded with the decision)."""
    return {resource['resource_id']: resource['kind'] for resource in ctx.services['job_access'].read('resources')}


def search_fields(summary, resources):
    """The commission of ``bvbrc_blast`` as ``(properties, required)``: the sequence to search among the held sequences,
    the program, the database and the BV-BRC service, each from a fixed set. ``None`` while this episode holds no sequence
    or no BV-BRC service is bound: the search is then not offered."""
    services = [name for name, kind in resources.items() if kind == bvbrc.ROUTE_KIND]
    # the sequences a program of the service can take (the search library's own table of letters)
    searchable = [ref for ref, letters in summary['held_sequences'].items() if letters in bvbrc.MOLECULE_UNITS]
    if not searchable or not services:
        return None
    properties = {'searched_ref': {'enum': searchable}, 'program': {'enum': list(PROGRAMS)},
                  'database': {'enum': list(DATABASES)}, 'resource_id': {'enum': services},
                  'until': {'enum': list(bvbrc.UNTIL)}}
    return properties, list(properties)


def tool_options(summary, resources, settings):
    """The requests of the tools the model can fill, one per offered tool, each field from a fixed set. Prodigal while a
    sequence of its letters is held; cmscan while a sequence of its letters is held, a local resource is bound and the
    run's settings name a covariance database."""
    options = []
    for_prodigal = [ref for ref, letters in summary['held_sequences'].items() if letters in PRODIGAL_LETTERS]
    if for_prodigal:
        options.append(obj({'kind': {'const': 'tool'}, 'tool': {'const': PRODIGAL},
                            'arguments': obj({'searched_ref': {'enum': for_prodigal},
                                              'code': {'enum': list(GENETIC_CODES)}})}))
    for_cmscan = [ref for ref, letters in summary['held_sequences'].items() if letters in CMSCAN_LETTERS]
    local = [name for name, kind in resources.items() if kind == 'local']
    if for_cmscan and local and 'covariance_databases' in settings:
        options.append(obj({'kind': {'const': 'tool'}, 'tool': {'const': CMSCAN},
                            'arguments': obj({'searched_ref': {'enum': for_cmscan},
                                              'database': {'enum': list(settings['covariance_databases'])},
                                              'resource_id': {'enum': local}})}))
    return options


def options(summary, resources, settings):
    """Everything the model can choose at this decision: the commission of the search child while it can be stated, and
    the tools."""
    found = []
    fields = search_fields(summary, resources)
    if fields is not None:
        properties, required = fields
        found.append(obj({'kind': {'const': 'episode_child'}, 'slot': {'const': SEARCH}, **properties},
                         required=['kind', 'slot', *required]))
    return [*found, *tool_options(summary, resources, settings)]


def selection_schema(summary, resources, settings):
    """What the model answers with: one commission of the search child, or one run of one tool."""
    return obj({'selection': {'anyOf': options(summary, resources, settings)}})


def offered_actions(summary, ctx):
    """The action types this decision offers, by the names a unit is recorded under: the search child's slot and each
    offered tool's name."""
    return [option['properties']['slot']['const'] if 'slot' in option['properties'] else option['properties']['tool']['const']
            for option in options(summary, bound_resources(ctx), ctx.settings)]


def gene_findings_made(summary):
    """The Prodigal runs this episode holds (``completed``) or saw fail (``failed``), by (searched sequence, genetic
    code)."""
    made = {(row['arguments']['searched_ref'], row['arguments']['code']): 'failed' for row in summary['units']
            if row['kind'] == 'tool' and row['tool'] == PRODIGAL and row['status'] != 'completed'}
    made.update({(row['searched_ref'], row['code']): 'completed' for row in summary['gene_findings']})
    return made


def rna_scans_made(summary):
    """The cmscan runs this episode holds or saw fail, by (searched sequence, database)."""
    return [*((row['searched_ref'], row['database']) for row in summary['rna_scans']),
            *((row['arguments']['searched_ref'], row['arguments']['database']) for row in summary['units']
              if row['kind'] == 'tool' and row['tool'] == CMSCAN and row['status'] != 'completed')]


def searches_view(searches, now):
    """The searches this episode holds as the model sees them at ``now`` (the decision's recorded time): each with its
    state, whether it is still running, and for a running one the seconds since its launch and the seconds still expected
    (the estimate recorded with its launch minus those seconds, not below zero). Facts, never a deadline."""
    shown = []
    for search in searches:
        row = {'searched_ref': search['query_ref'],
               **{key: search[key] for key in ('handoff_ref', 'program', 'database', 'resource_id', 'latest_state',
                                               'outstanding', 'closed', 'estimated_seconds')}}
        if search['outstanding']:
            elapsed = seconds_between(search['launched_at'], now)
            row.update(seconds_since_launch=elapsed,
                       expected_remaining_seconds=max(search['estimated_seconds'] - elapsed, 0.0))
        shown.append(row)
    return shown


def resume_commission(search):
    """The commission that continues a search left running: its own commission again with ``until`` ``extracted`` (it
    sends nothing)."""
    return {'searched_ref': search['query_ref'], 'program': search['program'], 'database': search['database'],
            'resource_id': search['resource_id'], 'until': 'extracted'}


def resume_action(summary, records, ctx):
    """The resume this episode owes: ``None`` while no search is left running, else the continuation of one as
    ``{'action_type', 'arguments', 'due'}``. ``due`` is True once the search's expected remaining seconds have passed (the
    estimate recorded with its launch minus the seconds from the launch to this decision's recorded time). The search
    chosen: the earliest launched among the due ones, else the earliest launched. While a search is left running the
    episode does not stop; once it is due its continuation is the only action offered."""
    running = [search for search in summary['searches'] if search['outstanding']]
    if not running:
        return None
    remaining = lambda search: search['estimated_seconds'] - seconds_between(search['launched_at'], ctx.clock.now)
    due = [search for search in running if remaining(search) <= 0]
    arguments = resume_commission(min(due or running, key=lambda search: search['launched_at']))
    return {'action_type': SEARCH, 'arguments': arguments, 'due': bool(due)}


def decide(summary, ctx):
    """Ask the model for the next search, shown the sequences it holds, the programs and databases, the searches sent,
    the feature calls and the waiting claims, its own outcomes, the measured time and the yield table."""
    resources = bound_resources(ctx)
    # the model is shown how many records a unit produced, not their references
    outcomes = [{**{key: value for key, value in unit.items() if key != 'record_refs'},
                 'record_count': len(unit['record_refs'])} for unit in summary['units']]
    context = {
        'goal': GOAL, 'scope': summary['scope'],
        'held_sequences': [{'record_ref': ref, 'letters': letters, 'length': summary['sequence_lengths'][ref]}
                           for ref, letters in summary['held_sequences'].items()],
        'programs': [{'program': program, 'takes': PROGRAM_UNITS[program][0], 'searches': PROGRAM_UNITS[program][1]}
                     for program in PROGRAMS],
        'databases': [{'database': name, 'holds': entry['unit'], 'type': entry['db_type']}
                      for name, entry in DATABASES.items()],
        'bound_resources': resources,
        'tools': [{'name': option['properties']['tool']['const'],
                   'description': DESCRIPTIONS[option['properties']['tool']['const']]}
                  for option in tool_options(summary, resources, ctx.settings)],
        'genetic_codes': {'default': DEFAULT_GENETIC_CODE, 'under_20000_letters': MODE_CODES['meta'],
                          'from_20000_letters': MODE_CODES['single'], 'held': summary['held_readings']},
        'gene_findings': summary['gene_findings'], 'rna_scans': summary['rna_scans'],
        'searches': searches_view(summary['searches'], ctx.clock.now),
        'given_features': summary['given_features'],
        'feature_calls': [{'target_ref': finding['target_ref'], 'features': finding['features'],
                           'rival_rank': finding.get('rival_rank')} for finding in summary['target_findings']],
        'waiting_claims': [{'target_ref': finding['target_ref'], 'claims': finding['waiting_claims']}
                           for finding in summary['target_findings']],
        'tests': summary['tests'], 'differentials': summary['differentials'],
        'credit_binding': summary['credit_binding'],
        'own_outcomes': outcomes, 'last_local_outcome': outcomes[-1] if outcomes else None,
        'time_accounting': time_accounting(ctx.clock.progress_time)}
    context = extend_context(context, {'action_yields': summary['action_yields']},
                             conflict='initial_binding_context_field_conflict')
    return ModelRequest('REASONING', INSTRUCTIONS, context,
                        generation_schema(selection_schema(summary, resources, ctx.settings)))


def action(response, summary, records, ctx):
    """Turn the model's answer into the commission of the search child or the run of a tool, as given. An answer that
    cannot be made into a command (it does not fit the schema, or the program cannot take the sequence's letters, the
    database does not hold what the program searches, or the genetic code is not taken at the sequence's length) gets
    a validity fix: the model is asked for the same command in a valid form."""
    resources = bound_resources(ctx)
    schema = selection_schema(summary, resources, ctx.settings)

    def problems(answer):
        try:
            decoded = decode_response(answer, schema)
        except ModelOutputError:
            return [{'at': [], 'rule': 'answer_does_not_parse'}]
        invalid = form_problems(decoded, schema)
        if invalid:
            return invalid
        selection = decoded['selection']
        if selection['kind'] == 'tool' and selection['tool'] == PRODIGAL:
            codes = offered_codes(summary, selection['arguments']['searched_ref'])
            if selection['arguments']['code'] not in codes:
                invalid.append({'at': ['selection', 'arguments', 'code'],
                                'rule': 'genetic_code_not_taken_in_the_mode_of_this_length', 'choose_from': codes})
        if selection['kind'] == 'episode_child':
            letters = bvbrc.MOLECULE_UNITS[summary['held_sequences'][selection['searched_ref']]]
            program_takes, program_searches = PROGRAM_UNITS[selection['program']][:2]
            if program_takes != letters:
                invalid.append({'at': ['selection', 'program'], 'rule': 'program_does_not_take_the_searched_molecule',
                                'choose_from': [name for name in PROGRAMS if PROGRAM_UNITS[name][0] == letters]})
            if DATABASES[selection['database']]['unit'] != program_searches:
                invalid.append({'at': ['selection', 'database'], 'rule': 'database_does_not_hold_what_the_program_searches',
                                'choose_from': [name for name, entry in DATABASES.items()
                                                if entry['unit'] == program_searches]})
        return invalid

    response = valid_answer('decide', response, generation_schema(schema), problems)
    selection = decode_response(response, schema)['selection']
    if selection['kind'] == 'tool':
        return ToolCall(selection['tool'], dict(selection['arguments']))
    return ChildCall(SEARCH, {name: selection[name] for name in SEARCH_FIELDS})


async def prodigal_find_genes(arguments, ctx):
    """One Prodigal run as one unit: run, grade and keep the gene calls, by the library's one function."""
    return prodigal_gene_calls(ctx, searched_ref=arguments['searched_ref'], code=arguments['code'])


async def cmscan_find_rna_genes(arguments, ctx):
    """One cmscan run as one unit: the shared scan (run, grade, keep), then the keeping of the calls its hits make about
    the features of the sequence. Nobody chooses the grading or the calls: they follow the scan. A scan that did not
    complete is returned as it is."""
    scanned = await rna_family_scan(ctx, query_ref=arguments['searched_ref'], database=arguments['database'],
                                    resource_id=arguments['resource_id'])
    if scanned['status'] != 'completed':
        return scanned
    kept = keep_infernal_calls(ctx, scan_source_ref=scanned['source_ref'], searched_ref=arguments['searched_ref'])
    return {**scanned, 'graded_refs': [*scanned['graded_refs'], *kept['refs']],
            'record_refs': [*scanned['record_refs'], *kept['refs']], 'call_count': kept['call_count']}


TOOLS = {PRODIGAL: prodigal_find_genes, CMSCAN: cmscan_find_rna_genes}
