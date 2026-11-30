# The forecast yield controller (the fourth controller)

## The owner's words (verbatim; they govern)

- "Refusing a test that can't differentiate is kind of like saying you can estimate how much potential credit can be earned ... humans act based on an expected outcome and just like our job launcher has an expected outcome in terms of how long it will take, maybe these should have to have an expected outcome worked out to launch ... if the model knew it wouldn't gain much, i.e., it had a better yield estimator, then it would not do these things or the yield estimator woudl cut it off"
- "So our current accumulation estimator is a shape that assumes we don't know what credit we will get. but in the case of repeat tests we do kind of have a strong prior. And like the time estimator, we can keep a ledger to learn to have an even stronger prior ... If only there was a generalized yield estimator that could plug in that prior"
- "this way, you can't have the model estimate anything really. it's still a mathematical formula, yes?" (the lead answered yes: the forecast is a formula, not the model's)
- "so this then is a 4th type of yield estimator yes? and I would like to make it generalizable to other episode structures, which means it needs some kind of generalized parameter set that can be plugged in and work with any other credit formulas"
- On a deliberate UNBOUNDED: "UNBOUNDED filled in everywhere is bad; UNBOUNDED where truly unbounded is right"

## What was built

`yield_control.ForecastYieldController`, a peer of the accumulation, bounded-quality and completion controllers. The credit
formula enters only through `credit.max_potential` (the most the credit can rise if an action is the next unit, a number or
`UNBOUNDED`). Nothing else of the credit is known to it, and the model estimates nothing.

### Formula (for an offered action of kind `k` = `<binding path>:<action type>`, e.g. `sequence_homology_evidence:bvbrc_msa`)

- Bounded, max potential `c`: forecast = `m x c`, `m` the learned share of its max potential that units of `k` earned
  (`obtained / max_potential`). The owner (2026-11-21): "count this current history always more. the ledger should count for
  equal weight with current history": the ledger's history of `k` as a whole (rows weighted by age if old rows are
  forgotten) and this episode's own units of `k` as a whole each weigh one half: `m` = the mean of the ledger's mean share
  and this episode's mean share; with only one of them, that one; with neither, 1/2. Max potential 0 forecasts 0. A unit that
  lost credit raises (`forecast_cannot_learn_a_negative_rise`): a share of a max potential cannot be negative.
