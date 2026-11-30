"""The organism expectation leaf extraction: one kind of statement about a genome extracted from one text a leaf episode
reads (a chunk, a table, a window of a document read in order). The leaf episodes (``page/chunk``, ``page/table``,
``page/report``) each call these functions from their own ``task.py``, ``credit.py`` and ``messages/internal_summary.py``
with their own pieces: what the text is called (``text``: 'chunk', 'table', 'window'; it is the noun of every instruction
and the context key of the text), an optional sentence of their own on how their text reads (``reading``), and which
window's standing records the model is shown.

The commission names the organism the arm is commissioned on (``taxon_id``, an NCBI taxon id), not a kind: the page has
not read the text. The kinds offered are the fixed list ``KINDS``, each with one plain line. The leaf's model first NAMES
every kind the text states for the organism, for a group of its lineage or for a close relative (``kind_request``/
``kind_call``; an empty list when the text states none, in which case the window is done without a record); the unit then
fills the form of each named kind, once, in the episode's own ``credit.py`` (``answer_schema``, ``extraction_instructions``,
``extraction_context``; ``keep_leaf_records`` holds the filled form). The model is shown the organism's scientific name and
the names of its lineage (``organism``, read from the prepared NCBI taxonomy).

A form is made of entries (``entry_schema``). An entry holds the fields of its kind (``FORMS``) and the identity block
(``IDENTITY``): ``subject``, who the statement is about, one value of a list looked up for the commission (``subjects``:
the commissioned organism itself or a member of it, each group of its lineage as a whole or another member of that group,
or an unrelated organism), and ``basis``, what the statement rests on (a value measured on sequenced genomes the text
names, or a general statement). A kind without a sub-key has one entry per window: its form is the entry. A kind with a
sub-key (``SUB_KEYS``: a feature type, a special feature) can be stated several times in one window,
so its form is a list of entries (``entries``, at least one), each with its own sub-key, values, subject, basis and quotes.
Each entry becomes its own leaf record.

Every field is either stated (``status`` 'stated': ``value``, ``quote``, ``support``) or unavailable (``status``
'unavailable': a ``reason`` and nothing else). The model gives only the quote of each stated field; code finds the UTF-8
byte span, and a quote that does not occur in the text exactly once is refused (``ExtractionRefused``). ``leaf_record``
turns an entry into the record of that kind (pure: ``keep_leaf_records`` holds the records through the custody-scoped
store). A field the text does not state is None in the record. Turning the records into statements of a sheet belongs to
the page's update (``organism_expectation_sheet``).

The instruction texts are templates: ``{text}`` stands for the name of the text and is filled by ``extraction_instructions``
and ``kind_request``."""
import itertools
import json

from jsonschema import Draft202012Validator

from episode_runtime import ModelRequest, ToolCall

from gene_annotation_episode.episodic_workflow.episode_support.grading.sequence_features.feature_types import (
    KINDS as FEATURE_KINDS)
from gene_annotation_episode.episodic_workflow.episode_support.grading.taxonomic_classification.ncbi_taxonomy import (
    lineage, prepared_taxonomy, taxon_row)
from gene_annotation_episode.episodic_workflow.episode_support.literature.grading.literature_quote_support import SUPPORTS
from gene_annotation_episode.episodic_workflow.episode_support.model_exchange.experimental_activity_evidence.action_transport import (
    decode_response, generation_schema)
from gene_annotation_episode.episodic_workflow.episode_support.records.experimental_activity_evidence.domain import canonical

# The fixed list of expectation kinds, each with the one plain line the model is shown.
KINDS = {
    'genome_length': 'The length of the complete genome, in nucleotides.',
    'gc_content': 'The G+C content of the genome, as a fraction from 0 to 1.',
    'genome_molecule': 'What the genome is made of (double- or single-stranded DNA or RNA, the sense of a single-stranded '
                       'RNA, reverse transcribing or not) and whether it is linear or circular.',
    'segment_count': 'The number of segments the genome consists of.',
    'gene_count': 'The number of protein-coding genes or open reading frames of the genome.',
    'coding_density': 'The share of the genome that is coding, as a fraction from 0 to 1.',
    'feature_count': 'The number of features of one type in the genome (for example its tRNA genes).',
    'feature_length': 'The length, in nucleotides, of the complete features of one type in the genome (for example its '
                      'coding sequences).',
    'special_feature': 'Whether the genome has one special feature of gene expression (a ribosomal frameshift, a stop '
                       'codon readthrough, splicing, overlapping genes, a polyprotein, an internal ribosome entry site, '
                       'leaky scanning, RNA editing, a subgenomic RNA).',
    'genetic_code': 'The genetic code the genome is translated with, as an NCBI translation table number.',
}

