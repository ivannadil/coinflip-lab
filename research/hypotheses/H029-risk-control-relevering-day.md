---
id: H029
title: Own SPY from the open to the close on sessions when a model risk-control fund must buy because an old volatile day leaves its window
family: rebalancing_flows
status: CARD
novelty: transplant
engine: daily
strategy: risk_control_relevering
params:
  symbol: SPY
  target_vol: 0.10
  cap: 1.25
  windows: [20, 40]
  lag: 1
  threshold: 0.05
'null': custom
t_hurdle: 3.0
drafted: '2026-11-29'
post_publication_from: '2019-01-01'
neighbors:
- label: only predicted purchases of at least 10% of the model fund's capital
  params:
    threshold: 0.10
- label: volatility measured with a two-session lag
  params:
    lag: 2
sources:
- S&P Dow Jones Indices, S&P 500 Daily Risk Control and Average Daily Risk Control 10% (index pages and 2023 research paper, excerpts; methodology PDF not opened, UNVERIFIED)
- Milliman volatility-control fund fact sheet, Dec 2018, PRACTITIONER (excerpt)
- Vassallo, Hermans & Kostka (May 2020), ECB Financial Stability Review box (full HTML)
- Harvey, Hoyle, Korgaonkar, Rattray, Sargaison & Van Hemert (2018), JPM 45(1) (Man Group summary)
- Kurth, Eisler, Rej & Bouchaud (Jul 2026), arXiv 2607.01550 (abstract; evidence against)
- Barbon, Beckmeyer, Buraschi & Moerke (working paper; via the 2026-11-21 and 2026-11-29 notes)
drafted_as: T01
registered: '2026-11-29'
---

> Registered on 2026-11-29 from `research/drafts/slate-3/T01-risk-control-relevering-day.md` under the owner's instruction (`research/drafts/slate-3/APPROVED.md`). Only the id and status changed; the rules below are the draft's. Implementation choices: `research/drafts/slate-3/RECONCILIATION.md`.


## Why this draft exists
The brief asks for the rebalancing of volatility-target funds "when the lab's own prices say it must happen". These
funds hold the index in inverse proportion to its recent volatility and rebalance every day. When a large old move
drops out of their volatility window, measured volatility falls by arithmetic alone and the funds must buy. That
purchase can be computed a day ahead from prices the lab has. This draft holds SPY on exactly those sessions.

## Originality
Transplant. The fund rule (exposure = target / realised volatility, with a cap) and the asset sizes are documented
by the index provider, the fund industry and the ECB. The price effect of the flow has never been measured (notes'
verdict: CONTESTED). This draft moves the documented rule into a trading signal on SPY: the predictable re-levering
day. It is not the late-day leveraged-fund story (tested and rejected) and not "buy after a fall": the signal fires
about 40 sessions after a large move, when that move leaves the window.

## Mechanism
- **Who trades predictably:** volatility-control funds (about $342bn at end-2018, about $156bn of it in US equities,
  mostly inside variable annuities; Milliman, PRACTITIONER) and the risk-control indices behind insurance products.
  The S&P 500 Average Daily Risk Control 10% index sets its S&P 500 weight to 10% divided by the higher of the 20-day
  and 40-day realised volatilities, up to 125%, rebalanced daily (S&P DJI excerpts, UNVERIFIED in detail).
- **Why the flow is predictable:** under "the higher of 20 and 40 days", a large move stops counting only when it
  leaves the 40-day window. On that session the measured volatility falls whatever happens that day, so the target
  weight rises and the funds buy, mostly into the close.
- **Who is on the other side:** whoever sells to them in the closing auction and the last hour. The flow does not care
  about price.
- **Why it may not pay:** a flow that anyone can compute is front-run, and the ECB and Milliman call the price effect
  "hard to quantify" or deny the funds are forced sellers. Kurth et al. find that predictable rule-based flow stopped
  moving prices in many futures markets after 2009 because market makers withdraw liquidity ahead of it.

## Prediction
On sessions where the model fund's predicted purchase is at least 5% of its capital, SPY's open-to-close return
(day[t]) exceeds its open-to-close return on sessions of the same year and similar volatility with no material model
flow, by enough to leave a positive excess return after costs.

## Rules
Inputs: SPY's daily total-return close-to-close returns r (adjusted closes, `research/CONVENTIONS.md`); l = ln(1 + r).

The model fund, for each session t:
- sigma_n(t) = sqrt( (252 / n) x sum over k = lag .. lag + n - 1 of l[t - k]^2 ), for n in `windows` (20 and 40). With
  lag 1 this uses the returns of sessions t-1 back to t-n. No demeaning.
- sigma(t) = the larger of sigma_20(t) and sigma_40(t). Undefined until 40 + lag - 1 returns exist before t.
- E(t) = min(`cap`, `target_vol` / sigma(t)): the weight the model holds from the close of t.
- F(t) = E(t) - E(t-1): the predicted trade at the close of t, in units of the model fund's capital. (The small change
  in weight from the day's own return is ignored.)

