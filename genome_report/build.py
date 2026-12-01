"""The report of a run. ``build_report`` takes a closed run's final files and writes the PDF;
``build_report_as_it_stands`` does it for any run, closed or not, from a copy of its files; ``render`` writes the PDF
from the report's data (``collect``), page by page in the order of ``PAGES``."""
from __future__ import annotations

import importlib

from . import layout
from .collect import collect

PAGES = ('cover', 'genome_map', 'organism', 'feature_table', 'features', 'limits', 'provenance')


def render(data, out, pages=PAGES):
    sheet = layout.canvas(out, 'Genome annotation report ' + data['run']['run_id'])
    for name in pages:
        importlib.import_module('.pages.' + name, __package__).draw(sheet, data)
    sheet.save()


def build_report(workspace, journal, run_id, out):
    """Write the report of the closed run ``run_id`` to ``out``. ``workspace`` is the run's workspace folder (its
    ``state.sqlite3`` and ``artifacts``), ``journal`` its journal file. Both are only read."""
    render(collect(workspace, journal, run_id), out)


def build_report_as_it_stands(workspace, journal, run_id, copy, out):
    """Write the report of the run ``run_id`` as it stands, closed or not, to ``out``. The run's files are copied
    into the folder ``copy`` without being opened, and the report is made from the copy (``as_it_stands``)."""
    from .as_it_stands import collect_as_it_stands, snapshot
    render(collect_as_it_stands(*snapshot(workspace, journal, copy), run_id), out)