MOLECULES = ('dsDNA', 'ssDNA', 'dsRNA', 'ssRNA_positive', 'ssRNA_negative', 'ssRNA_ambisense',
             'ssRNA_reverse_transcribing', 'dsDNA_reverse_transcribing')
TOPOLOGIES = ('linear', 'circular')
SPECIAL_FEATURES = ('ribosomal_frameshift', 'stop_codon_readthrough', 'splicing', 'overlapping_genes', 'polyprotein',
                    'internal_ribosome_entry_site', 'leaky_scanning', 'rna_editing', 'subgenomic_rna')
BASES = ('measured_on_named_genomes', 'general_statement')

# What a field holds: an integer of 0 or more, a fraction from 0 to 1, one value of a fixed list, or yes or no.
_INTEGER, _FRACTION, _BOOLEAN = ('integer',), ('fraction',), ('boolean',)
_INTEGER_RANGE = {'low': _INTEGER, 'high': _INTEGER}
_FRACTION_RANGE = {'low': _FRACTION, 'high': _FRACTION}
# The form of each kind: its fields in order. ``feature_kind`` is the fixed list of feature types that feature calling
# writes (``grading/sequence_features/feature_types.KINDS``).
FORMS = {
    'genome_length': _INTEGER_RANGE,
    'gc_content': _FRACTION_RANGE,
    'genome_molecule': {'molecule': ('choice', MOLECULES), 'topology': ('choice', TOPOLOGIES)},
    'segment_count': _INTEGER_RANGE,
    'gene_count': _INTEGER_RANGE,
    'coding_density': _FRACTION_RANGE,
    'feature_count': {'feature_kind': ('choice', FEATURE_KINDS), **_INTEGER_RANGE},
    'feature_length': {'feature_kind': ('choice', FEATURE_KINDS), **_INTEGER_RANGE},
    'special_feature': {'feature': ('choice', SPECIAL_FEATURES), 'present': _BOOLEAN},
    'genetic_code': {'table': _INTEGER},
}
# The fields of a kind that say WHICH row of the sheet its statement belongs to (the sub-key); the other fields are its
# value. A kind listed here can be stated several times in one window, once per sub-key: its form is a list of entries.
SUB_KEYS = {'feature_count': ('feature_kind',), 'feature_length': ('feature_kind',), 'special_feature': ('feature',)}
VALUE_FIELDS = {kind: tuple(name for name in form if name not in SUB_KEYS.get(kind, ())) for kind, form in FORMS.items()}
# Every sub-key a kind can have ('' for a kind without one): the rows of the sheet are (taxon, kind, one of these).
ROW_KEYS = {kind: tuple(':'.join(parts) for parts in itertools.product(*(form[name][1] for name in SUB_KEYS.get(kind, ()))))
            for kind, form in FORMS.items()}

KEY = 'identity'   # the one key under which the identity block sits in an entry the model fills
ENTRIES = 'entries'   # the one key of the form of a kind with a sub-key: its list of entries
# The identity block of every entry: who the statement is about and what it rests on.
IDENTITY = ('subject', 'basis')
UNRELATED = 'unrelated'   # the subject of a statement about an organism outside every group of the commissioned lineage
# Why a field is unavailable: a fixed vocabulary.
REASONS = ('not_stated_in_passage', 'ambiguous_or_conflicting_in_passage')
# How well the quote supports a stated field: a fixed vocabulary (SUPPORTS). Null when the field is unavailable.
SUPPORT_MEANING = "Required when the status is 'stated', null when it is 'unavailable'. direct: the quote itself states the value or fact. implied: the quote states it only by implication. about_something_else: the quote is on the topic but is really about another measurement or condition."

