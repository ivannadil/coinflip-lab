# Slate 2: the brief for the mechanism analyst

Written and committed 2026-11-29, while league 1's round 1 was running and before any of its results existed.
Paper trading only.

## What the owner asked for

On 2026-11-29 the owner asked for "a research agent that adds on", with this idea:

> One of your questions, owning SPY on Inflation and Jobs report days... There is a saying in trading... "Buy
> the Rumor and Sell the News"... I wonder if being long leading up to these report and switching the day of or
> the day before the news releases would be fruitful.
>
> just play with lots of ideas like this and support amd resistance and ANYTHING else you can think of. i guess
> that public strategies wouldnt be very profitable so you need to be very creative as well

Two literature scouts wrote notes for this the same day: `research/papers/2026-11-29-*.md` (scheduled-event
timing, other scheduled flows, support and resistance, round numbers, index anchors, options pinning and dealer
gamma, regime variables). Earlier notes in `research/papers/` also apply.

## The job

Write a second slate of DRAFT rules in `research/drafts/slate-2/`, files `S01-<slug>.md` onward, plus a
`README.md` with the slate table. Drafts only: nothing is registered or run by you.

- **Between 8 and 14 drafts**, each with at most two pre-declared neighbours, ranked by the strength of the
  mechanism. Quality over count: every run raises the bar a winner must clear to count as more than luck.
- **The owner's idea must be in it, written exactly.** Long SPY in the sessions leading up to a CPI or payrolls
  release, out before the number. The number comes out at 8:30 New York time, before the open, so a position held
  over the night before the release session holds through the number. Write both versions he named: out at the
  close of the session before the release ("the day before"), and out at the open of the release session ("the
  day of", which holds through the number and is close to an existing neighbour; say which). Choose the entry
  (how many sessions before) from the notes, never from a result. A version for FOMC is welcome where the notes
  support it.
- **Support and resistance** where the notes give a mechanism: for example yesterday's high and low, round
  numbers, the 52-week high or the all-time high. Say precisely how a level is computed, from data known at the
  time.
- **At least two creative drafts**: an intersection, a transplant or a conditional refinement with a stated
  mechanism (who trades predictably at that time or level, and why they keep doing it). Creative is welcome;
  a pattern with no one on the other side is not.
- **Check what exists first**: `STRATEGY_REGISTRY.md` (the graveyard), `research/hypotheses/` (H001 to H022) and
  `research/drafts/league-1/` (L01 to L16). Never re-propose a rejected idea with a filter added; say where a draft
  overlaps an existing card or neighbour (for example H013's night-only neighbour is "close before the release to
  the open of the release session"; H005 is "close before FOMC to the close of the FOMC session"; H006, FOMC days
  when VIX is high, was rejected).

## The two engines

- **Daily engine** (`research/CONVENTIONS.md`; card format as in `research/hypotheses/H013-macro-announcement-days.md`
  and `H017-spy-bollinger-band-reversion.md`): daily bars from 1993, night and day segments, long-only, 1.5 bp a
  side. Evidence slices: development to 2015, validation 2016 to 2021, lockbox 2022 onward. Twin kinds: `shift`,
  `custom`, `paired_night_day`. Calendars of FOMC, CPI and payrolls dates exist.
- **Intraday engine** (`research/CONVENTIONS-INTRADAY.md`, version 1.3; draft format as in
  `research/drafts/league-1/L01-first-half-hour-predicts-last.md` and `L15-scheduled-release-fall-fade.md`):
  one-minute bars from 2016 for the lab's 21 funds, flat by the close, long-only, measured costs (SPY about 1 bp
  a round trip, sector funds 3 to 8 times more). Stretches: 2016 to 2019, 2020 to 2021, 2022 onward. Twin kinds:
  `day_shuffle`, `time_shift`, `custom`. At least 300 trades over 2016 to 2021 are needed.

Put `engine: daily` or `engine: intraday` in each header. Each draft gives the mechanism, the prediction, rules a
programmer can implement without asking a question, when each input becomes known, the twin, the baseline settings
with the reason for each, the neighbours, the t hurdle (2.0 for a replication, 3.0 for anything new), the first
date after the source's sample, why it may fail, and the expected trades and cost a year.

An idea that needs data the lab does not have (Treasury auction dates, earnings dates, options open interest,
order-book depth) gets status AWAITING_DATA, says what is missing, and does not count toward the 8 to 14.

## Hard rules

Do not open `research/reports/`, `research/audits/`, or any price file. Choose every setting from the mechanism and
the literature. The README lists the correlated groups, the expected number of runs, and the ideas considered and
left out, with the reason for each.
