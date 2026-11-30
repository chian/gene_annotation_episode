"""The organism expectation sheet: what published sources state about the genome of one organism, held as statements on
rows, with the value of what is held, the gain of an update and the finding that goes up the chain. The page calls these
functions from its own ``task.py`` (``update_sheet``), ``credit.py`` and ``messages``; the levels above the page read the
persisted row states through ``expectation_held`` and ``expectation_gain``.

STATEMENT. One leaf record (``organism_expectation_extraction.leaf_record``, one entry of a filled form) gives one
statement: ``{'statement_ref' (the leaf record's ref), 'source_ref', 'kind', 'key', 'subject', 'distance', 'basis', the
kind's value fields, 'strength'}``. ``key`` is the sub-key of the row (``organism_expectation_extraction.row_key``).
``subject`` is who the statement is about, the value the leaf chose from the list looked up for the commission
(``organism_expectation_extraction.subjects``). A statement about an unrelated organism, and a statement whose record
leaves ``subject`` or ``basis`` unstated, stays on the sheet with strength 0 and counts as unresolved (it is not
dropped). A record that states no value field, or leaves its sub-key unstated, states no expectation and gives no
statement.

STRENGTH. ``distance`` of a subject from the commissioned taxon T: 0 for T itself (``'<T>:whole'``), 1 for a member
inside T (``'<T>:member'``); for the ancestor A that is k steps above T on its lineage, k for A as a whole
(``'<A>:whole'``) and k + 1 for another member of A (``'<A>:member'``); none for ``unrelated`` and for a subject not
stated. ``closeness = 1 / (1 + distance)``. ``basis_strength`` is 1.0 for a value measured on sequenced genomes the text
names and ``STATED_ONLY_STRENGTH`` for a general statement. ``strength = closeness * basis_strength``: a narrow range
earns the same as a wide one.

SHEET. One row per ``(taxon_id, kind, key)``. A row's state is ``{'row': {'taxon_id', 'kind', 'key'}, 'member_statements':
[statement, ...]}``; the page persists each state as one JSON artifact through its custody-scoped store. A later state of
a row carries its earlier statements forward (``with_statements``; a statement already on the row changes nothing), and
when the references hold several states of one row the last one stands (``sheet_rows``).

VALUE. The statements of one row that come from the same ``source_ref`` are dependent: one group; different sources are
independent. The value of a row is the sum over its groups, taken strongest first, of the strongest strength in the group
divided by k for the k-th group (k = 1, 2, 3, ...): each further independent source adds less than the one before, and a
repeat from the same source adds nothing. ``expectation_held`` is the sum of the row values of one taxon's rows;
``expectation_gain`` is what a held sheet holds over the sheet that was given (never negative: states carry forward).
Nothing is bounded, clamped or rescaled.

FINDING. ``finding`` gives one controlled record per row of the taxon: the row's kind, key and value, the counts of its
statements, sources, measured statements and unresolved statements, and the expectation itself, read from the statements
that have strength (``FINDING_FORM``). For every kind with ``low`` and ``high`` the expectation is a typical value and
the span seen across the sources: ``typical`` is the strength-weighted mean of the statements' midpoints ``(low + high) /
2``, ``low`` the smallest ``low`` and ``high`` the largest ``high``, so the value of a single member does not stand as
the expectation of the group. For the other kinds it is the answer with the largest summed strength. The statements stay
with the page; the finding and the state references go up."""
import json
import math

from method_loop import ChoiceField, Field, RecordForm

from gene_annotation_episode.episodic_workflow.episode_support.grading.taxonomic_classification.ncbi_taxonomy import (
    lineage, prepared_taxonomy)
from gene_annotation_episode.episodic_workflow.episode_support.literature.forms.organism_expectation_extraction import (
    FORMS, KINDS, MOLECULES, ROW_KEYS, TOPOLOGIES, UNRELATED, VALUE_FIELDS, row_key)

# The owner's ruling of 2026-11-22: a stated result is weaker than a measured one.
STATED_ONLY_STRENGTH = 0.25
BASIS_STRENGTH = {'measured_on_named_genomes': 1.0, 'general_statement': STATED_ONLY_STRENGTH}
MEASURED = 'measured_on_named_genomes'


def distance(taxon_id, subject):
    """The distance of ``subject`` (a value of ``organism_expectation_extraction.subjects(taxon_id)``, or None when the
    record does not state it) from the commissioned ``taxon_id``: the number of lineage steps from ``taxon_id`` up to the
    subject's taxon, plus 1 when the subject is a member of that taxon and not the taxon as a whole. None for
    ``unrelated`` and for a subject not stated."""
    if subject is None or subject == UNRELATED:
        return None
    taxon, part = subject.split(':')
    return lineage(prepared_taxonomy(), taxon_id)[::-1].index(int(taxon)) + (part == 'member')


def closeness(steps):
    return 1 / (1 + steps)