# What ``low`` and ``high`` measure in each kind that has them.
QUANTITY = {
    'genome_length': 'the length of the genome in nucleotides',
    'gc_content': 'the G+C content of the genome, as a fraction from 0 to 1',
    'segment_count': 'the number of segments of the genome',
    'gene_count': 'the number of protein-coding genes or open reading frames of the genome',
    'coding_density': 'the share of the genome that is coding, as a fraction from 0 to 1',
    'feature_count': 'the number of features of the stated feature_kind in the genome',
    'feature_length': 'the length in nucleotides of a complete feature of the stated feature_kind',
}
MEANING = {
    'molecule': 'What the genome is made of, when the passage says it: double-stranded DNA (dsDNA), single-stranded DNA (ssDNA), double-stranded RNA (dsRNA), single-stranded RNA of positive sense (ssRNA_positive), of negative sense (ssRNA_negative) or ambisense (ssRNA_ambisense), single-stranded RNA that is reverse transcribed (ssRNA_reverse_transcribing), double-stranded DNA that is reverse transcribed (dsDNA_reverse_transcribing).',
    'topology': 'Whether the passage says the genome is linear or circular.',
    'feature_kind': 'The type of feature the passage counts or gives the length of, one of the fixed list (for example CDS for coding sequences, tRNA, rRNA, mature_peptide). Stated only when the passage names the type; the quote is the words that name it.',
    'feature': 'The special feature of gene expression the passage speaks of, one of the fixed list. The quote is the words that name it.',
    'present': 'Whether the passage says the genome has that feature (true) or says it does not have it (false). Silence is unavailable, not false.',
    'table': 'The number of the NCBI translation table (the genetic code) the passage says the genome is translated with, as a whole number (1 for the standard code, 11 for the bacterial, archaeal and plant plastid code).',
}
IDENTITY_MEANING = {
    'subject': 'Who the passage makes this statement about: one value of the list in subjects (the organism you were given or a member of it, a group of its lineage as a whole or another member of that group, or unrelated). The quote is the words of the passage that name the organism or group the statement is about. Stated only when the passage names whose genome the statement is about.',
    'basis': 'What the statement rests on. measured_on_named_genomes: the passage reports the value from sequenced genomes that it names or tabulates. general_statement: the passage states it without reporting such a measurement. The quote is the words that show which of the two it is.',
}


def organism(taxon_id):
    """The organism the model is shown: its taxon id, its scientific name and the names of its lineage, from the widest
    group down to the organism itself, read from the prepared NCBI taxonomy. A taxon the taxonomy does not hold raises."""
    taxonomy = prepared_taxonomy()
    row = taxon_row(taxonomy, taxon_id)
    return {'taxon_id': taxon_id, 'scientific_name': row['name'],
            'lineage': [taxon_row(taxonomy, taxon)['name'] for taxon in row['lineage_taxon_ids']]}


def subjects(taxon_id):
    """{value: its plain line}: who a statement can be about, for the commissioned organism T (``taxon_id``), read from the
    prepared NCBI taxonomy, in this order: ``'<T>:whole'`` (T itself), ``'<T>:member'`` (a named member inside T), then
    for every ancestor A of T on its lineage, from the nearest up, ``'<A>:whole'`` (A as a whole) and ``'<A>:member'``
    (another member of A that is not on T's own line), and ``'unrelated'``. Each line names the taxon with its scientific
    name and its NCBI rank. A taxon the taxonomy does not hold raises."""
    taxonomy = prepared_taxonomy()

    def named(taxon):
        node = taxonomy['nodes'][taxon]
        return node['name'] + ' (' + node['rank'] + ')'

    own = named(taxon_id)
    values = {
        f'{taxon_id}:whole': f'The statement is about {own} itself, the organism you were given.',
        f'{taxon_id}:member': f'The statement is about a named member inside {own}: a species, strain or isolate of it.'}
    for ancestor in lineage(taxonomy, taxon_id)[-2::-1]:
        group = named(ancestor)
        values[f'{ancestor}:whole'] = f'The statement is about {group} as a whole, a group that contains {own}.'
        values[f'{ancestor}:member'] = (f'The statement is about another member of {group} that is not on the line of '
                                        f'{own}: a relative of it inside {group}.')
    values[UNRELATED] = 'The statement is about an organism that shares none of these groups.'
    return values


def row_key(kind, fields):
    """The sub-key of the row a record of ``kind`` with the field values ``fields`` belongs to: the values of the kind's
    sub-key fields joined by ':' ('' for a kind without one); None when a sub-key field is not stated."""
    parts = [fields[name] for name in SUB_KEYS.get(kind, ())]
    return None if None in parts else ':'.join(parts)


def _nullable(schema):
    return {'anyOf': [schema, {'type': 'null'}]}


def _value_schema(rule):
    if rule[0] == 'integer':
        return {'type': 'integer', 'minimum': 0}
    if rule[0] == 'fraction':
        return {'type': 'number', 'minimum': 0, 'maximum': 1}
    if rule[0] == 'choice':
        return {'enum': list(rule[1])}
    return {'type': 'boolean'}


def _meaning(kind, name):
    if name == 'low':
        return 'The low end of ' + QUANTITY[kind] + ', as the passage states it: the lower end of a stated range, or the one value, exact or approximate, when the passage gives one value.'
    if name == 'high':
        return 'The high end of ' + QUANTITY[kind] + ', as the passage states it: the upper end of a stated range, or the one value, exact or approximate, when the passage gives one value.'
    return MEANING[name]


def _field_schema(rule, meaning):
    properties = {'status': {'enum': ['stated', 'unavailable']}, 'value': _nullable(_value_schema(rule)),
                  'quote': _nullable({'type': 'string', 'minLength': 1}),
                  'support': {**_nullable({'enum': list(SUPPORTS)}), 'description': SUPPORT_MEANING},
                  'reason': _nullable({'enum': list(REASONS)})}
    return {'type': 'object', 'additionalProperties': False, 'description': meaning, 'required': list(properties),
            'properties': properties}