Position: if F(t) >= `threshold` (0.05), weight 1 on day[t]: SPY bought in the opening auction of t and sold in the
closing auction of t. Every night segment is 0. Two signal sessions in a row are one trade by the lab's definition
only if the segments touch; day[t] and day[t+1] are separated by night[t+1], which is not held, so each is its own
trade and pays its own round trip.

Strict: F(t) uses returns up to the close of t-1 (t-2 with lag 2), known before the opening order of t. No
near-close assumption.

Missing values: a missing return inside a window makes sigma undefined for every session whose window contains it;
no trade there. Validated data should have none.

Start: SPY from 1993-01-29; the first possible trade needs 40 returns plus the lag, about April 1993.

Position size: 100% of the bot's capital on held day segments; cash otherwise.

## When each input is known
Every return in the windows: by the close of t-1 (lag 1). The order goes to the opening auction of t.

## Coin-flip twin
Custom: same year, same volatility, no flow. For each strategy trade on session t (calendar year y), a twin holds
day[u] for a session u drawn without replacement from year y's sessions that have |F(u)| < 0.01, are not strategy
trade sessions, and have sigma(u) between sigma(t) / 1.25 and 1.25 x sigma(t). If that pool is empty, u is drawn from
the five sessions of year y with |F(u)| < 0.01 whose sigma is nearest sigma(t). 500 twins.

What it randomises: whether the session carries a predicted re-levering flow. It keeps the year and the volatility
level, because returns after volatile spells differ from returns in calm ones (the lab's H017 and H019 results are a
reminder), and the segment and its cost. The runner also reports the generic shift twins.

## Baseline parameters and why
- 10% target, 125% cap, the higher of 20 and 40 days, daily rebalancing: the S&P 500 Average Daily Risk Control 10%
  index as described in the excerpts. A single public rule stands in for many funds with similar rules.
- Squared log returns without demeaning: the usual realised-volatility convention; S&P's exact formula was not read
  (UNVERIFIED). The lag-2 neighbour covers the common practice of computing volatility a day or two before the
  rebalance (also UNVERIFIED).
- Threshold 5% of capital: on $156bn of US equity volatility-control money that is about $8bn of buying in one
  session, the size of a large closing-auction imbalance (my arithmetic; no source gives a threshold). The 10%
  neighbour keeps only the largest flows.
- The day segment: the funds buy at or into the close of t, so any pressure builds during day[t]. Holding the night
  before would need the close of t-1, which is a near-close read; the day segment keeps the rule strict.

## Expected trades, costs and feasibility
Not counted. My arithmetic: at 20% volatility a 4% day leaving the 40-day window raises E by about 0.08, a 2.5% day
by about 0.03; in a 12% volatility regime a 2% day leaving raises it by about 0.08. Perhaps 5 to 15 signal sessions a
year, about 150 to 400 before the lockbox. A signal count (prices up to each signal only, no returns after it) must be
made before registration; gate G1 needs 60. Cost: 3 bp a round trip, 0.15% to 0.45% of capital a year.

Feasibility: no published size. The lab's bar is 9 bp a trade (three round trips); SPY's typical day segment moves
about 70 to 100 bp, so a small push would clear it, but none is documented.

## Why it may fail
- Notes' verdict: the flow's existence and size are documented (practitioner and central-bank sources); its price
  impact is CONTESTED, with no peer-reviewed measurement.
- The real funds differ: some use EWMA volatility, bands (Milliman trades only outside a band), futures, intraday
  rebalances (S&P Volatility Stabilizer: up to seven a day) or other targets. The model may mistime the true flow.
- Assets in these funds over time are not in the lab's data; before about 2010 the flow was much smaller.
- Predictable flow is front-run (Kurth et al.); banks publish systematic-flow estimates to clients in advance.
- Re-levering days cluster in the calm weeks after crises (1998, 2002, 2008 to 2009, 2020), so the result may rest on
  a few episodes; G5 checks the year spread.
- The graveyard: no rejected card uses this signal. H004 (shadow) is in the same family with a different flow.

## t hurdle
3.0. No published effect; a new test.

## Tombstone
Kill rules from the bootstrap. Retire if the S&P risk-control methodology moves away from realised-volatility windows,
or if a public source shows volatility-control assets have fallen below a tenth of their 2018 size.

## Sources note
All sources are in `research/papers/2026-11-29-predictable-rebalancing-flows.md` (table in section 1; A1, A2, C1, D2) and
`research/papers/2026-11-29-regime-variables-volatility-credit-dispersion.md` (topic 1, Harvey et al.). The model's
constants are from excerpts only. `post_publication_from` is the first date after the end-2018 asset figure, the
newest measurement of the flow's size.
