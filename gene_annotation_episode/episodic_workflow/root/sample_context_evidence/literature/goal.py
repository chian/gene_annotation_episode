"""What this episode is for: the investigation of which published papers state the focus kinds about the genome of
the commissioned organism. ``messages/internal_summary.py`` shows it to the model."""

BINDING_PATH = 'sample_context_evidence/literature'
GOAL = ('Investigate which published papers state something about the genome of the commissioned organism, of the '
        'kinds this commission looks for. You run no search, obtain no '
        'paper and read no paper yourself; you assign the strategy investigation, which writes the searches and has '
        'them run.\n'
        'This is an iterative scientific investigation in the shared Episode loop. Earlier outcomes and admitted '
        'child forms inform later choices; no child order, reading quota or complete-document requirement is '
        'prescribed. Negative findings and qualifications can advance the investigation. Nothing here is assessed by '
        'a reasoning commit: what the leaves below extract is put on the expectation sheet automatically. Navigation '
        'and repeated reading '
        'earn no scientific credit by themselves. A numerical accumulation controller (adaptive gamma, no input list) '
        'decides continuation at no cost: once enough units have been attempted and observed (a tunable setting) it '
        'fits a yield model, a unit is flat '
        "when the upper bound of the expected next marginal credit is at or below gamma (the larger of one result's "
        'resolution and 0.1 x the median of the recent productive credits), and it stops after a set number of flat '
        'units in a row.')
UNIT = ('one model-selected unit for the assigned published-information question: a read of a held record or one '
        'commission of the search-strategy investigation')
RESULT = ('the finding of the expectation sheet of the commissioned organism after the strategies of this '
          'investigation (one controlled record per row: its kind, its value, its counts and the expectation itself), '
          'with the persisted row states the parent selects')