def identity_answer_schema(taxon_id):
    """The JSON schema of the identity block: one object per identity field; ``subject`` offers the values of
    ``subjects(taxon_id)``."""
    rules = {'subject': ('choice', tuple(subjects(taxon_id))), 'basis': ('choice', BASES)}
    schema = {name: _field_schema(rules[name], IDENTITY_MEANING[name]) for name in IDENTITY}
    return {'type': 'object', 'additionalProperties': False, 'required': list(schema), 'properties': schema,
            'description': 'Who this statement is about and what the statement rests on.'}


def entry_schema(kind, taxon_id):
    """The schema of one entry of ``kind``: one object per field of the kind's form plus the identity block."""
    schema = {name: _field_schema(rule, _meaning(kind, name)) for name, rule in FORMS[kind].items()}
    return {'type': 'object', 'additionalProperties': False, 'required': [*schema, KEY],
            'properties': {**schema, KEY: identity_answer_schema(taxon_id)}}


def answer_schema(kind, taxon_id):
    """The schema the model fills for ``kind`` and the commissioned organism ``taxon_id``: the entry itself for a kind
    without a sub-key; for a kind with one, ``entries``, the list of its entries (at least one)."""
    entry = entry_schema(kind, taxon_id)
    if kind not in SUB_KEYS:
        return entry
    return {'type': 'object', 'additionalProperties': False, 'required': [ENTRIES],
            'properties': {ENTRIES: {'type': 'array', 'minItems': 1, 'items': entry}}}


def entries(kind, answer):
    """The entries of an answer filled under ``answer_schema``, in the order given: the answer itself for a kind without
    a sub-key, the list under ``entries`` for a kind with one."""
    return answer[ENTRIES] if kind in SUB_KEYS else [answer]


def split_entry(entry):
    """``(the kind's fields, identity block)`` of one entry."""
    return {name: item for name, item in entry.items() if name != KEY}, entry[KEY]


class ExtractionRefused(ValueError):
    """The answer does not satisfy the answer schema, a rule of its fields, or a quote is not found once in the text."""


def _refuse(name, code, detail=None):
    raise ExtractionRefused(name + ':' + code + ('' if detail is None else ':' + str(detail)))


def quote_span(chunk, quote):
    """The (start, end) byte span of ``quote`` in ``chunk``, counted in UTF-8 bytes from the first byte of the chunk
    (end is the byte after the last). None unless the quote occurs exactly once."""
    at = chunk.find(quote)
    if not quote or at < 0 or chunk.find(quote, at + 1) >= 0:
        return None
    start = len(chunk[:at].encode('utf-8'))
    return start, start + len(quote.encode('utf-8'))


def _items(entry):
    """{field name: its answer} of one entry: the fields of the kind's form by their names, the identity fields as
    ``identity.<name>``."""
    form, identity = split_entry(entry)
    return {**form, **{KEY + '.' + name: item for name, item in identity.items()}}


def validate_answer(kind, taxon_id, answer, chunk):
    """Raise ``ExtractionRefused`` unless ``answer`` satisfies ``answer_schema(kind, taxon_id)`` and, in every entry, every
    stated field carries a value, a quote and a support and no reason, every unavailable one a reason and nothing else,
    every stated field's quote occurs exactly once in ``chunk``, and ``low`` and ``high`` are stated together with ``low``
    not above ``high``. A refusal in an entry of a list names the entry (``entries.<index>.<field>``). Returns ``answer``."""
    errors = sorted(Draft202012Validator(answer_schema(kind, taxon_id)).iter_errors(answer),
                    key=lambda error: [str(part) for part in error.path])
    if errors:
        _refuse('.'.join(str(part) for part in errors[0].path) or 'answer', 'schema', errors[0].message[:200])
    carried = ('value', 'quote', 'support')
    for index, entry in enumerate(entries(kind, answer)):
        at = ENTRIES + '.' + str(index) + '.' if kind in SUB_KEYS else ''
        items = _items(entry)
        for name, item in items.items():
            if item['status'] == 'unavailable':
                if item['reason'] is None or any(item[key] is not None for key in carried):
                    _refuse(at + name, 'unavailable_has_a_reason_and_nothing_else')
                continue
            if item['reason'] is not None or any(item[key] is None for key in carried):
                _refuse(at + name, 'stated_has_value_quote_support_and_no_reason')
            if item['quote'] not in chunk:
                _refuse(at + name, 'quote_is_not_in_the_chunk')
            if quote_span(chunk, item['quote']) is None:
                _refuse(at + name, 'quote_occurs_more_than_once', 'make_the_quote_longer_so_it_occurs_once')
        if 'low' in items:
            if items['low']['status'] != items['high']['status']:
                _refuse(at + 'high', 'low_and_high_are_stated_together')
            if items['low']['status'] == 'stated' and items['low']['value'] > items['high']['value']:
                _refuse(at + 'high', 'high_is_below_low')
    return answer


