"""The grading of a multiple sequence alignment of the target with reference sequences (``msa_alignment_sheet``).

The aligned FASTA is read by the existing ``phylogeny_formats.parse_aligned_fasta`` (first whitespace token is the row's
name). Each row, with its gaps removed, must be the sequence that was given for it (``alignment_row_differs_from_input``
otherwise), the alignment must be rectangular and hold every given sequence once. Per reference sequence: the alignment
columns where both it and the target have a residue (``paired_columns``), how many of those are identical
(``identical_columns``; case-insensitive) and its value: ``identical_columns`` divided by the target's length (0 to 1).
The alignment's own facts: ``sequences``, ``columns`` and the target's row.

The CONSERVED-SITE GRADING (``conserved_sites``, the owner's rule of 2026-11-21, from the alignment already read, no new job)
is the section the head's credit reads. The groups are the alignment's candidate groups (the reference sequences of each
product candidate; the target is in no group). A group conserves its most frequent residue at an alignment column when the
column's information content, counting the group's n non-gap residues, ``log2(20) - H - e(n)`` (H the Shannon entropy in bits of
the residues present, ``e(n) = (20 - 1) / (2 ln 2 n)`` the small-sample correction, Schneider 1986), is at least
``MINIMUM_INFORMATION_BITS``: that residue is a conserved site of the group. A distinguishing site is a conserved site of a group whose residue differs from the residue another group
conserves at the same column; each pair of groups at a column is recorded once (``pairs``) and each group's site once
(``sites``, with the groups it differs from). Every column maps to the target's residue position through the target's row; a
column where the target has a gap maps to no position and is recorded as ``target_gap`` (it is neither matched nor
mismatched). A site is identified by (target position, the group's conserved residue, the group's candidate), never by column
or job. Per candidate group: ``matched_sites`` are its distinguishing sites where the target carries the group's residue,
``mismatched_sites`` those where the target carries another residue. ``shown_stretches``: per candidate, its STRETCHES on the
target (``matched_stretches``): a run of its matched sites on target positions in which consecutive sites are at most
``STRETCH_GAP`` positions apart, spanning its first to its last site position (inclusive).
Nothing here reads a file or a service."""
import hashlib
from math import log, log2

from gene_annotation_episode.episodic_workflow.episode_support.readers.phylogeny.phylogeny_formats import (
    parse_aligned_fasta)

SCHEMA = 'msa_alignment_sheet'
# a group conserves its most frequent residue at a column when the column's corrected information content is at least this many bits
MINIMUM_INFORMATION_BITS = 2.5
ALPHABET_SIZE = 20
# consecutive matched sites at most this many target positions apart are one stretch
STRETCH_GAP = 5


def information_bits(counts):
    """The corrected information content in bits of a column whose residues have the counts ``counts``
    (``{residue: count}``, gaps not counted): ``log2(20) - H - e(n)``."""
    total = sum(counts.values())
    entropy = -sum(count / total * log2(count / total) for count in counts.values())
    return log2(ALPHABET_SIZE) - entropy - (ALPHABET_SIZE - 1) / (2 * log(2) * total)


def group_can_conserve(size):
    """Whether a group of ``size`` sequences can conserve any column: the information content of ``size`` identical residues
    reaches ``MINIMUM_INFORMATION_BITS``."""
    return information_bits({'-': size}) >= MINIMUM_INFORMATION_BITS


def conserved_sites(rows, groups, target_name):
    """The conserved-site grading of an alignment: ``rows`` is ``{row name: aligned sequence}``, ``groups`` is
    ``{candidate: [row names of its reference sequences]}``. Returns the section described at the top of this module:
    ``minimum_information_bits``, ``groups`` (each candidate with its ``size`` and ``conserved_count``), ``sites`` (each distinguishing site of a group: ``column``
    (1-based), ``target_position`` (1-based, ``None`` at a target gap), ``target_gap``, ``target_residue``, ``candidate``,
    ``residue``, ``differs_from`` (the other candidates conserving another residue there), ``matched``), ``pairs`` (each
    pair of groups that conserve different residues at a column, once), ``candidates`` (each candidate's
    ``matched_sites`` and ``mismatched_sites``) and ``shown_stretches`` (per candidate with a matched site at a target
    position, its stretches, each with its ``first_position``, ``last_position`` and the count of its ``sites``)."""
    target = rows[target_name]
    positions, position = [], 0
    for residue in target:
        if residue != '-':
            position += 1
        positions.append(None if residue == '-' else position)
    conserved = {}
    for candidate, names in groups.items():
        for column in range(len(target)):
            counts = {}
            for name in names:
                residue = rows[name][column].upper()
                if residue != '-':
                    counts[residue] = counts.get(residue, 0) + 1
            if counts and information_bits(counts) >= MINIMUM_INFORMATION_BITS:
                conserved[candidate, column] = max(counts, key=counts.get)
    sites, pairs = [], []
    for (candidate, column), residue in conserved.items():
        others = [other for other in groups if other != candidate and (other, column) in conserved
                  and conserved[other, column] != residue]
        if others:
            carried = target[column].upper()
            sites.append({'column': column + 1, 'target_position': positions[column], 'target_gap': carried == '-',
                          'target_residue': None if carried == '-' else carried, 'candidate': candidate,
                          'residue': residue, 'differs_from': others, 'matched': None if carried == '-' else carried == residue})
    order = list(groups)
    for column in range(len(target)):
        for first in order:
            for second in order[order.index(first) + 1:]:
                if (first, column) in conserved and (second, column) in conserved and conserved[first, column] != conserved[second, column]:
                    pairs.append({'column': column + 1, 'target_position': positions[column],
                                  'first': {'candidate': first, 'residue': conserved[first, column]},
                                  'second': {'candidate': second, 'residue': conserved[second, column]}})
    sites.sort(key=lambda site: (site['column'], order.index(site['candidate'])))
    return {'minimum_information_bits': MINIMUM_INFORMATION_BITS,
            'groups': [{'candidate': candidate, 'size': len(names),
                        'conserved_count': sum(1 for key in conserved if key[0] == candidate)}
                       for candidate, names in groups.items()],
            'sites': sites, 'pairs': pairs,
            'candidates': [{'candidate': candidate,
                            'matched_sites': sum(1 for site in sites if site['candidate'] == candidate and site['matched']),
                            'mismatched_sites': sum(1 for site in sites if site['candidate'] == candidate
                                                    and site['matched'] is False)}
                           for candidate in groups],
            'shown_stretches': [{'candidate': candidate, 'stretches': stretches}
                                for candidate, stretches in sorted(matched_stretches(sites).items())]}


