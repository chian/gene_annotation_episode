"""What this episode is for: the investigation of which search approach finds papers that state the focus kinds about
the genome of the commissioned organism. The planning question is ``PLANNING_QUESTION``; ``task.py`` and
``messages/internal_summary.py`` show it to the model."""

BINDING_PATH = 'sample_context_evidence/literature/strategy'
GOAL = ('Investigate which search approach is productive. Keep the information objective and evidence context '
        'separate from a literal provider query. Revise terms in light of what the earlier searches returned.\n'
        'This is an iterative scientific investigation in the shared Episode loop. Earlier outcomes and admitted '
        'child forms inform later choices. You write queries and hand the search child one at a time; you do not run '
        'them or read any paper: the search child runs them. Nothing here is assessed by a reasoning commit: what the '
        'leaves below extract is put on the expectation sheet automatically. Negative findings can advance the '
        'investigation. A '
        'verified_source_leads commission has no cost: once enough units have been attempted and observed (a tunable '
        'setting), a unit is flat when '
        'the upper bound of its expected next marginal credit is at or below the adaptive threshold (the larger of one '
        'result and 0.1 x the median of recent productive credits), and the work stops after a set number of flat '
        'units in a row.')
UNIT = ('one model-selected unit for the assigned search strategy: the writing of a query or one commission of the '
        'search child with a written query')
RESULT = ('the finding of the expectation sheet of the commissioned organism after the searches of this strategy (one '
          'controlled record per row: its kind, its value, its counts and the expectation itself), with the persisted '
          'row states and the examined articles the parent selects')
PLANNING_QUESTION = ('Which query should be proposed next, using the actual findings the earlier searches returned? '
                     'Revise the approach from outcomes while preserving the original objective.')