# What a statement is, the same words for the naming and for the fill: what characterizes the genomes of the organism or
# of a group containing it as a whole, with the one contrast, a value of one study's own material.
STATEMENT_PARAGRAPH = (
    'A statement is what the {text} says that characterizes the genomes of that organism, or of a group that contains '
    'it, as a whole: the size of the complete genome, its base composition, what kind of molecule it is, how many '
    'segments it has, how many genes it has, how much of it is coding, how many features of one type it has and how '
    'long complete features of that type are, which special features of gene expression it has, and its genetic code. '
    'The complete genome of one named member (a strain or an isolate whose whole genome was sequenced) is such a '
    'statement. A value that belongs to one study\'s own material is not a statement: a sequenced fragment or amplicon, '
    'a partial gene, a primer product, a comparison between particular isolates, a value of one experiment\'s '
    'construct. A fragment of 600 nucleotides that a study amplified from a gene says how long the fragment is, not '
    'how long the gene is.\n')
EXTRACTION_INSTRUCTIONS = (
    'You are the extraction step of a system that collects what published sources state about the genome of one '
    'organism. You are given one {text} of text from a published source, the organism (organism: its NCBI taxon id, its '
    'scientific name and its lineage, the names of the groups that contain it from the widest down to the organism '
    'itself) and one kind of statement about a genome (kind, with its plain line in kind_line). The {text} may make a '
    'statement of this kind about the organism, about a group of its lineage or about a close relative that shares the '
    'lower groups of that lineage. A fixed program will later compare a genome and its annotation with the values you '
    'extract, so you extract exactly the items listed in the answer form and nothing else. You do not judge the '
    'statement and you add no commentary.\n'
    + STATEMENT_PARAGRAPH +
    'What to return: one JSON object that answers every field of the answer form. Each field is either stated or '
    'unavailable.\n'
    '- stated: the {text} itself says it. Give the value (a number, true or false, or one word of the fixed list the '
    'field offers) and the quote, which is the exact words of the {text} that state it, copied character for character. '
    'Keep the quote short, only the words that state this value, but long enough that it occurs once in the {text}. '
    'You give no positions; a program finds them.\n'
    '- unavailable: the {text} does not state it. Give the reason from the fixed list and set value and quote to null. '
    'Never guess, never infer a value the {text} does not state, and never write 0 for a value that is not given. For a '
    'true/false field, answer false only when the {text} says the genome does not have the thing; silence is '
    'unavailable, not false.\n'
    'A length is given in nucleotides (7.5 kb is 7500; 4.6 Mb is 4600000) and a share as a fraction from 0 to 1 (41.2% '
    'is 0.412). A number is recorded as the {text} gives it: the form does not ask for more exactness than the {text} '
    'has. For low and high: when the {text} gives a range, low and high are its two ends, each with its own quote ("7.2 '
    'to 7.5 kb": low is 7200 and high is 7500); when the {text} gives one value, exact or approximate, low and high are '
    'both that value, with the same quote ("about 7.5 kb": low and high are both 7500). State both or neither. If the '
    '{text} makes no statement of this kind, every field is unavailable.\n'
    'For every stated field also give support, which says how well the quote supports that value: direct if the quote '
    'itself states the value or fact; implied if the quote states it only by implication; about_something_else if the '
    'quote is on the topic but is really about another measurement or organism. For an unavailable field set support '
    'to null.')
# For a kind without a sub-key: the form is one entry, so one statement of the kind is extracted from the {text}.
ONE_ENTRY_PARAGRAPH = (
    '\nThe answer form holds one statement of this kind. If the {text} makes statements of this kind about several '
    'organisms, extract the one about the organism or group closest to the organism you were given, using only '
    'statements about that one.')
# For a kind with a sub-key: the form is a list of entries, one per thing the {text} states this kind for.
ENTRIES_PARAGRAPH = (
    '\nThe answer form is a list, entries, of one or more entries; each entry answers every field for ONE statement of '
    'this kind. The {text} can state this kind more than once, each time for something else ({sub_key}): give one '
    'entry for each, with its own values, its own subject and basis and its own quotes, and never two entries for the '
    'same {sub_key}. Use only statements about that one thing in its entry. If the {text} makes no statement of this '
    'kind, give one entry in which every field is unavailable.')
SUB_KEY_WORDS = {'feature_count': 'a feature type', 'feature_length': 'a feature type',
                 'special_feature': 'a special feature'}
