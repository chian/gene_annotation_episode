"""``python -m genome_report build --workspace W --journal J --run-id R --out report.pdf``
writes the report of a closed run. With ``--copy FOLDER`` it writes the report of the run as it stands, closed or not:
the run's files are copied into the folder and the report is made from the copy. ``render --data report_data.json
--out report.pdf`` draws the report from saved report data; ``--pages`` names the pages to draw."""
import argparse
import json
from pathlib import Path

from .build import PAGES, build_report, build_report_as_it_stands, render

parser = argparse.ArgumentParser(prog='python -m genome_report')
commands = parser.add_subparsers(dest='command', required=True)
build = commands.add_parser('build', help='The report of a run, from its workspace and journal.')
build.add_argument('--workspace', required=True)
build.add_argument('--journal', required=True)
build.add_argument('--run-id', required=True)
build.add_argument('--out', required=True)
build.add_argument('--copy', help='A folder to copy the run\'s files into; the report is then of the run as it '
                                  'stands, closed or not.')
drawn = commands.add_parser('render', help='The report, drawn from saved report data.')
drawn.add_argument('--data', required=True)
drawn.add_argument('--out', required=True)
drawn.add_argument('--pages', default=','.join(PAGES))
arguments = parser.parse_args()
if arguments.command == 'render':
    render(json.loads(Path(arguments.data).read_text()), arguments.out, arguments.pages.split(','))
elif arguments.copy:
    build_report_as_it_stands(arguments.workspace, arguments.journal, arguments.run_id, arguments.copy, arguments.out)
else:
    build_report(arguments.workspace, arguments.journal, arguments.run_id, arguments.out)