- Same definition only, per action (2026-11-21): the ledger's shares of `k` are only the rows recorded under `k`'s own
  definition of credit and max potential: the credit's definition and the max potential version of `k`'s action type alone (parameter
  `definition`, below). A share learned under another credit or another max potential of that action is on another scale and is not
  used; rows that record no definition (all rows written before this rule) are not used. With no comparable row the ledger
  has no half, so the share is this episode's own (or 1/2 with no own unit either), exactly as for a kind with no history.
  Changing one action's max potential changes only that action's version, so it discards only that action's shares. Seconds are
  not credit: the ledger's measured seconds of `k` (unit seconds and decision seconds, which set expected seconds) are every
  resolved row of `k` whatever its definition (dropped past the forgetting window like every row when `forget_old_rows`),
  and so are the job durations (`job_seconds`, the service jobs' own ledger rows). Found in real runs:
  `runs/a101_goal3_ws_cspa/model_calls_resume` call-00001 refused the first alignment (forecast 0.889 = share 0.038 x
  max potential 23.3 < threshold 1.035) because the share came from three `bvbrc_msa` rows of an earlier run whose max potentials (30,
  29.3, 55.4) were of an earlier derivation; and `runs/a101_goal6_ws_cspa/model_calls_cspa` call-00023 refused
  `bvbrc_metacats` (max potential 1.667, forecast 0.833 = 1/2 x max potential, expected seconds 246.07 = this run's median unit,
  threshold 1.6) because one version for all actions (bumped to v2 for `all_vs_all` only) had discarded its two ledger rows
  (share 0.9 each) and with them its measured seconds (151.2 and 165.8 s). Recomputed under the per-action rule (direct
  check, not a real run): share 0.9, forecast 1.5, expected seconds 158.5, threshold 1.03, worth it.
- Recency within this episode's own units (owner, 2026-11-21: "the yield estimator must learn just like the accumulation
  estimator from past experience after the first round. So after nothing new is added a second time, the yield estimator
  should be very low for that"; "why you can't just threshold better or have the yield estimator update faster"): this
  episode's own share (bounded) or own mean gain (UNBOUNDED) of `k` is a recency-weighted mean: the latest own unit of
  `k` has weight 1 and each earlier one half the weight of the one after it (half-life: one unit). The ledger's half
  and the equal weighting of ledger and own history are unchanged.
- A pending unit is not an observation (owner, 2026-11-21). A unit whose outcome is pending (its action started work that a
  later unit of the same action finishes: a child that returned parked, its job launched and not extracted) has a rise that
  measures nothing of `k` yet (by design 0: nothing is extracted) and seconds that cover only the launch. It gives `k` no
  share, no gain and no unit seconds, neither in this episode's own history (`pending` of the unit's facts;
  `forecast_actions` skips it) nor in the ledger (its row is resolved with outcome `pending`, which `history` skips for the
  shares and the seconds). The later unit that continues the work (the same action, `until` extracted) is the observation,
  as usual. Its decision seconds and the episode's median unit (the last fallback of expected seconds) still count it. The
  episode says which units are pending through the optional member `credit.py` `outcome_pending(summary, records,
  position)`; there is no default: an episode with a forecast controller and child slots that does not supply it raises
  `forecast_episode_with_children_must_supply_outcome_pending` (one without children has no unit that can be pending). The
  A101 head: a child unit whose child returned `parked` (`bvbrc_blast`, `bvbrc_msa`, `bvbrc_metacats`). Found in a real run:
  `runs/a101_goal7_ws_reca` (journal `journal_reca.sqlite3`): the head commissioned `bvbrc_blast` `until launched`, the child
  launched and returned parked (rise 0), and the controller learned that 0 as `bvbrc_blast`'s own share (recency weighted:
  own share 0 against the ledger's 0.0115), so at `model_calls_reca/call-00004` the row was forecast 1.79 over 348.2 s
  (threshold 2.09), not worth it; the head ran `hmmer_profile_scan` and stopped by its estimator with the search outstanding
  (`outstanding_handoff_count` 1), never extracted, and the ledger row of the launch unit recorded gain 0 for `bvbrc_blast`.
  Recomputed under the rule (direct check, not a real run, `runs/pending_outcome_check_3`): share 0.0115 (the ledger's
  four rows), forecast 3.589, expected seconds 355.4 (the ledger's nine unit seconds, the 47.4 s launch unit left out),
  threshold 2.132, worth it, and the stop decision after the scan does not stop (`bvbrc_blast` still worth it); the
  launch unit's ledger row is resolved `pending`.
- `UNBOUNDED`: forecast = typical gain of `k` by the same rule: the mean of the ledger's mean gain and this episode's mean
  gain, or the one that exists. With no unit of `k` anywhere it is **unknown**, and an unknown forecast never lets the
  episode stop (unknown stays unknown, as in the other controllers).
- Cost = expected seconds. Action type in `job_kinds` whose ledger kind has measured finished jobs: median job
  duration (ledger, `duration_seconds` of the service's own task record) + median seconds the model took to decide (this
  episode's decisions, else the kind's ledger rows). Otherwise the median measured seconds of the units of `k` that are not
  pending (ledger + this episode). With none, the median unit seconds of this episode so far. With none: unknown (counted as 0 in the stop rule).
  A unit's seconds are measured from the previous unit's progress receipt to its own, so the decision time is in it.
- Per-action gate (owner, 2026-11-21: "since the numbers for credit are very similar, you should be able to find one
  threshold to cap wasteful actions reasonably well"; "if you did this right 4-7 is on your thresholding"): after the
  episode's `action` has made a call and its max potential is asked with its arguments, the unit source compares that action's
  forecast row (the same row the model is shown) with its threshold (expected seconds x exchange rate). If it is not
  worth it the response is raised as `Rejected` (no unit, the model decides again) with feedback `{'status': 'invalid',
  'category': 'forecast', 'code': 'action_forecast_not_worth_its_cost', 'detail': {action_type, max_potential, forecast_gain,
  expected_seconds, threshold, choose_from}}` (`choose_from`: the best commission's arguments, when the episode supplies the optional
  `best_arguments`; the row the model is shown carries them as `best_arguments`, and its max potential and forecast are those of exactly that commission). An unknown forecast (no history anywhere for an UNBOUNDED action) is not refused;
  only episodes with a forecast controller are gated. The `action_forecasts` rows the model sees gain `worth`.
  It is a forecast comparison, never a limit on the episode.
- Stop: the episode stops when no offered action's forecast exceeds `expected seconds x exchange_rate` and it holds no
  started work it must finish. Stopping is the controller's alone; no budget of time, tokens or turns exists, the cost is a
  forecast input.
- Started work is finished (owner, 2026-11-21: "the head must finish parked jobs"). Each unit's facts carry the required
  boolean `must_continue`, from the episode's optional member `task.py` `resume_action(summary, records, ctx)` (`None`, or
  `{action_type, arguments, due}`: the unit that resumes work the episode started, e.g. a parked BV-BRC job's commission again
  with `until` extracted, `due` once its expected remaining seconds have passed); while it is true the controller does not
  stop, whatever the forecasts. The unit source (`method_loop/episode_type.py`): while a resume is owed its action type must
  be offered (`episode_resume_not_offered`); once it is due it is the only action offered; it is taken as the unit without
  the model when it is due or when no offered action is worth its cost (where the episode would have stopped); and the gate
  never refuses that resume (only that exact action type and arguments: completing launched work is not optional), while
  its forecast is still recorded in the ledger. Before it is due and while other work is worth its cost, the model chooses
  as usual and the resume is an ordinary gated choice. An episode with a forecast controller and child slots must supply
  `resume_action` (`forecast_episode_with_children_must_supply_resume_action`); one with another controller may not
  (`resume_action_requires_a_forecast_controller`). Found in the real run `runs/a101_goal7_ws_reca`: the head launched a
  `bvbrc_blast` search `until launched`, ran `hmmer_profile_scan` and stopped by its estimator with the search outstanding;
  the job row stayed open. Under the rule (direct check, not a real run, `runs/parked_rule_check_2`): with the controller as
  that run learned (unit 0 not pending), the stop after the scan does not fire (`must_continue` true; it would have without
  the rule), the next decision takes the resume (`bvbrc_blast`, `until extracted`) without the model, and the gate, which
  refuses it as a model choice (forecast 1.794 < threshold 2.089), lets it pass as the owed resume.

### Parameter set (declared in the episode's `yield_bindings` entry, `kind: "forecast"`, no `cutoff`)

| parameter | value (A101 head) | reason |
|---|---|---|
| `exchange_rate` | 0.0005 credit per second (tuned twice on 2026-11-23 from the linked root runs, see the two notes under this table; 0.002 before, for the top-two credit, kept after four real runs on 2026-11-21) | derived from the replay of the stored real runs under the top-two rule (`runs/a101_top_two_check/`; a direct check, not real runs): the first units that earned were an alignment (rise 0.75, max potential 5.83), a clustering (0.62, max potential 0.80) and a MetaCATS (0.75, max potential 0.83). With no ledger history of the new definition the learned share is one half, so the lowest-forecast productive first unit is the clustering: 0.40 over about 150 s = 0.0027 per second. 0.002 is the largest round rate at which it is still worth running; a second alignment after one that earned 0.75 forecasts 0.75 over about 190 s = 0.0039 and runs once more, and after it earns 0 the recency-weighted share gives 0.25 over 190 s = 0.0013, which is refused. The earlier 0.006 was derived under the sum over every pair (definition v6) and would refuse that first clustering. Re-derived from the decision rows of the four real runs under the top-two rule (`runs/top2_a101_ws_cspa`, `top2_a101_ws_reca`, `top2_a102_ws_cspa`, `top2_a102_ws_reca`; forecast gain over expected seconds at each decision). A101: the first-time actions that then earned were taken at 0.0035 (clustering, MetaCATS) to 0.0155 per second; the two refused were a second clustering at 0.0007 and a third alignment at 0.0013; any rate between 0.0013 and 0.0035 gives the same decisions. A102: the lowest forecast taken was a site test at 0.0025 (it earned 0.06); refused were a second site test at 0.0018 and the partner test at 0.0007; any rate between 0.0018 and 0.0025 gives the same decisions. 0.002 lies in both windows; the A102 window is narrow and rests on two runs. The partner test is refused at this rate once the ledger holds one row of it (see `a102_head.md`, "What the runs show") |
| `forget_old_rows` | true | weight ledger rows by the estimate table's `ForgettingPolicy` (dropped after `history_seconds` = 90 days, half every `history_half_life_seconds` = 14 days), so a changed service or code is learned |
| `job_kinds` | none (`{}`) | a job action's cost is its measured unit seconds (launch, monitoring and extraction included); the service's job duration alone undercounted it (about 27 s against 190 s for an MSA unit in C2) |
| `definition` | derived, never declared, per action: `forecast_definitions(A101DifferentialCredit().as_record(), MAX_POTENTIAL_VERSIONS)` = `{action type: 'credit_sha256:<sha256 of the canonical credit definition record>\|max_potential:<that action's version>'}`; `HEAD/credit.py` `MAX_POTENTIAL_VERSIONS` (2026-11-21, the top-two rule): `all_vs_all` `a101_max_potential_v5`, `bvbrc_blast`, `bvbrc_msa`, `bvbrc_metacats` and `hmmer_profile_scan` `a101_max_potential_v2`, `pairwise_blast`, `reason` and `execute_selected_tool` `a101_max_potential_v1`; the shares learned under the sum over every pair (the earlier versions) are not mixed with the new | names the scale each action's shares are on. The credit's meaning is its definition record (already checked against the declaration's `credit_definition`); an action's max potential's meaning is code, so it is a version string per action type, declared beside `max_potential` in `HEAD/credit.py`, that must change whenever that action's max potential derivation changes, and only that action's. The string format is the one rows were written in, so an action's rows match while its max potential is unchanged (`bvbrc_metacats` rows written as `...\|max_potential:a101_max_potential_v1` still match; `all_vs_all` rows written under v1 do not). Rows of other actions written as `...\|max_potential:a101_max_potential_v2` while v2 was one version for all actions (the run `runs/a101_goal6_ws_cspa` and the following one) do not match their action's v1 and give no share; their seconds are used. Required: `ForecastParameters` has no default (`definition` is a mapping action type -> name, or one name for every action of an episode whose max potentials share one version, e.g. the A105 leaves with one action); an offered action the mapping does not name raises `forecast_definition_missing_for_action:<action type>`; `open_yield_controller` raises `forecast_yield_requires_its_definition` without it and `forecast_definition_is_derived_not_declared` if the declared parameters carry one; the ledger raises `forecast_ledger_has_no_definition` if asked or written before the controller defined it |

Exchange rate 0.0015 (2026-11-23; the owner, on the linked root runs: "i think you need to tune a101 properly. root can't
run a101 any differently than it did before"). Found in real runs `root_a101_a105_01` to `_03`
(`runs/root_a101_a105_20261123/`, subject: PopZ with every second position mutated, a subject with weak database hits). In
run 01 the ledger held no `bvbrc_blast` row of the current definition, so the database search was forecast at one half of
its max potential (156 of 312.7), ran, and earned 0.618 in about 348 s: three of the head's four candidate annotations, the
right product among them (credit 0.283 -> 0.904). In runs 02 and 03 the ledger held that row, the search was forecast at
what it had earned (0.618 over 348 s = 0.0018 per second), 0.002 refused it (threshold 0.697), and the head stopped after
the profile scan alone with one candidate of unknown function. The database search is the action that names products; a
first search that then earns is a decision to take, like the first-time actions of the four runs above. The window of
those runs was 0.0013 to 0.0035 (the highest refused: a third alignment at 0.0013); with this decision it is 0.0013 to
0.0018. 0.0015 is the round rate inside it: the search is taken (threshold 0.522 against 0.618), the third alignment at
0.0013 is still refused, and every decision of the four earlier runs is unchanged.

Exchange rate 0.0005 (2026-11-23, later the same day). Found in the real run `root_a101_a105_07`: the head again stopped
after the profile scan alone. Since `352c6568c` a label of ignorance ("hypothetical protein") names no candidate, so on
this subject the database search admits one candidate where it admitted two, and earns 0.271 in about 343 s (run 06):
0.00079 per second, which 0.0015 refuses (threshold 0.5145). The window above no longer exists: its lower end was a
third alignment at 0.0013 per second that should be refused, and this search, the action that names the products, is
worth less per second than that. No single rate takes the one and refuses the other. 0.0005 takes the search with room
(threshold 0.17); it also takes the clustering forecast at 0.0009 and a third alignment at 0.0013, minutes each, which
beside a head that takes hours (a claim check by the literature) is the cheaper mistake. A fixed price of time inside
one head cannot be right for every subject and for whatever else the run has to do; the owner and the root's session are
working on the root handing its price of time down to the head, which is to replace this number.

Declaration to put in the continuation settings of the head (the other agent edits `runs/` settings; this is the exact entry):
`yield_bindings["A101:a101_native_sequence_correspondence"] = {"kind": "forecast", "parameters": {
"exchange_rate": 0.0005, "forget_old_rows": true, "job_kinds": {}}, "credit_definition": A101DifferentialCredit().as_record()}`
(the definition record is `HEAD/credit.py` `A101DifferentialCredit`).

## Wiring (why here)

- The max potentials are computed by the unit source (`method_loop/episode_type.py`, `_SystemSource`), so the source is the one
  place that has both the offered max potentials and the summary. A stop is decided after each unit but the next decision's
  offered actions are not yet asked, so the source computes the max potentials the next decision will offer from the summary after the
  unit (the same functions) and puts them in the unit's controller input (`estimation_context['forecast']`), together with
  the action type, its max potential, the measured unit seconds, the decision seconds, `pending` (the episode's
  `outcome_pending`) and `must_continue` (the episode's `resume_action` is not `None`). The controller input is journaled, so
  resume and replay rebuild the controller exactly; a journal written before `pending` or `must_continue` existed raises
  `forecast_context_requires_exactly` on resume (loud, not repaired). Nothing changes for the three older controllers (the source acts only when
  `view.controller_state` is a `ForecastYieldState`).
- The runner (`episode_runtime/runner.py`) builds a `ForecastLedger` per Episode (`episode_runtime/forecast_ledger.py`),
  hands it to a `ForecastYieldController` once (read: `history`) and gives the source the writing side. The ledger service is
  offered to every run by `run_command._collaborators` but an episode sees it only if it declares it; the head does not.
- Model sees (runner, generic, no `task.py` change): the decision's `ModelRequest.context` gets the key `action_forecasts`, one
  row per offered action: `action_type`, `max_potential` (number or `"unbounded"`), `forecast_gain`, `expected_seconds` (numbers or
  `"unknown"`). Facts only.
- History is recorded in the run journal the first time an action kind is asked about (like a clock point), so a resumed run and every
  replay of a decision sees the history it first saw. This episode's own ledger rows are excluded from it (they enter as observations).

## Ledger rows (estimate table `actions`, existing `expect`/`resolve`)

Kind `<binding path>:<action type>`, key `forecast:<episode id>:<position>`. Before the unit, `expect`: gain band
`{value: forecast, lower: 0, upper: max_potential}` (unbounded: upper = value; an unknown forecast is written as value 0 with
`forecast: null`), `cost` = expected seconds, plus `max_potential`, `forecast`, `expected_seconds`, `seconds_basis`. After the unit, `resolve`:
`gain` = rise, `cost` = `duration_seconds` = the unit's seconds, `decision_seconds`, outcome `finished`, or `pending` when the
unit's outcome is pending (the same facts; `history` skips the row; any other outcome raises `forecast_row_outcome_unknown`).
A unit that fails stays open and is never part of a history. Only the runner writes; no tool or model is handed the table.
Every `expect` also writes `definition`, the definition of the unit's action (`ForecastParameters.definition_of(action type)`,
handed to the `ForecastLedger` by `ForecastYieldController.attach` through `ForecastLedger.define`). `history` returns
`rows` (the shares: `max_potential`, `gain`, `weight`) only of resolved `finished` rows whose `definition` equals the action's, and
`seconds` (`seconds`, `decision_seconds`) of every resolved `finished` row of the kind, whatever its definition. The history stays recorded in the
journal under `forecast_history.<action type>`, so a resumed run sees the history it first saw. A history journaled before
the per-action rule has no `seconds` and raises `forecast_history_journaled_before_per_action_definitions:<action type>` on
resume (loud, not repaired); a unit that was expected and not journaled before a crash is expected again and, if its
definition differs from the row already written, raises `identity_conflict:expectation:...` (loud, not repaired).

## Choices made where the brief left room

- A kind whose history (ledger and this run) always earned nothing forecasts 0 until it earns; with no history anywhere its share is one half.
- Binding path is the runner's (`sequence_homology_evidence`), not an `a101/` prefix.
- The credit's `yield_method` of the head is `forecast`.
- Resolve-after-crash: a unit re-run after its resolve was written but before its journal row would find different seconds and raise `identity_conflict` (loud, not repaired).

## Findings from the direct check (labelled; see the report)

With no history of a kind its share is one half, so a loose max potential dominates: `hmmer_profile_scan`
has max potential 53275 (the profile database size), so its forecast stays in the thousands and the head never stops by the
rule while it is offered; a tighter max potential or the ledger's own history of its fractions is what stops it. This is the
formula working as specified, and it is the max potential's looseness, not the controller, that has to change.

Per-action definitions (2026-11-21, on a copy of the ledger as it was after `runs/a101_goal6_ws_cspa`, not a real run; the figures 2.5 of 23.3 and the window of the exchange rate were computed under the sum over every pair, replaced the same day by the top-two rule, so they no longer hold and the rate is to be re-derived from runs under it): at a
fresh run's first offer of `bvbrc_msa` the ledger's v1 rows (two first alignments that earned 2.5 of 23.3, two repeats that
earned 0) give share 0.054, forecast 1.25 at max potential 23.3, against threshold 193.6 s x 0.0065 = 1.258: the first alignment
is refused by 0.008. The ledger's share mixes first alignments and repeats of one kind; the window of the exchange rate is
that narrow.

## Not exercised

No real run, no model call; the live write of ledger rows through a run (`expect`/`resolve`) was exercised only on a scratch table;
a resumed run on another boot (receipts unavailable) raises; `next_decision` (stepped, no model) does not add `action_forecasts`.
The pending rule and the rule that started work is finished (`resume_action`) ran in no real run (direct checks only). The real ledger's row of the reca launch unit
(`forecast:episode_18d798d0ca56fbbc7daccbf4f42951a3ef438677abddff11daccdafc8bf87165:0`, `bvbrc_blast`) was written before the
rule as `finished` with gain 0 and 47.4 s and is unchanged (the ledger is not rewritten here): until it is resolved
`pending`, later runs read it as a 0 share and a 47.4 s unit of `bvbrc_blast` (on a copy: the ledger's share falls from
0.0115 to about 0.0092 and its median seconds from 355.4 to 348.2 s).

## To be tuned later: how much the prior weighs (owner, 2026-11-21)

The owner's terms: the prior is the ledger; an episode either knows nothing (an empty ledger for the action: half the max potential) or has a prior.
"Wonder if we need to change the learning formula but that's it. It is a tuning of how much to weigh the prior"; "The prior is the ledger. So that
one test is what i mean by the prior. You can assume you know nothing or have a prior"; "Leave it to be tuned later".

What the formula does today: a ledger with any rows of the action's definition is taken at full weight whatever its size; with a result of this
run too, the ledger's mean and the run's recency-weighted mean each weigh one half. What was seen (real runs, `a102_head.md`, "What the runs
show"): after one `partner_contacts` row (0.22 of a max potential of 49, a share of 0.0045) the next run's forecast for that action was 0.327 against
a threshold of 0.934 and it was not run, where with an empty ledger it had been 24.5. The tuning would weigh the ledger by how much it holds, so
that a ledger of one test moves the forecast only part of the way from half the max potential. Not changed; the formula is in `yield_control/`.

## 2026-11-25: situations, and a thin ledger falls back to learning within the run

The owner's words (verbatim; they govern):

- After the first real run of the feature calling head, in which one database search that found nothing made the
  forecast of every other search 0 and ended the episode with seven databases untried, and to a proposal of a fixed
  number of units before a forecast counts: "i don't like this 2 hard fixed limit. It sounds like the problem is the weight
  of the ledger since some runs are one thing and not another it's affecting decision making. like when something is a
  protein, blastp is great, but obviously zero when not. so hmmm... the ledger forecaster needs to be better really."
- To the proposal that each ledger row record the situation it was made in and a forecast be taken from like situations:
  "Yes, that is much better if you can cluster by situation".
- On a forecast when the like history is thin: "history is thin means you don't know a lot. it means you don't rely on
  the ledger and for example, in almost all schemes this means you don't know anything and you learn as you go along. you
  don't have any prior so you don't have any cutoff but some initial setting. yes? like this is how things used to work
  before the ledger. that's what they need to asymptote back to if there is no information"; "so basically option A but
  the starting assumption is what we used to do anyway".
- "i'm surprised you need to implement it since it was already there and the ledger was supposed to be an adjustment, not
  a rewrite". (The earlier controllers' estimator was in the file; the forecast controller's own half had been written as a
  plain recency-weighted mean and did not use it.)

What was built (all of it off unless an episode turns it on; an episode that supplies no situations and names neither
parameter computes and records what it did before):

- Situations. An episode may supply `credit.py` `situations(summary, records, action_type, arguments, ctx)`: a situation
  is a list of names from general to specific. Each unit's facts and its ledger row record the unit's situation. A unit or
  ledger row counts for a forecast in the situation s only when its own situation is s (the owner, 2026-11-29: "the
  point of separating the estimates is to SEPERATE them. Not glue them back together"). An offered action is forecast in each situation it can still be
  taken in: its forecast is the highest, unknown if any is unknown. The gate and the ledger row are of the chosen
  arguments' one situation. A ledger row written before situations existed has the empty situation.
- `ledger_strength_rows` (0 unless named). The ledger's mean gets the share W / (W + ledger_strength_rows x n) of a
  forecast (`yield_control.weighted_estimate`), W the summed weight (age) of the ledger's rows of the action in that
  situation and n the number of this run's units of it, and the rest goes to the estimate
  of this run alone: the math estimate the episode binds (`score_yield_math`, `accumulation_math` or
  `recent_mean_math`) over this run's units of the action in that situation, read
  against the cost: the upper bound of the next rise. With no such unit in this run the forecast is the ledger's mean,
  with no ledger row the run's estimate, and with neither unknown; an unknown forecast never stops or refuses.
- That estimator takes no weight per mark: every unit of the action in that situation counts in full.
- First use: the feature calling head (`situations`: letters of the searched sequence, database, program;
  `ledger_strength_rows` 2).

Not exercised when written: no run had used it.