QUOTE_UNIQUENESS = (
    '\nBefore you answer, check every quote: the exact quote text must appear only once in the {text}. The same words '
    'often appear more than once (a number, a unit, an organism name), so extend the quote with the neighbouring '
    'words until it is unique; prefer a quote that includes the value or the distinctive words of the sentence. '
    'Do not state a true or false fact by working it out from other numbers in the {text}: a fact is stated only when the '
    'quote itself says it. '
    'Copy look-alike characters exactly as the {text} has them: the minus sign, hyphen and en dash are different '
    'characters, and so are a space and a non-breaking space; do not replace one by another.')
# The same plain rule for every kind: the identity block of an entry (who this {text} speaks of, and on what basis).
IDENTITY_PARAGRAPH = (
    '\nEvery statement also has an identity block, which says who the statement is about and what it rests on; it '
    'follows the same rules (stated with a quote and a support, or unavailable with a reason) and the quote must be '
    'unique in the {text}. subject says who the {text} makes this statement about. Its value is one of the list in '
    'subjects, where each value has one plain line: the organism you were given itself; a named member inside it; a '
    'group of its lineage as a whole; another member of such a group, a relative of the organism you were given; or '
    'unrelated, an organism that shares none of these groups. Choose the value of the lowest group that fits. Its quote '
    'is the words of the {text} that name the organism or group the statement is about, a short unique span. If the '
    '{text} does not name whose genome the statement is about, answer unavailable. basis says what the statement rests '
    'on: measured_on_named_genomes when the {text} reports the value from sequenced genomes that it names or tabulates '
    '(an accession, a strain or an isolate with its sequenced genome); general_statement when the {text} states it '
    'without reporting such a measurement. Its quote is the words that show which of the two it is. For the complete '
    'genome of one named member, subject is the member value of the lowest group that member belongs to and basis is '
    'measured_on_named_genomes.')
# Shown only from the second extraction of a window on: what the earlier extraction already states and leaves unstated.
CONTINUATION_PARAGRAPH = (
    '\nThis {text} has been extracted before. The context lists the fields your earlier extraction already stated '
    '(already_stated_fields) and the fields it left unavailable (not_yet_stated_fields). Give the complete answer again, '
    'keeping the same value, quote and support for every field you already stated, and look through the {text} once more '
    'only for the fields not yet stated: state one only when the {text} itself says it. If the {text} states none of them, '
    'repeat your answer unchanged; nothing more can be extracted from this {text}.')


def extraction_instructions(kind, *, text, reading='', continuing=False):
    """The instructions of one extraction: the extraction's instructions, the paragraph of the form of ``kind`` (one entry,
    or a list of entries for a kind with a sub-key), the episode's own ``reading`` sentence ('' for none; it starts with a
    newline), the quote rule, the identity paragraph and, when ``continuing`` (the text was extracted before), the
    continuation paragraph. Every '{text}' of the library's texts is ``text``, the name of what the episode reads. The
    kind and its plain line are in the context (``extraction_context``)."""
    form = (ENTRIES_PARAGRAPH.format(text=text, sub_key=SUB_KEY_WORDS[kind]) if kind in SUB_KEYS
            else ONE_ENTRY_PARAGRAPH.format(text=text))
    return (EXTRACTION_INSTRUCTIONS.format(text=text) + form + reading + QUOTE_UNIQUENESS.format(text=text)
            + IDENTITY_PARAGRAPH.format(text=text) + (CONTINUATION_PARAGRAPH.format(text=text) if continuing else ''))


def extraction_context(kind, taxon_id, content, already_stated, not_yet_stated, *, text):
    """The context the model is shown to fill the form of ``kind`` from ``content`` (the text the episode reads, shown under
    the key ``text``) for the organism ``taxon_id`` (shown with its name and lineage, and with ``subjects``, the values of
    the ``subject`` field each with its plain line): when ``already_stated`` (the fields the standing records of this text
    state) is not empty the fill continues an earlier one and also shows ``not_yet_stated``. Instructions:
    ``extraction_instructions`` (with ``continuing`` true then); schema: ``answer_schema``."""
    context = {'kind': kind, 'kind_line': KINDS[kind], 'organism': organism(taxon_id), 'subjects': subjects(taxon_id),
               text: content}
    if already_stated:
        context['already_stated_fields'] = already_stated
        context['not_yet_stated_fields'] = not_yet_stated
    return context


