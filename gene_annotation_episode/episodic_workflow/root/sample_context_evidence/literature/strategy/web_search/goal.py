"""What this episode is for: the assessment of which returned papers merit examination for what they state about the
genome of the commissioned organism. The planning question is ``PLANNING_QUESTION``; ``task.py`` and
``messages/internal_summary.py`` show it to the model."""

BINDING_PATH = 'sample_context_evidence/literature/strategy/web_search'
GOAL = ('Investigate which returned papers merit examination for what they state about the genome of the commissioned '
        'organism. Search results are '
        'source-discovery information: you receive one query, its provider search is run for you and Jev measures every '
        'hit once. You pick one unprocessed hit; its paper is obtained and examined as a page. You read nothing and '
        'extract nothing yourself.\n'
        'This is an iterative scientific investigation in the shared Episode loop. Earlier outcomes and admitted '
        'child forms inform later choices. Nothing here is assessed by a reasoning commit: what the leaves below '
        'extract is put on the expectation sheet automatically. A numerical controller with no cost decides '
        'continuation: once enough units '
        'have been taken (a tunable setting) it '
        'fits the yield of the units and stops after a set number of units in a row whose expected next credit is at '
        'most its '
        'adaptive threshold, not when the search results run out.')
UNIT = ('one unit for the assigned search results: the provider search of the query, the measurement of the hits, the '
        'pick of one hit, or the examination of its paper as a page')
RESULT = ('the finding of the expectation sheet of the commissioned organism after the pages of this search (one '
          'controlled record per row: its kind, its value, its counts and the expectation itself), with the persisted '
          'row states and the examined articles the parent selects')
PLANNING_QUESTION = ('Which unprocessed hit should be examined next, using the Jev measurements and the measured '
                     'results of the pages already examined? Preserve the original objective.')
