"""The task (nano-graphrag's page): the page of ONE paper that a search handed it for the commissioned organism.

Automatic units (code attached to a unit, no model call; ``decide`` returns the tool call itself):

- ``assess_content``: before the page plans, the paper's bytes are split into candidate input units (table regions and prose
  chunks), and Jev measures every candidate once against the information needs of the organism (one per kind of statement
  about its genome); this unit holds the
  assessment (``literature_page_content``, nano-graphrag ``PageChildProposer._ensure_content_assessment``).
- ``update_sheet``: whenever returned leaf records are not yet on the sheet, they are turned into statements, the rows of
  the persistent expectation sheet take them and the gain of the sheet's value is recorded. It is attached to the leaf's
  return, never a choice of the model.

The model's one choice: ONE leaf child per decision (``chunk``: one unconsumed prose chunk; ``table``: one unconsumed table
region; ``report``: every remaining prose chunk in document order) from Jev's assessment of the unconsumed candidates. The
page reads nothing, extracts nothing, commits no reasoning and has no other task: a leaf names the kinds of statement it
finds for the commissioned organism (``messages/msg_to_child.py``). A candidate handed to a child is consumed and offered no more. With
no unconsumed candidate and no leaf record waiting for the sheet the page offers no unit; the page cannot end its Episode, only its yield
estimator does (``yield_estimator.py``)."""
import json

from episode_runtime import ChildCall, ModelRequest, ToolCall

from gene_annotation_episode.episodic_workflow.episode_support.literature.forms.experimental_activity_evidence.literature_leaf_extraction import (
    representation_content)
from gene_annotation_episode.episodic_workflow.episode_support.literature.grading.organism_expectation_sheet import (
    expectation_gain, sheet_rows, statements, with_statements)
from gene_annotation_episode.episodic_workflow.episode_support.literature.readers.experimental_activity_evidence.literature_page_content import (
    assess_page_content, page_candidates)
from gene_annotation_episode.episodic_workflow.episode_support.model_exchange.experimental_activity_evidence.action_transport import (
    decode_response, generation_schema)
from gene_annotation_episode.episodic_workflow.episode_support.model_exchange.jev_client import JevDecisionClient
from gene_annotation_episode.episodic_workflow.episode_support.model_exchange.presentation import extend_context
from gene_annotation_episode.episodic_workflow.episode_support.model_exchange.validity_fix import (
    form_problems, valid_answer)
from gene_annotation_episode.episodic_workflow.episode_support.records.experimental_activity_evidence.domain import (
    canonical, obj)
from gene_annotation_episode.episodic_workflow.episode_support.records.progress_views import time_accounting

CHILD_SLOTS = {
    'table': 'sample_context_evidence/literature/strategy/web_search/page/table',
    'report': 'sample_context_evidence/literature/strategy/web_search/page/report',
    'chunk': 'sample_context_evidence/literature/strategy/web_search/page/chunk',
}
SERVICES = ()
ASSESS = 'assess_content'
UPDATE = 'update_sheet'

CHILD_DESCRIPTIONS = {
    'table': (
        'A leaf extractor for ONE unconsumed table region of this paper (candidate_id): it reads the region, names every '
        'kind of statement about the genome that the region makes for the organism (or none) and extracts, for each one, '
        'exactly the fields of that kind\'s form, each with its quote. It weighs nothing and returns only the immutable leaf '
        'records. The region is consumed.'),
    'report': (
        'A leaf extractor that reads every remaining prose chunk of this paper in document order, window after window '
        '(consecutive chunks form one window), each once; for each window it names every kind of statement about the '
        'genome that the window makes for the organism (a window that makes none yields no record) and extracts, for each '
        'one, exactly the fields of that kind\'s form, each with its quote. It weighs nothing and returns only the immutable '
        'leaf records. The chunks it reads are consumed.'),
    'chunk': (
        'A leaf extractor: reads ONE unconsumed prose chunk of this paper (candidate_id), names every kind of statement '
        'about the genome that the chunk makes for the organism (or none) and extracts, for each one, exactly the fields '
        'of that kind\'s form, each with its quote. It weighs nothing and returns only the immutable leaf records. The chunk '
        'is consumed.'),
}
CANDIDATES_OF_SLOT = {'chunk': 'unconsumed_chunk_ids', 'table': 'unconsumed_table_ids'}

