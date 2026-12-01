"""The report's data of a run as it stands, closed or not, from a copy of its files.

``snapshot(workspace, journal, into)`` copies the run's journal, its Store and its artifacts without opening them, so a
run that is still being written is not touched. ``collect_as_it_stands(workspace, journal, run_id)`` reads such a copy.
A closed run's data is that of ``collect``. A run that has not closed has no return of the root, so it is worked out
as the runner would at a close after the root's last recorded unit: the root's own ``internal_summary`` over its
recorded outcomes and the records it holds by its recorded receipts, then its own ``final_to_parent``, admitted by its
return form. What a unit still running has made is not part of that return. Opening the Store writes to its file,
which is why this reads a copy only."""
from __future__ import annotations

import json
import shutil
import sqlite3
from contextlib import closing
from pathlib import Path
from types import SimpleNamespace

from episode_runtime.recording import CustodyError
from episode_runtime.store_scope import RecordReader
from episode_runtime.work_tables import WorkRows

from gene_annotation_episode.episodic_workflow.root.messages.final_to_parent import RETURN_FORM, final_to_parent
from gene_annotation_episode.episodic_workflow.root.messages.internal_summary import internal_summary
from gene_annotation_episode.episodic_workflow.root.messages.read_from_parent import read_from_parent
from gene_annotation_episode.state import Store
from .collect import assemble, read_only, read_run

NOT_CLOSED = 'not_closed'
# An SQLite file and the files SQLite keeps beside it.
BESIDE = ('', '-wal', '-shm', '-journal')


def _stamp(file):
    try:
        found = file.stat()
    except FileNotFoundError:
        return None
    return found.st_mtime_ns, found.st_size


def _copy_database(source, target):
    """Copy an SQLite file and the files beside it without opening it; copy again when it was written meanwhile."""
    pairs = [(Path(str(source) + suffix), Path(str(target) + suffix)) for suffix in BESIDE]
    while True:
        before = [_stamp(file) for file, _ in pairs]
        for file, copy in pairs:
            copy.unlink(missing_ok=True)
            try:
                shutil.copyfile(file, copy)
            except FileNotFoundError:
                pass
        if [_stamp(file) for file, _ in pairs] == before:
            break
    with closing(sqlite3.connect(target)) as copied:
        (verdict,) = copied.execute('PRAGMA integrity_check').fetchone()
    if verdict != 'ok':
        raise ValueError('genome_report_copy_not_sound:' + str(target))


def snapshot(workspace, journal, into):
    """Copy the run's files into the folder ``into``; gives the copy's ``(workspace, journal)``. The journal is copied
    first, so the copied Store holds every record the copied journal names. An artifact is named by its content, so
    one already copied is not copied again."""
    workspace, copy = Path(workspace), Path(into) / 'workspace'
    (copy / 'artifacts').mkdir(parents=True, exist_ok=True)
    _copy_database(journal, Path(into) / 'journal.sqlite3')
    _copy_database(workspace / 'state.sqlite3', copy / 'state.sqlite3')
    for file in sorted((workspace / 'artifacts').glob('*/*')):
        copied = copy / 'artifacts' / file.parent.name / file.name
        if _stamp(copied) is None or copied.stat().st_size != file.stat().st_size:
            copied.parent.mkdir(exist_ok=True)
            shutil.copyfile(file, copied)
    return copy, Path(into) / 'journal.sqlite3'


class _Held:
    """The records the root holds by its recorded receipts, as the runner's record reader asks its custody."""

    def __init__(self, refs):
        self._refs = dict.fromkeys(refs)

    def holds(self, ref):
        return ref in self._refs

    def refs(self):
        return tuple(self._refs)

    def require_readable(self, ref):
        if ref not in self._refs:
            raise CustodyError('record_not_held:' + str(ref))


def _root_return(workspace, journal, run_id, units):
    """The root's return at a close after its last recorded unit, and the root as a closed episode of the journal."""
    with closing(read_only(journal)) as record:
        (entry,) = record.execute('SELECT entry FROM runs WHERE run_id=?', (run_id,)).fetchone()
        holder, binding_path = record.execute('SELECT path, binding_path FROM episodes WHERE run_id=? ORDER BY rowid '
                                              'LIMIT 1', (run_id,)).fetchone()
        held = [ref for (ref,) in record.execute('SELECT record_ref FROM receipts WHERE run_id=? AND holder=? '
                                                 'ORDER BY rowid', (run_id, holder))]
        (step,) = record.execute('SELECT controller_step FROM units WHERE run_id=? AND path=? ORDER BY unit_index '
                                 'DESC LIMIT 1', (run_id, holder)).fetchone()
    given, path, credit = json.loads(entry)['entry_input'], json.loads(holder), json.loads(step)['credit']
    outcomes = tuple(unit['outcome'] for unit in units if unit['path'] == path)
    store = Store(workspace)
    view = SimpleNamespace(outcomes=outcomes, records=RecordReader(store, _Held(held), WorkRows(store)),
                           parent_input=read_from_parent(given['assignment'], given['message']))
    result = final_to_parent(internal_summary(view),
                             {'ended_by': NOT_CLOSED, 'units_consumed': len(outcomes), 'credit': credit},
                             given['selection'])
    RETURN_FORM.admit(result, 'result')
    return result, {'path': path, 'binding_path': binding_path,
                    'completion': {'ended_by': NOT_CLOSED, 'units': len(outcomes), 'credit': credit}}


def collect_as_it_stands(workspace, journal, run_id):
    """The report's data of the run ``run_id`` from a copy of its files (``snapshot``)."""
    run = read_run(workspace, journal, run_id)
    if run['result'] is None:
        run['result'], root = _root_return(workspace, journal, run_id, run['units'])
        run['episodes'].insert(0, root)
    return assemble(**run)
