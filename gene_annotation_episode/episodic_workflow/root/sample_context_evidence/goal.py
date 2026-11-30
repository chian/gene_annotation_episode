"""What this episode is for: the organism information head. It is commissioned on ONE candidate organism (an NCBI taxon
id) and holds what published papers state about that organism's genome as the rows of the expectation sheet
(``organism_expectation_sheet``). One iteration improves the sheet by one commission of the literature child on the
kinds of expectation chosen for it."""

BINDING_PATH = 'sample_context_evidence'
GOAL = ('Hold the expectations that published papers state about the genome of the commissioned organism (its length, '
        'its base composition, the kind of genome, the number of its genes, the counts and lengths of its feature '
        'types, its special features, its genetic code, the sequence identity within its taxon) as the rows of the '
        'expectation sheet of that organism.')
UNIT = 'one commission of the literature child with the kinds of expectation it looks for'
RESULT = ('the finding of the expectation sheet of the commissioned organism (one controlled record per row: its kind, '
          'its value, its counts and the expectation itself), with the persisted row states the parent selects')