BRIEF = (
    'THIS EPISODE: page (organism information). One paper (context.literature_assignment: source_ref, '
    'representation) was found for ONE organism (context.organism: its NCBI taxon id, its scientific name and its lineage, '
    'the names of the groups that contain it). The system collects what published papers state about the genome of that '
    'organism (its length, its G+C content, its molecule, its genes and features and so on). You do not read the paper and you extract nothing: you choose which part of it '
    'a leaf child reads next. Whether the paper states anything about that genome is what the children find out; you do not need to '
    'know it beforehand.\n'
    'THE PAGE\'S CANDIDATES: the paper was split into candidate input units: every table region detected in it '
    '(source_table:<id>) and the prose chunks of the running text between them (prose_chunk:<index>), each with its byte '
    'interval (context.content_candidates). Jev has measured every candidate once against the information needs of this '
    'organism (context.content_assessment.information_needs: one need per kind of statement about its genome). '
    'context.content_assessment shows, for the candidates not yet consumed only, the top needs of each table region, the '
    'best single chunk per need and the top chunks per need, each with Jev\'s probability that it could contribute. '
    'These probabilities are what you choose with. They do not admit a statement, assign credit or decide whether the page '
    'continues.\n'
    'YOUR CHOICE (context.child_options lists the children valid now, with what each would read): ONE leaf child per '
    'decision:\n'
    '- chunk: ONE unconsumed prose chunk (candidate_id).\n'
    '- table: ONE unconsumed table region (candidate_id), with the exact beginning of the region.\n'
    '- report: every remaining prose chunk read in document order, window after window, each once; the choice when '
    'useful pieces appear distributed across chunks.\n'
    'The child reads its window, names every kind of statement about the genome that the passage makes for the organism (or none, and then '
    'it returns no record) and fills the record form of each. You name no kind. A candidate handed to a '
    'child is consumed: it is not offered again and its probabilities are no longer shown. No child is compulsory and no '
    'order is prescribed.\n'
    'THE SHEET: the leaf records the children return are turned into statements (one record gives one statement: its kind, '
    'its value, the organism or group it is about and what it rests on), each weighed by how close that organism or group '
    'is to the organism of this page in the taxonomy, by whether the value was measured on sequenced genomes the paper names '
    'and by how narrow the value is, and put on the rows of the persistent expectation sheet (one row per kind and '
    'sub-key). Code does this after a leaf returns records; you do not choose it. The credit of this episode '
    'is credit_unit times the gain its sheet updates have made in the value of the sheet (the latest update is '
    'context.sheet_update; context.sheet is the rows as they stand): a row gains from the strongest statement this paper '
    'gives it, less when other sources already stand on the row, and a weaker or repeated statement adds nothing. context.source_bytes is the byte length of '
    'the paper and context.covered_windows lists the byte windows (offset, end, kind, slot) the leaf records '
    'already cover.\n')
RETURN_GUIDANCE = ('\nWhat returns to your parent is your credit, the rows of the expectation sheet as code reads them '
                   '(kind, sub-key, value, the counts of statements, sources, measured and unresolved statements, and '
                   'the expectation itself) and the references of '
                   'the persisted row states; no prose of yours and no raw record is returned. Selecting a child '
                   'does not end your work: only the numerical controller does.')


def available_slots(summary):
    """The child slots valid now (nano-graphrag ``PageChildProposer._valid_children``): chunk while an unconsumed prose
    chunk remains, table while an unconsumed table region remains, report while a remaining chunk can be read."""
    return [slot for slot in CHILD_SLOTS
            if (summary['report_windows'] if slot == 'report' else summary[CANDIDATES_OF_SLOT[slot]])]