def matched_stretches(sites, columns=None):
    """Per candidate, the stretches of the target of the matched sites of ``sites`` (the section's ``sites``; a site with a
    target position), on one of ``columns`` when given: ``{candidate: [{'first_position', 'last_position', 'sites'}]}``. A
    stretch is a run of the candidate's matched sites on target positions in which consecutive sites are at most
    ``STRETCH_GAP`` positions apart; it spans its first to its last site position, inclusive."""
    found = {}
    for site in sorted((site for site in sites if site['matched'] and site['target_position'] is not None
                        and (columns is None or site['column'] in columns)), key=lambda site: site['target_position']):
        stretches, position = found.setdefault(site['candidate'], []), site['target_position']
        if stretches and position - stretches[-1]['last_position'] <= STRETCH_GAP:
            stretches[-1]['last_position'] = position
            stretches[-1]['sites'] += 1
        else:
            stretches.append({'first_position': position, 'last_position': position, 'sites': 1})
    return found


def grade_alignment(aligned, *, given, target_name, aligner, alphabet, source_ref):
    """The sheet of the aligned FASTA ``aligned`` (bytes). ``given`` is the plan's rows: the target's own
    ``{'name': target_name, 'sequence'}`` and the references ``{'name', 'candidate', 'accession', 'md5'}`` (a reference
    row, gaps removed, must have the MD5 of its hit's protein sequence, BV-BRC's ``aa_sequence_md5``) or with a
    ``sequence`` the row must equal."""
    parsed = parse_aligned_fasta(aligned, artifact={'raw_artifact_ref': source_ref, 'source_ref': source_ref,
                                                    'sha256': hashlib.sha256(aligned).hexdigest()},
                                 id_rule='first_whitespace_token')
    if parsed['status'] != 'ok':
        raise ValueError('alignment_unreadable:' + ','.join(item['code'] for item in parsed['diagnostics']))
    rows = {row['member_label']: row['sequence'] for row in parsed['value']['rows']}
    if len(rows) != len(parsed['value']['rows']) or set(rows) != {item['name'] for item in given}:
        raise ValueError('alignment_rows_differ_from_the_sequences_given')
    columns = parsed['value']['observed_column_count']
    for item in given:
        ungapped = rows[item['name']].replace('-', '').upper()
        if 'sequence' in item:
            if ungapped != item['sequence'].upper():
                raise ValueError('alignment_row_differs_from_input:' + item['name'])
        elif hashlib.md5(ungapped.encode('ascii')).hexdigest() != item['md5']:
            raise ValueError('alignment_row_differs_from_the_hit_md5:' + item['name'])
        item.setdefault('length', len(ungapped))
    target = rows[target_name]
    length = len(target.replace('-', ''))
    references = []
    for item in given:
        if item['name'] == target_name:
            continue
        row = rows[item['name']]
        paired = [(a, b) for a, b in zip(target, row) if a != '-' and b != '-']
        identical = sum(1 for a, b in paired if a.upper() == b.upper())
        references.append({'name': item['name'], 'candidate': item['candidate'], 'accession': item['accession'],
                           'aa_sequence_md5': item['md5'], 'length': item['length'],
                           'paired_columns': len(paired), 'identical_columns': identical, 'value': identical / length})
    groups = {}
    for item in given:
        if item['name'] != target_name:
            groups.setdefault(item['candidate'], []).append(item['name'])
    return {'sheet': {'schema': SCHEMA, 'aligner': aligner, 'alphabet': alphabet,
                      'alignment': {'sequences': len(rows), 'columns': columns, 'target_row': [item['name'] for item in
                                    given].index(target_name), 'target_name': target_name, 'target_length': length},
                      'references': references,
                      'conserved_sites': conserved_sites(rows, groups, target_name)}}


__all__ = ['MINIMUM_INFORMATION_BITS', 'SCHEMA', 'STRETCH_GAP', 'conserved_sites', 'grade_alignment', 'group_can_conserve',
           'information_bits', 'matched_stretches']