def statement(statement_ref, record, taxon_id):
    """The statement the leaf record ``record`` (held under ``statement_ref``) gives for the commissioned ``taxon_id``, or
    None when the record leaves its sub-key or every value field unstated. A record that leaves ``subject`` or ``basis``
    unstated, or whose subject is unrelated, gives a statement of strength 0."""
    kind, identity = record['kind'], record['identity']
    key = row_key(kind, record['fields'])
    values = {name: record['fields'][name] for name in VALUE_FIELDS[kind]}
    if key is None or all(value is None for value in values.values()):
        return None
    steps = distance(taxon_id, identity['subject'])
    strength = (0.0 if steps is None or identity['basis'] is None
                else closeness(steps) * BASIS_STRENGTH[identity['basis']])
    return {'statement_ref': statement_ref, 'source_ref': record['source_ref'], 'kind': kind, 'key': key,
            'subject': identity['subject'], 'distance': steps, 'basis': identity['basis'],
            **values, 'strength': strength}


def statements(leaf_records, taxon_id):
    """The statements the ``(record ref, leaf record)`` pairs ``leaf_records`` give, in their order; a record that gives
    none is left out."""
    made = (statement(ref, record, taxon_id) for ref, record in leaf_records)
    return [item for item in made if item is not None]


def sheet_rows(records, sheet_state_refs):
    """``{(taxon_id, kind, key): row state}`` of the persisted row states ``sheet_state_refs`` (each an artifact read
    through the custody reader ``records``); the last state of a row stands."""
    rows = {}
    for ref in sheet_state_refs:
        state = json.loads(records.get_artifact(ref))
        rows[(state['row']['taxon_id'], state['row']['kind'], state['row']['key'])] = state
    return rows


def with_statements(rows, added, taxon_id):
    """The sheet ``rows`` (``sheet_rows``) with the statements ``added`` on the rows of ``taxon_id``: every row state
    carries its earlier statements forward and takes each added statement it does not hold yet (by ``statement_ref``); a
    row no state held before is made. Pure: the page persists the states."""
    updated = dict(rows)
    for item in added:
        row = (taxon_id, item['kind'], item['key'])
        members = updated[row]['member_statements'] if row in updated else []
        if all(member['statement_ref'] != item['statement_ref'] for member in members):
            updated[row] = {'row': {'taxon_id': taxon_id, 'kind': item['kind'], 'key': item['key']},
                            'member_statements': [*members, item]}
    return updated


def row_value(member_statements):
    """The value of a row: over its groups (the statements of one ``source_ref``), strongest first, the strongest strength
    of the k-th group divided by k."""
    groups = {}
    for item in member_statements:
        groups[item['source_ref']] = max(groups.get(item['source_ref'], 0.0), item['strength'])
    return math.fsum(strength / rank for rank, strength in enumerate(sorted(groups.values(), reverse=True), start=1))


def expectation_held(records, sheet_state_refs, taxon_id):
    """The sum of the row values of the rows of ``taxon_id`` on the sheet ``sheet_state_refs``; 0.0 with no row."""
    return math.fsum(row_value(state['member_statements'])
                     for row, state in sheet_rows(records, sheet_state_refs).items() if row[0] == taxon_id)


def expectation_gain(records, held_state_refs, given_state_refs, taxon_id):
    """What the sheet an episode holds has over the sheet it was given, for ``taxon_id``."""
    return expectation_held(records, held_state_refs, taxon_id) - expectation_held(records, given_state_refs, taxon_id)


def _summed_strength(members, name):
    """{answer: the summed strength of the statements that have strength and state ``name`` as that answer}."""
    sums = {}
    for item in members:
        if item['strength'] > 0 and item[name] is not None:
            sums[item[name]] = sums.get(item[name], 0.0) + item['strength']
    return sums


def _expectation(kind, members):
    """The expectation of a row, from its statements that have strength: for a kind with ``low`` and ``high``,
    ``typical``, the strength-weighted mean of the statements' midpoints ``(low + high) / 2``, ``low``, the smallest
    ``low``, and ``high``, the largest ``high``; for ``genome_molecule`` the molecule and the topology with the largest
    summed strength; for ``special_feature`` the answer with the largest summed strength and ``conflict``, the summed
    strength of the other answer; for ``genetic_code`` the table with the largest summed strength. Of two answers with
    the same summed strength the one stated first stands. A part no statement with strength states is absent."""
    if 'low' in FORMS[kind]:
        weighted = [item for item in members if item['strength'] > 0]
        if not weighted:
            return {}
        total = math.fsum(item['strength'] for item in weighted)
        return {'typical': math.fsum(item['strength'] * (item['low'] + item['high']) / 2 for item in weighted) / total,
                'low': min(item['low'] for item in weighted), 'high': max(item['high'] for item in weighted)}
    expectation = {}
    for name in VALUE_FIELDS[kind]:
        sums = _summed_strength(members, name)
        if sums:
            expectation[name] = max(sums, key=sums.get)
            if kind == 'special_feature':
                expectation['conflict'] = sums.get(not expectation[name], 0.0)
    return expectation