def child_arguments(slot, summary):
    """The arguments a child takes now: for chunk and table, one unconsumed candidate of its kind; report takes none.
    No kind of statement: the leaf names the kinds it reads."""
    if slot == 'report':
        return obj({})
    return obj({'candidate_id': {'enum': list(summary[CANDIDATES_OF_SLOT[slot]]),
                                 'description': 'One unconsumed candidate of context.content_candidates'}})


def selection_schema(summary):
    """What the model answers with: one valid child slot and its arguments; a chunk or table child names only an
    unconsumed candidate."""
    return obj({'selection': {'anyOf': [
        obj({'slot': {'const': slot}, 'arguments': child_arguments(slot, summary)}) for slot in available_slots(summary)]}})


def offered_actions(summary, ctx):
    """The action types offered at this decision, by the names the runner records. Before Jev has assessed the page's
    candidates the one action is ``assess_content``; while returned leaf records are not yet on the sheet it is
    ``update_sheet``; otherwise each child slot valid now (only for unconsumed candidates)."""
    if summary['content_assessment_ref'] is None:
        return [ASSESS]
    if summary['unused_leaf_record_refs']:
        return [UPDATE]
    return available_slots(summary)


async def update_sheet(arguments, ctx):
    """The page's update of the persistent expectation sheet, automatic. Reads the immutable leaf records the leaf children
    returned that are not yet on the sheet and the row states the page holds (the states of its latest update, or the
    states passed in), turns each leaf record into its statement for the commissioned organism (``statements``: who it
    is about, the distance of that subject from the organism, the basis and the strength) and puts the statements on their rows
    (``with_statements``: a row state carries its earlier statements forward). The library functions are pure; this unit
    alone writes, through the custody store, each row state as an artifact. The outcome holds controlled data only: the
    state references of the whole sheet as it stands, the number of statements added and the credit channel, the gain
    the update made in the value of the sheet (``expectation_gain`` of the new states over the held ones)."""
    store = ctx.store
    taxon_id = arguments['taxon_id']
    added = statements([(ref, json.loads(store.get_artifact(ref))) for ref in arguments['leaf_record_refs']], taxon_id)
    rows = with_statements(sheet_rows(store, arguments['held_state_refs']), added, taxon_id)
    refs = [store.artifact(canonical(rows[key]), 'application/json') for key in sorted(rows)]
    return {'status': 'completed',
            'sheet_update': {'sheet_state_refs': refs, 'statement_count': len(added),
                             'credit': expectation_gain(store, refs, arguments['held_state_refs'], taxon_id)}}


async def assess_content(arguments, ctx):
    """The page's content assessment (nano-graphrag ``PageChildProposer._ensure_content_assessment`` with
    ``assess_page_content``): the paper's bytes are read through custody and split into the candidate input units
    (``page_candidates``, the same split the summary makes), Jev measures every candidate once against every
    information need of the organism, and this unit holds the assessment as an artifact the page keeps
    (``content_assessment_ref``). The library functions are pure; this unit alone writes. The Jev client reads its
    key (``TYPESAFE_API_KEY``) from the repository's ``.env`` at run time (``jev_client``); a missing key or a failed
    call raises."""
    content = representation_content(ctx.store, arguments['source_ref'], arguments['representation'])
    candidates = page_candidates(content)
    assessment = await assess_page_content(JevDecisionClient.from_repository_env(), goal=arguments['goal'],
                                           page_context=arguments['page_context'],
                                           needs=arguments['information_needs'], candidates=candidates,
                                           content=content)
    ref = ctx.store.artifact(canonical(assessment), 'application/json')
    return {'status': 'completed', 'assessment_ref': ref, 'candidate_count': len(candidates),
            'need_count': len(arguments['information_needs']), 'request_count': len(assessment['requests'])}


TOOLS = {UPDATE: update_sheet, ASSESS: assess_content}


