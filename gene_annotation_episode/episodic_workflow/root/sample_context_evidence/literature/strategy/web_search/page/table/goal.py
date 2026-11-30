"""What this episode is for: naming the kinds of statement about a genome one table region of a source makes for the
commissioned organism and the extraction of each kind's form from it."""

BINDING_PATH = 'sample_context_evidence/literature/strategy/web_search/page/table'
GOAL = ('Name every kind of statement about a genome that one byte window of a source that holds a table makes for the '
        'commissioned organism, or none, and fill the form of each kind named from the window. Extract exactly what the form '
        'asks and nothing else; a field the window does not state stays unavailable.')
UNIT = 'one extraction of the window: the kinds named, and the form of each one filled'
RESULT = ('the held extraction record of each kind named (none when the window states no listed kind), and the share of '
          'the asked fields newly stated')
