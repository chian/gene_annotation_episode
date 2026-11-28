"""What the parent gives: the commission of one BV-BRC alignment, controlled values and record references only. This is the
only place the assignment is read. A wrong commission raises and the run fails; nothing repairs it.

``query_refs``: exactly one protein subject record of the parent's scope (the target), and ``input_refs``: the records its
sequence is read from, both passed in custody. ``search_ref``: exactly one record, the held graded BV-BRC search whose
distinct sequences are all aligned (with the records it names, in ``input_refs``); ``resource_id``: the bound BV-BRC resource; ``until`` and the three credit units and, on a resuming commission, the
handoff, status and closure records passed back with ``known_ended`` (the shared ``bvbrc_job_child.read_common``)."""
from method_loop import ChoiceField, Field, RecordForm

from gene_annotation_episode.episodic_workflow.episode_support.tools.similarity_search.sequence_homology_evidence.bvbrc_job_child import (
    COMMON_ASSIGNMENT, read_common)
ORGANISM_FORM = RecordForm({
    'taxon_id': Field('integer', 'The candidate taxon (NCBI taxonomy id)'),
    'name': Field('text', 'The taxonomy\'s own name of the taxon'),
    'rank_code': Field('text', 'The rank code of the taxon'),
    'score': Field('number', 'The candidate\'s score'),
    'role': ChoiceField('text', 'The leading candidate', ('leader',)),
})
ASSIGNMENT_FORM = RecordForm({
    'query_refs': Field('record_refs', 'The target: exactly one protein subject record of the parent\'s scope, passed in '
                                       'custody'),
    'input_refs': Field('record_refs', 'The records the target\'s sequence and the search are read from, passed in custody'),
    'search_refs': Field('record_refs', 'The held graded BV-BRC database search whose distinct sequences are all aligned: '
                                        'exactly one source record, passed in custody'),
    'resource_id': Field('text', 'The bound BV-BRC resource of the job service the alignment is launched on'),
    **COMMON_ASSIGNMENT,
    'scope': Field('record', 'The parent\'s scope: what the annotations are settled over after the graded result'),
    'organism': Field('record', 'The leading candidate organism the parent holds, told to the claim tool',
                      form=ORGANISM_FORM, required=False),
})


def read_from_parent(assignment, message):
    (query,) = assignment['query_refs']
    (search,) = assignment['search_refs']
    common = read_common(assignment, 'bvbrc_msa')
    fields = {'resource_id': assignment['resource_id']}
    return {'fields': fields, 'query_ref': query, 'search_ref': search, **common,
            'scope': assignment['scope'], 'organism': assignment.get('organism')}
