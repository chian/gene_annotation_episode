"""What this episode is for (nano-graphrag's page): the organism information page of ONE paper that a search handed it for
the commissioned organism. Jev has assessed every table region and prose chunk of the paper against the kinds of statement
about that organism's genome (automatic, first); the page chooses which one leaf child reads next. The page does not read
the text and does not extract. A leaf extracts its item; the update of the expectation sheet from what the leaves returned
is automatic (``task.py``)."""

BINDING_PATH = 'sample_context_evidence/literature/strategy/web_search/page'
GOAL = ("Choose, from Jev's assessment of the paper's table regions and prose chunks against the kinds of statement about "
        "the commissioned organism's genome, which one candidate a leaf child reads next: one table region, one prose "
        'chunk, or the remaining prose in order. Whether the paper states anything about that genome is what the leaves '
        "find out; the page does not read or extract. A candidate handed to a leaf is done. The commissioned task's own "
        'yield settings guide continuation.')
UNIT = ('one automatic step on the assigned paper (Jev\'s assessment of its candidates; the update of the expectation '
        'sheet from the leaf records returned), or one model-selected leaf child on one candidate of the paper')
RESULT = ("the finding of the expectation sheet of the commissioned organism after the paper (one controlled record per "
          'row: its kind, its value, its counts and the expectation itself), with the persisted row states the parent '
          'selects')
PLANNING_QUESTION = ('Which one unconsumed candidate of the paper should a leaf child read next, given Jev\'s '
                     "assessment against the kinds of statement about the organism's genome and what the leaves returned?")