def keep_leaf_records(store, arguments, answer):
    """Holds, through the scoped ``store``, the leaf record of every entry of the filled form ``answer`` (under
    ``answer_schema``) for the window in ``arguments`` (``kind``, ``source_ref``, ``chunk``, ``offset``, ``limit``,
    ``taxon_id``); returns their record refs in the order of the entries; a quote not found once in the window raises
    ``ExtractionRefused`` and no record is held."""
    kind = arguments['kind']
    validate_answer(kind, arguments['taxon_id'], answer, arguments['chunk'])
    refs = []
    for entry in entries(kind, answer):
        form, identity_answer = split_entry(entry)
        record = leaf_record({'kind': kind, 'answer': form, 'identity': identity_answer,
                              'source_ref': arguments['source_ref'], 'chunk': arguments['chunk'],
                              'offset': arguments['offset'], 'limit': arguments['limit'],
                              'taxon_id': arguments['taxon_id']})
        refs.append(store.artifact(canonical(record), 'application/json'))
    return refs


# The first choice of a leaf on one window: which kinds the window states. The page has not read the text, so it hands the
# leaf the organism only; the leaf names the kinds (of the fixed list, or none) and then fills each one's form.
KIND_INSTRUCTIONS = (
    'You are the first step of a system that collects what published sources state about the genome of one organism. '
    'You are given one {text} of text from a published source and the organism (organism: its NCBI taxon id, its '
    'scientific name and its lineage, the names of the groups that contain it from the widest down to the organism '
    'itself). Say which kinds of statement about a genome, if any, the {text} makes about this organism, about a group '
    'of its lineage or about a close relative that shares the lower groups of that lineage. The kinds are listed in '
    'kinds, each with one plain line that says what it is.\n'
    + STATEMENT_PARAGRAPH +
    'Answer with the list of every listed kind that the {text} itself makes such a statement of about one of those (a '
    'value, a range, or that the genome has or does not have a feature), each kind once, or with an empty list when the '
    '{text} makes none about them. A {text} that states two or three kinds names all of them. A kind that the {text} '
    'gives only as a value of one study\'s own material, states only about an organism outside the lineage, or only '
    'mentions without stating it, is not named. You '
    'extract nothing now: a later step reads the {text} again and fills in the form of each kind you name.')


def kind_schema():
    """The schema of the naming: one field, ``kinds``, the list of the kinds the text states (empty: none)."""
    return {'type': 'object', 'additionalProperties': False, 'required': ['kinds'],
            'properties': {'kinds': {'type': 'array', 'items': {'type': 'string', 'enum': list(KINDS)}}}}


def kind_context(taxon_id, content, *, text):
    """The context of the naming: the organism (its name and lineage), the kinds with their plain lines and ``content``
    under the key ``text``."""
    return {'organism': organism(taxon_id), 'kinds': KINDS, text: content}


def kind_request(taxon_id, content, *, text):
    """The model request that names the kinds ``content`` (the text, shown under the key ``text``) states."""
    return ModelRequest('REASONING', KIND_INSTRUCTIONS.format(text=text), kind_context(taxon_id, content, text=text), generation_schema(kind_schema()))


def kind_call(response, taxon_id, content, already_stated, not_yet_stated, *, source_ref, offset, limit):
    """The ``extract`` call of the model's naming ``response``: ``kinds`` are the kinds named, each once, in the order
    named (an empty list: the window is done without a record)."""
    kinds = decode_response(response, kind_schema())['kinds']
    return ToolCall('extract', {'kinds': kinds, 'taxon_id': taxon_id,
                                'source_ref': source_ref, 'chunk': content, 'offset': offset, 'limit': limit,
                                'already_stated_fields': already_stated,
                                'not_yet_stated_fields': not_yet_stated})


def _span(chunk, offset, item):
    start, end = quote_span(chunk, item['quote'])
    return {'locator': 'bytes ' + str(offset + start) + '-' + str(offset + end) + ' of the source', 'quote': item['quote']}


def leaf_record(arguments):
    """The leaf record one entry of a fill makes (``kind``, ``answer``: the entry's fields of the kind, ``identity``: its
    identity block, ``source_ref``, ``chunk``, ``offset``, ``limit``, ``taxon_id``): the value of every field of the kind
    (``fields``) and of the identity block (``identity``: ``subject`` and ``basis``), None where the text does not state
    it, with the support and the quote's span of every stated field and the reason of every unavailable one (keyed by the
    field's name, an identity field as ``identity.<name>``). Its expectation ref is ``kind:source:offset-end`` of the
    window for a kind without a sub-key and ``kind:key:source:offset-end`` for a kind with one (the key is empty when the
    entry does not state it). Pure: the episode holds it."""
    kind, chunk, offset = arguments['kind'], arguments['chunk'], arguments['offset']
    items = {**arguments['answer'], **{KEY + '.' + name: item for name, item in arguments['identity'].items()}}
    stated = {name: item for name, item in items.items() if item['status'] == 'stated'}
    fields = {name: arguments['answer'][name]['value'] for name in FORMS[kind]}
    window = str(offset) + '-' + str(offset + arguments['limit'])
    return {'kind': kind,
            'expectation_ref': ':'.join([kind, *([row_key(kind, fields) or ''] if kind in SUB_KEYS else []),
                                         arguments['source_ref'], window]),
            'source_ref': arguments['source_ref'], 'taxon_id': arguments['taxon_id'],
            'span_start': offset, 'span_end': offset + len(chunk.encode('utf-8')),
            'fields': fields, 'identity': {name: arguments['identity'][name]['value'] for name in IDENTITY},
            'support': {name: item['support'] for name, item in stated.items()},
            'unavailable_reasons': {name: item['reason'] for name, item in items.items() if name not in stated},
            'spans': {name: _span(chunk, offset, item) for name, item in stated.items()}}


