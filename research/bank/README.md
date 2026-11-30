# The improvement bank

Started 2026-11-30 at the owner's suggestion. Paper research only.

## The idea

When something goes wrong, we write down what happened and change exactly one thing to fix it. We test that one
change and keep the record. Over months the bot makes fewer and fewer mistakes, and every lesson stays in the bank.

The owner also asked for a second bank, one that keeps us from fooling ourselves with the past. That one is
`spent-data.yaml` together with the trial counts below.

The register is `bank.yaml`. Every entry is one change, or one test of the frozen rule. `qlab bank check` refuses a
register that breaks the rules on this page. That check is part of the test suite, so a bad entry cannot be committed
quietly.

## Three lanes, and one for evidence

Every entry goes in one lane. The lane decides how much proof the change needs.

**1. Fix lane: bugs, bad data and plumbing.** Examples are a missed split, a phase that ran at the wrong time, a lost
position after a sleep, or a message that says the wrong thing.

- A fix never changes which stocks the rule picks on correct data. The rule's behaviour fingerprint
  (`config/stockbot.yaml`) and the 105-session replay test prove that.
- Each fix comes with a test that fails before the fix and passes after it. The test stays in the suite for good. The
  1,800-plus tests are this bank's memory: each one is a past mistake or a requirement that can never quietly come
  back.
- Fixes are not limited in number and cannot overfit, because they do not touch the rule.

**2. Rule lane: anything that changes what the rule buys, sells, when, or how much.** This lane is strict, because
it is where overfitting happens.

- One change per entry, named in `touches`, for example `params.hold_sessions`.
- The reason (`mechanism`) is written down before any test, with its date.
- The change is tested only on data that did not suggest it and that this rule has not already been judged on (see
  `spent-data.yaml`). The guard refuses an entry whose test data is spent for the rule or overlaps its own
  `motivated_by`.
- Every test is a trial, and the bar rises with the count. To be adopted, the change needs a p-value at most 0.05
  divided by the number of rule-lane trials for that rule, this one included. The rule's own t-hurdle still applies.
- At most five tested changes per rule (added 2026-11-30, from the guide the owner sent, which caps rewrites at three
  to five). A rule that needs more has told us what we need to know: retire it or write a new card.
- Neighbours are required. A change that works at one exact setting and not one step either side is rejected.
- An adopted change first runs as a challenger next to the running rule, both in shadow. The changed rule's live
  record starts again from zero. It never inherits the old rule's record.
- Rule-lane cards follow the lab's rules: the owner's yes before any run, every trial counted, at most six new
  hypotheses a week.

**3. Watch lane: things seen in live data that are not evidence yet.** Examples are a bad day, a bad week, or a stock
that fell after the bot bought it.

- Nothing changes. The observation is written down with its sessions.
- It may move to the rule lane only once it holds over at least 60 live sessions, or a published study backs it. The
  guard refuses a rule-lane entry motivated by live data with fewer sessions.
- This is the lane for "it lost money today, change it". One day is two trades. A change made from one day fits the
  noise, which is the overfitting the owner wants to avoid.

**4. Evidence lane: tests that add evidence for the frozen rule without changing it.** An example is running D09,
unchanged, on stocks it has never seen. These are pre-registered and looked at once. They raise or lower confidence
in the rule as it is. Nothing about the rule is chosen from them.

## Where incidents come from

The bot records an incident in its ledger (`var/stockbot/state.db`, table `incidents`) whenever something goes wrong:

- a phase raised an error;
- the nightly self-check differed from a replay;
- the data were revised after the decision;
- a stop rule flagged, asked for a review, or suspended;
- a run hung or ran out of time;
- a retire condition was met.

`qlab bank incidents` lists the incidents that no bank entry has taken up yet. Triage means writing an entry and
listing the incident in its `incidents` field. Every incident ends in one of the lanes, or as "noise" with a reason.

## What live data can and cannot do for D09

The owner asked whether each day's live data could make D09 "more proven". The honest arithmetic comes from the
red-team memo, step 3:

- In the final (2022-26), D09 beat the average of its coin-flip twins by about 4.8 points a year. That was 16.0% a
  year, against 11.3% for random same-volatility stocks bought and sold on the same days.
- The noise is large next to that edge. If the edge is real, the live record needs about 9.5 years to reach t = 2
  against 500 twins, and about 19 years against the single control the bot reports daily.
- After one year with a real edge, D09 would be ahead of its control only about two times in three.

So live data cannot prove the edge soon. What it does well and fast:

- It catches breakage the same evening (the nightly self-check), and wrong cost assumptions within about 100 trades
  (stop rule F).
- It stops a rule that is clearly failing, using thresholds fixed before the data arrived (stop rules A to D). Nobody
  has to look at results and decide.
- It keeps a running, honest score: the weekly test against 500 twins, posted every Friday.

The fastest way to more evidence is the evidence lane: run the frozen rule on stocks it has never seen (entry E001).
That needs a download and the owner's yes.

## Commands

    qlab bank list          the register, by lane and status
    qlab bank check         the guard: refuses a register that breaks the rules above
    qlab bank incidents     the bot's incidents that no entry has taken up yet
    qlab bank hurdle D09    the p-value and t a rule-lane change of D09 would need now
