# Slate 3: the brief (more creative)

Written and committed 2026-11-29, after slate 2's results and before any slate-3 research. Paper trading only.

## Why there is a slate 3

The owner approved slate 2 ("Yes, run all nine") and added: "Be careful for bugs, if none of them still work,
turn up the creativity a notch." None of the nine passed (`RESEARCH_LOG.md`, 2026-11-29 late morning). This slate
is the notch.

## What "more creative" means here

Creative is not the same as loose. Every draft still needs a mechanism: who trades predictably at that time or
level, and why they keep doing it. What changes is where the lab looks. Slates 1 and 2 used the famous anomalies,
published day-trading rules, scheduled macro news and price levels. Slate 3 looks at:

1. **Forced and scheduled flows nobody in the lab has tested**, on calendars the lab can compute: Social Security
   payment Wednesdays, paydays and the 1st and 15th of the month, quarterly estimated-tax and April tax dates,
   Treasury coupon and principal payment dates (reinvestment into TLT, IEF, SHY), VIX settlement mornings,
   quarterly futures rolls, and the rebalancing of leveraged and volatility-target funds when the lab's own prices
   say it must happen.
2. **Who moves first among the lab's own 21 funds, VIX and the T-bill rate**: bonds, credit, gold, international
   and sector funds, and the reasons one would lead another inside the day or across days.
3. **Unusual calendars with a stated flow or behavioural mechanism**: holidays observed by large groups of
   investors, Chinese New Year for EEM, Indian festival gold demand for GLD, daylight-saving weekends, and lunar
   phases only where a peer-reviewed test exists. Say plainly where the evidence is weak.
4. **At most two "model" entrants**, written down in full before any run: for example an equal-weight vote of
   pre-specified simple signals, or a small model fitted only on development data (to 2015) and then frozen, with
   its features, training procedure and settings fixed in the draft. The fitting is part of the rule and counts as
   one trial per setting.

## What is not allowed

- A tested idea in another form: no filter on a rejected card, no combination of rejected rules (they would be
  chosen by their results), and no variant of any card or draft already run. In particular, nothing built on
  H023's FOMC-cycle calendar: its result is known.
- Settings chosen from a result. Do not open `research/reports/` or `research/audits/`, or any price file.

## The job

Literature scouts first, then the mechanism analyst writes 8 to 14 drafts in this folder (`T01-<slug>.md`
onward) and a README with the slate table, in the same format as `research/drafts/slate-2/` and under the same
two engines (`research/CONVENTIONS.md`; `research/CONVENTIONS-INTRADAY.md` version 1.5, including its tie rule and
the ex-dividend and split flag). Each draft has at most two neighbours, the t hurdle (2.0 for a replication, 3.0
for anything new), the expected trades and costs a year, and the twin. An idea that needs data the lab does not
have gets status AWAITING_DATA and says exactly what is missing; downloads are the owner's decision.

## Running it

Under the owner's instruction above: daily drafts are registered and run through `qlab research run` in one
batch; intraday drafts run as league 3 under league 1's design. The builder-and-independent-tester method of
slate 2 applies, plus a signal-only count before the run and a clean-room check of anything that passes or nearly
passes. Every run is a trial.