def asked_fields(record):
    """The names of the fields the leaf record's entry asked: the fields of its kind and the identity fields."""
    return ['fields.' + name for name in record['fields']] + [KEY + '.' + name for name in record['identity']]


def stated_fields(record):
    """The names, among ``asked_fields(record)``, that the leaf record states: a field whose value is not None."""
    return (['fields.' + name for name, value in record['fields'].items() if value is not None]
            + [KEY + '.' + name for name, value in record['identity'].items() if value is not None])


def one_record_per_window(held):
    """The leaf records that stand, one per expectation ref (kind, sub-key, source and window): ``held`` is the (record
    ref, leaf record) pairs in arrival order. A re-extraction of the same window supersedes, it is not merged: the record
    that stands is the one stating the most fields (``stated_fields``), ties broken by the latest. Returns the record refs
    that stand, in the arrival order of their expectation refs' first records. A record ref held twice is one record."""
    standing, order = {}, []
    for ref, record in held:
        key = record['expectation_ref']
        if key not in standing:
            order.append(key)
        elif standing[key][0] == ref:
            continue
        count = len(stated_fields(record))
        if key not in standing or count >= standing[key][1]:
            standing[key] = (ref, count)
    return [standing[key][0] for key in order]


def field_counts(records, record_refs):
    """{'stated', 'newly_stated', 'asked'} over the held leaf records ``record_refs`` (in the order given, read through the
    custody reader ``records``): ``stated`` adds up what each record states, ``newly_stated`` counts each field once, at the
    first record of its kind and sub-key that states it, ``asked`` is the number of fields the entries asked: the fields
    of each entry held, by kind and sub-key, each once (the same for every record of one kind and sub-key). A field
    belongs to its entry, so the records of two kinds of one text, and of two sub-keys of one kind, are counted apart
    and newly_stated never exceeds asked. The field rule is ``stated_fields``."""
    seen, stated, asked = set(), 0, {}
    for ref in record_refs:
        record = json.loads(records.get_artifact(ref))
        entry = (record['kind'], row_key(record['kind'], record['fields']))
        now = stated_fields(record)
        stated += len(now)
        seen.update((entry, name) for name in now)
        asked[entry] = max(asked.get(entry, 0), len(asked_fields(record)))
    return {'stated': stated, 'newly_stated': len(seen), 'asked': sum(asked.values())}


def newly_stated_share(counts):
    """The share of the asked fields the held records newly state (``field_counts``); 0 when nothing was asked. Never
    bounded, clamped or rescaled."""
    return counts['newly_stated'] / counts['asked'] if counts['asked'] else 0.0


def extraction_state(records, outcomes, window_start=None):
    """Where the extraction stands, from the units' ``outcomes`` (read through the custody reader ``records``): the held leaf
    records (``held_record_refs``, a ref held twice is one record), the records that stand (``record_refs``: one per
    expectation ref, ``one_record_per_window``; a re-extraction supersedes, it is not merged), the ``counts`` of the fields of
    every held record (``field_counts``), and what the standing records already state and leave unstated (the fields shown to
    the model so a further extraction is not a blind repeat). With ``window_start`` only the standing records of the window
    that starts there are shown."""
    order = [ref for unit in outcomes for ref in unit['outcome']['record_refs']]   # one record per entry of each kind named; a window with no kind holds none
    held_refs = list(dict.fromkeys(order))   # content-addressed: the same answer holds the same record
    held = {ref: json.loads(records.get_artifact(ref)) for ref in held_refs}
    standing = one_record_per_window([(ref, held[ref]) for ref in order])
    shown = [held[ref] for ref in standing if window_start is None or held[ref]['span_start'] == window_start]
    already = sorted({name for record in shown for name in stated_fields(record)})
    not_yet = sorted({name for record in shown for name in asked_fields(record)} - set(already))
    return {'held_record_refs': held_refs, 'record_refs': standing, 'counts': field_counts(records, held_refs),
            'named_kinds': [name for unit in outcomes for name in unit['outcome']['kinds']],
            'already_stated_fields': already, 'not_yet_stated_fields': not_yet}