def child_options(summary):
    """The children valid now (nano-graphrag ``_valid_children``): slot, description, the arguments it takes and what it
    would read: for table each unconsumed region (byte interval, parser hint, exact beginning), for chunk each
    unconsumed prose chunk (byte interval), for report the windows of the remaining chunks in document order."""
    candidates = {item['candidate_id']: item for item in summary['content_candidates']}
    options = []
    for slot in available_slots(summary):
        if slot == 'report':
            reads = {'unprocessed_chunk_count': len(summary['unconsumed_chunk_ids']),
                     'reading_order': 'document_order', 'windows': summary['report_windows']}
        else:
            reads = {'candidates': [
                {'candidate_id': ref, 'start_offset': candidates[ref]['start'], 'end_offset': candidates[ref]['end'],
                 **({'parser_hint': candidates[ref]['parser_hint'],
                     'exact_table_beginning': summary['table_previews'][ref]} if slot == 'table' else {})}
                for ref in summary[CANDIDATES_OF_SLOT[slot]]]}
        options.append({'slot': slot, 'description': CHILD_DESCRIPTIONS[slot],
                        'arguments': child_arguments(slot, summary), 'reads': reads})
    return options


def decide(summary, ctx):
    """The page's decision. Before Jev has assessed the paper's candidates the decision is the assessment itself, and while
    returned leaf records are not yet on the sheet it is the sheet update: both are tool calls made by code, no model call
    (nano-graphrag assesses before its page proposer is asked). Otherwise the model chooses ONE leaf child, shown the
    commission, the organism, the unconsumed candidates with Jev's assessment, what its children returned and
    the sheet; it is offered no tool."""
    if summary['content_assessment_ref'] is None:
        return ToolCall(ASSESS, {'source_ref': summary['page']['source_ref'],
                                 'representation': summary['page']['representation'],
                                 'goal': summary['jev_goal'], 'page_context': summary['jev_page_context'],
                                 'information_needs': summary['information_needs']})
    if summary['unused_leaf_record_refs']:
        return ToolCall(UPDATE, {'leaf_record_refs': summary['unused_leaf_record_refs'],
                                 'held_state_refs': summary['sheet_state_refs'],
                                 'taxon_id': summary['taxon_id']})
    context = {'commission': summary['commission'], 'organism': summary['organism'],
               'literature_assignment': summary['literature_assignment'],
               'credit_binding': summary['credit_binding'], 'last_local_outcome': summary['last_local_outcome'],
               'child_returns': summary['child_returns'], 'source_bytes': summary['source_bytes'],
               'covered_windows': summary['covered_windows'],
               'leaf_record_refs': summary['leaf_record_refs'], 'sheet_update': summary['sheet_update'],
               'sheet': summary['finding'],
               'content_candidates': [item for item in summary['content_candidates']
                                      if item['candidate_id'] not in summary['consumed_candidate_ids']],
               'consumed_candidate_ids': summary['consumed_candidate_ids'],
               'content_assessment': summary['planner_context'], 'child_options': child_options(summary),
               'time_accounting': time_accounting(ctx.clock.progress_time)}
    context = extend_context(context, {'action_yields': summary['action_yields']},
                             conflict='initial_binding_context_field_conflict')
    return ModelRequest('REASONING', BRIEF + RETURN_GUIDANCE, context, generation_schema(selection_schema(summary)))


def action(response, summary, records, ctx):
    """Turn the model's answer into one child commission. An answer that cannot be made into a command (it does not
    parse or does not fit the selection schema) gets a validity fix. What the child commission names is not checked
    here: a wrong commission fails where the child is built."""
    schema = selection_schema(summary)

    def problems(answer):
        try:
            decoded = decode_response(answer, schema)
        except ValueError:
            return [{'at': [], 'rule': 'answer_does_not_parse'}]
        return form_problems(decoded, schema)

    response = valid_answer('decide', response, generation_schema(schema), problems)
    decoded = decode_response(response, schema)
    selection = decoded['selection']
    return ChildCall(selection['slot'], selection['arguments'])