def finding(records, sheet_state_refs, taxon_id):
    """The finding of the sheet ``sheet_state_refs`` for ``taxon_id`` (``FINDING_FORM``): ``{'rows': [...]}``, one record
    per row in the order of kind and key: its ``kind``, its ``key`` (absent for a kind without a sub-key), its ``value``
    (``row_value``), how many statements it holds, from how many sources, how many of them are measured on named genomes
    and how many are unresolved (about an unrelated organism, or with the subject or the basis not stated), and the
    expectation itself."""
    rows = []
    for (row_taxon, kind, key), state in sorted(sheet_rows(records, sheet_state_refs).items()):
        if row_taxon != taxon_id:
            continue
        members = state['member_statements']
        rows.append({'kind': kind, **({'key': key} if key else {}), 'value': row_value(members),
                     'statement_count': len(members),
                     'source_count': len({item['source_ref'] for item in members}),
                     'measured_count': sum(item['basis'] == MEASURED for item in members),
                     'unresolved_count': sum(item['distance'] is None or item['basis'] is None for item in members),
                     **_expectation(kind, members)})
    return {'rows': rows}


# ---------------------------------------------------------------------------------------------------------------
# What a page returns: credit, the finding of its sheet (controlled numbers, counts and vocabulary values) and,
# selectable, the references of the persisted row states. The leaf records and the statements stay in the page.
# ---------------------------------------------------------------------------------------------------------------
SHEET_STATE_REFS = 'sheet_state_refs'
_WHEN_STRENGTH = 'absent when no statement of the row has strength'
ROW_FORM = RecordForm({
    'kind': ChoiceField('text', 'The kind of expectation the row holds', tuple(KINDS)),
    'key': ChoiceField('text', 'The sub-key of the row (a feature type or a special feature); '
                       'absent for a kind without one',
                       tuple(dict.fromkeys(key for keys in ROW_KEYS.values() for key in keys if key)), required=False),
    'value': Field('number', 'The value of the row: over its independent sources, strongest first, the strongest '
                   'strength of the k-th source divided by k'),
    'statement_count': Field('integer', 'The number of statements the row holds'),
    'source_count': Field('integer', 'The number of sources those statements come from'),
    'measured_count': Field('integer', 'The number of those statements measured on sequenced genomes the text names'),
    'unresolved_count': Field('integer', 'The number of those statements that are about an unrelated organism or leave '
                              'who they are about or what they rest on unstated'),
    'typical': Field('number', 'The typical value: the strength-weighted mean of the midpoints of the statements that '
                     'have strength; ' + _WHEN_STRENGTH, required=False),
    'low': Field('number', 'The smallest low end among the statements that have strength; ' + _WHEN_STRENGTH,
                 required=False),
    'high': Field('number', 'The largest high end among the statements that have strength; ' + _WHEN_STRENGTH,
                  required=False),
    'molecule': ChoiceField('text', 'The molecule of the genome with the largest summed strength; ' + _WHEN_STRENGTH,
                            MOLECULES, required=False),
    'topology': ChoiceField('text', 'The topology of the genome with the largest summed strength; ' + _WHEN_STRENGTH,
                            TOPOLOGIES, required=False),
    'present': Field('boolean', 'Whether the genome has the special feature: the answer with the largest summed '
                     'strength; ' + _WHEN_STRENGTH, required=False),
    'conflict': Field('number', 'The summed strength of the statements that give the other answer; '
                      + _WHEN_STRENGTH, required=False),
    'table': Field('integer', 'The NCBI translation table with the largest summed strength; ' + _WHEN_STRENGTH,
                   required=False),
})
FINDING_FORM = RecordForm({
    'rows': Field('list', 'One entry per row of the sheet of the commissioned organism: the controlled features of the '
                  'row and its expectation', items=ROW_FORM),
})


def sheet_return_fields():
    """The fields of a page's return: credit and finding always; the state references selectable."""
    return {
        'credit': Field('number', "The Episode's credit when its controller stopped it"),
        'finding': Field('record', 'The rows of the expectation sheet of the commissioned organism', form=FINDING_FORM),
        SHEET_STATE_REFS: Field('record_refs', 'The persisted row states of the expectation sheet (one record per row, '
                                'the whole sheet as it stands after this page)', required=False),
    }


def information_needs(organism):
    """The needs the page's content assessment measures every candidate against: one per kind of expectation, the kind's
    plain line asked of ``organism`` (``organism_expectation_extraction.organism``: its name and lineage). Each kind is its
    own table of the assessment."""
    return [{'need_id': 'expectation:' + kind, 'table': kind, 'kind': 'expectation', 'label': kind,
             'columns': list(FORMS[kind]),
             'description': (f"A statement of this kind about the genome of {organism['scientific_name']}, of a group "
                             f"that contains it ({', '.join(organism['lineage'])}) or of a close relative: {line}")}
            for kind, line in KINDS.items()]
