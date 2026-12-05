---
id: O01
title: Sell a one-week at-the-money SPY put at 15:45 on the last session of each week, fully cash-secured, and buy it back at 15:45 on its expiry day
family: volatility_risk_premium
status: DRAFT
novelty: decay remainder
engine: options
strategy: cash_secured_put_roll
params:
  underlying: SPY
  moneyness: 0.0
  expiry: next_week_last
  sale_sessions: week_last
  take_profit: null
  stop_multiple: null
  decision_before_close_min: 15
  deadline_before_close_min: 5
  reference_bar_end_before_close_min: 30
  quote_max_age_min: 20
  capital: 100000
  dividend_yield: 0.010
  control_cost_per_share: 0.005
  feed: indicative
'null': custom
t_hurdle: 2.0
drafted: '2026-12-04'
post_publication_from: '2019-01-02'
universe: SPY standard puts (OCC root SPY, 100 shares a contract)
scored_pre_lockbox: none
scored_lockbox: none
forward_from: '2026-12-07'
checkpoint_sessions: 252
checkpoints_max: 10
checkpoint_t: 2.84
benchmarks:
- SPY
neighbors:
- label: strike 2% below SPY's price
  params:
    moneyness: 0.02
- label: strike 5% below SPY's price
  params:
    moneyness: 0.05
- label: the monthly put, Cboe PUT's design on SPY
  params:
    expiry: next_monthly
    sale_sessions: monthly_expiry
- label: the owner's exits, take profit at half the credit and stop at twice it
  params:
    take_profit: 0.5
    stop_multiple: 2.0
sources:
- Bondarenko (2016), Cboe-sponsored study of PUT and WPUT, via the Cboe release and CXO (PRACTITIONER-funded)
- Bondarenko (2019), Historical Performance of Put-Writing Strategies, via Cboe summaries (PRACTITIONER-funded)
- Dew-Becker & Giglio (2023), NBER w31833, and (2025), Chicago Fed WP 2025-17 (index option alphas near zero for 15 years)
- Muravyev & Ni (2020), JFE 136(1) (option sellers' gains arrive overnight)
- Israelov & Tummala (2017), AQR working paper (short maturities; near the money per unit of crash loss)
- Garleanu, Pedersen & Poteshman (2009), RFS 22(10); Chen, Joslin & Ni (2019), RFS 32(1) (who pays, and why)
- Santa-Clara & Saretto (2009), JFM 12(3); Hong, Sung & Yang (2018), IREF 55 (costs and margin)
- Asness & Villalon (2025), AQR (judge option strategies against a beta-matched mix)
- Wang, Slepaczuk & Sakowski (2026), arXiv 2610.13126; Kaminski & Lo (2014), JFM 18 (early exits)
- Bryzgalova, Pavlova & Sikorskaya (2023), JF 78(6) (spreads); SEC Release 34-87681 (penny ticks); Alpaca fee schedule and market-data docs (PRACTITIONER)
memory_checked: [H001, H006, H010, H012, H015, H021, H029, H033, L01, L11, L16, D04, D06, D08, D09, R001, R003, E001, H004, H007, H037, B007, B010, B016, B022, W001, W002, league-4, h004_month_end_rebalancing_flow_v1]
---

> Drafted Friday 2026-12-04, about 22:00 Pacific, by the mechanism analyst of options batch 1
> (`research/drafts/options-1/BRIEF.md`), from the literature notes alone. Nobody had opened any options data.
> **PAPER and SHADOW only.** The book records decisions and would-be fills and sends no order. The bot built from
> this card is labelled **UNPROVEN**. There is no backtest and there will be none: Alpaca keeps no historical option
> quotes, its free quotes are modified, and the owner said "make sure not to backtest". The rules are fixed now and
> judged only forward, against the control. A changed rule is a new card with a new id.
>
> Notes used: `research/papers/2026-12-04-options-selling-premium.md` (called S1 below),
> `2026-12-04-options-short-dated-buying-and-exits.md` (S2), `2026-12-04-options-trading-costs.md` (S3a),
> `2026-12-04-options-alpaca-market-data.md` (S3b), and `2026-11-29-options-pinning-and-dealer-gamma.md`.
>
> **Evidence tiers.** Every number carries its tier: **T1** published (from the notes), **T0** my arithmetic or my
> choice, **T5** live market data. No number here is T2 to T4, because no backtest exists.

## Words used

- **Option.** A contract that gives the right to buy (a **call**) or sell (a **put**) 100 shares at a set price until
  a set date. One SPY option covers 100 SPY shares.
- **Strike.** The price at which the put's owner may sell. **Expiry.** The last session the option exists; SPY options
  expire at that session's close.
- **Premium** (or **credit**). What the buyer pays the seller when the put is sold.
- **At the money (ATM).** The strike is at, or just below, SPY's price. **Out of the money (OTM).** For a put, the
  strike is below SPY's price; the put pays nothing at expiry unless SPY ends below the strike.
- **Cash-secured.** The book holds, in cash, strike x 100 for every put it has sold. So it can always pay. No
  borrowing, no margin.
- **Assignment.** The put's owner uses the right to sell: the seller must buy 100 shares a contract at the strike.
  **Early assignment** is the same thing before expiry. SPY options are American-style, so it can happen.
- **Delta.** How much the option's price moves when SPY moves $1. A sold at-the-money put gains and loses about like
  owning half as many SPY shares as the contract covers.
- **Beta.** How much a strategy moves with the market. 1 means it moves like SPY; 0.5 means half as much.
- **T-bill rate.** The interest on 3-month US Treasury bills. All the lab's idle cash earns it
  (`research/CONVENTIONS.md`).
- **Bid, ask, spread, mid.** The best price a buyer offers (bid), the best price a seller asks (ask), the gap between
  them (spread), and the halfway point (mid).
- **Implied volatility.** The volatility that makes the Black-Scholes formula match an option's price.
  **Black-Scholes** is the standard formula for an option's price and delta.
- **Notional.** Strike x 100 x contracts: the most the puts could cost the book.
- **Session.** A trading day on the NYSE calendar. **Cycle.** The time from one sale session's decision to the next
  (here, one week).
- **Control.** A pretend book that holds the same market exposure as the option book, without the option.
- **Shadow book.** A pretend book that records decisions and would-be fills. It sends no order.

## Mechanism

**Who pays whom.**
- Investors who hold stocks want insurance against falls, and buy index puts for it. Their demand raises option prices
  most where dealers cannot hedge (Garleanu, Pedersen and Poteshman 2009, T1). Out-of-the-money index puts carried "a
  substantial premium" over 1987-2012 (Chambers et al. 2014, T1).
- Dealers who sell that insurance must be paid for crash risk they cannot hedge and for the capital it ties up. When
  their constraints tighten, options get dearer (Chen, Joslin and Ni 2019, T1).
- A put seller stands where the dealer stands and is paid the same way. Over 1990-2018 the S&P 500's implied volatility
  averaged 19.3% while realized volatility was 15.1% (Bondarenko 2019 via Cboe, T1). Cboe's PUT index, which sells
  one-month at-the-money puts, earned an alpha of 0.2% a month at a beta of 0.56 (1986-2018, gross, T1).

**Why it persists.**
- Most option sellers post margin. Margin calls force them out exactly when they are losing (Santa-Clara and Saretto
  2009, T1). The famous blow-ups (LJM 2018, Malachite 2020, XIV 2018) all combined short options with leverage, margin,
  size or misreported risk (S1, family 6, T1).
- A fully cash-secured seller cannot be forced out. Its worst loss is known when it sells: strike x 100, minus the
  premium.

**Why it may be gone.**
- Over the last 15 years, traded index option alphas became "indistinguishable from zero". The authors tie this to
  cheaper, less risky hedging for intermediaries (Dew-Becker and Giglio 2023 and 2025, T1, working papers).
- PUT made about 6.6% a year against about 10.1% for the S&P 500 from January 2016 to August 2023 (T0, arithmetic on two
  published rows in S1; a raw comparison that ignores PUT's beta).
- No published put-writing result is net of costs (S1).

**Why one week, and why near the close.**
- Shorter maturities paid more per unit of time (Israelov and Tummala 2017, T1; Dew-Becker et al. 2017, T1).
- WPUT, Cboe's weekly version, had about PUT's Sharpe ratio (0.50 against 0.52, 2006-2015, gross, T1) with a smaller
  worst fall (-24.2% against -32.7%, 2006-2018, T1).
- The seller's gains arrive while the market is closed. Delta-hedged S&P 500 options lost their buyers 1% overnight
  and gained them 0.3% during the trading day, on average (Muravyev and Ni 2020, T1, abstract). A put sold at 15:45
  holds every night of its week.

**What the book really is.** About half an index position, plus that premium. WPUT's beta was 0.54 (T1). The market
pays for the half position whether or not the premium exists. That is why the control below holds the same exposure.

## Originality

**What remains of a published effect after decay**, with a transplant. The effect is the index put-writing premium.
Its record is Cboe's: PUT (monthly, back-filled to 1986) and WPUT (weekly, back-filled to 2006; S1, T1). Both are
gross, both are on SPX options (European, settled in cash), both were sold at averaged traded prices, and both studies
were Cboe-sponsored (S1). The newest academic work says the premium may be gone. This card measures what remains,
forward, on SPY options (American, settled in shares), at the bid and the ask, with Alpaca's real fees, in a small
cash-secured book, against a control with the same market exposure.

No lab rule has ever sold or bought an option (`STRATEGY_REGISTRY.md`). The graveyard's option entries (H010, H021,
H033, H015, L01, L11, L16) owned SPY around option events or read hedging flows as a signal. That is a different
mechanism. Nothing rejected is re-proposed here.

## Prediction

From the first live session (planned for 2026-12-07) on, selling a one-week at-the-money SPY put at 15:45 on the last
session of each week, fully cash-secured, and buying it back at 15:45 on its expiry day, earns more per cycle, after the
bid-ask spread and fees, than a control that holds the put's delta in SPY shares and the rest in T-bills.

It fails if the book's lead over its control is negative with a t-statistic of -2 or below at a checkpoint (section
"The forward test").

## What was not chosen, and why

- **Covered calls** (own SPY, sell a call). By put-call parity this is nearly the same bet as a cash-secured put
  (Israelov 2017, T1). PUT's 1.1% a year lead over BXM came from a timing quirk on expiration mornings, not from an
  edge (T1). Covered-call ETFs lagged their own benchmarks (CXO 2026, T1). SPY calls also face early exercise before
  ex-dividend dates (Cboe, T1). It is the same premium with two legs and more ways to go wrong.
- **Put spreads, iron condors, butterflies.** They buy the worst-priced option as the protective wing: expected put
  returns rise with the strike, so deep out-of-the-money puts are the worst buys (Coval and Shumway 2001, T1). There is
  no peer-reviewed study of put credit spreads; the only long records are Cboe's own, gross and back-filled (S1, family
  4). They also pay two spreads per trade.
- **Single-stock options.** Much less market-volatility premium than index options (Bakshi and Kapadia 2003b, T1), and
  wider spreads: 14.9% of the mid quoted for retail trades, against 8.4% for ETF options (Bryzgalova et al. 2023, T1).
- **Buying options.** Short-term option buying lost money on average in every sample the scouts opened, mostly to costs
  (S2, verdict ALIVE).
- **Selling same-day options inside the day.** The premium inside the day is "positive but tiny" (Vilkov 2023, T1) and
  holds no night; verdict CONTESTED (S2).
- **The monthly put (PUT's design).** The longest record, but the slowest evidence (12 cycles a year, T0) and a
  month-long hold. It runs live as neighbour 3.
- **XSP (Mini-SPX) instead of SPY.** XSP is European and settled in cash, so it cannot be assigned early (Cboe, T1).
  But Alpaca gives no index level to set the strike from or to compute delta with, does not say its free feed covers
  index options, and charges $0.50 a contract on index options (S3a, S3b, T1). The control holds SPY shares, which
  match SPY options exactly. SPY wins.
- **Early exits as the baseline** (the owner's take-profit and stop). Take-profit has no independent support
  (CONTESTED); stops are DEAD as a source of return (S2). They run live as neighbour 4.
- **Filters on VIX or other states.** The evidence is split (sellers earn more when volatility is high, per Bakshi and
  Kapadia 2003a; the premium falls when risk rises, per Cheng 2019; both T1). A filter would be a new card.

## Rules

**1. Instrument.** SPY puts, standard contracts only. The OCC symbol's root (all characters before its last 15) must
be exactly `SPY`, and one contract is 100 shares. Never another root (those are contracts adjusted after a corporate
action), never a call, never another underlying.

**2. One decision a session, at a fixed time.**
- **Time.** 15:45:00 New York on a full session; 12:45:00 on a 13:00 early close. That is 15 minutes before the close
  on the exchange calendar. The **decision moment** is when the decision's reads of rule 2b have all returned, on
  the Mac's network-synchronised clock (clarified 2026-12-05, before any options data was opened: see the
  clarification after rule 12).
- **Deadline.** A decision not booked by 15:55:00 (12:55:00) is skipped. It is never made late, and the session is not
  clean.
- **What it may read, and nothing else:**
  - a. SPY's one-minute bars that end by 15:30:00 (12:30:00), requested with end 15:29:59 so they are more than 15
    minutes old (the free feed's delay; the stock bot does the same, bank B010). The **reference price** is the close
    of the bar that ends at 15:30:00. If that bar is missing, use the latest bar that ends after 15:20:00. If there is
    none, fail closed.
  - b. One chain snapshot from Alpaca's data host: `GET /v1beta1/options/snapshots/SPY` with `feed=indicative`,
    `type=put`, expiry dates from today to the latest one this book needs (rule 5, and any open put's expiry), and
    strikes from 0.93 to 1.01 times the reference price. Plus `GET /v1beta1/options/snapshots` by symbol for any open
    put whose strike lies outside that band. **Listed** means returned by these requests.
  - c. The T-bill rate of the previous session (`research/CONVENTIONS.md`).
  - d. The book's own ledger and the exchange calendar.
- Nothing is read from the trading host (`research/drafts/options-1/APPROVED.md`, section 2).

**3. The steps at every decision, in this order.**
1. **Close-out.** If the open put expires today, buy it back at the ask.
2. **Sale.** If no put is open now, and today is a **sale session** (the last session of its calendar week, Monday to
   Friday, on the exchange calendar), sell n puts at the bid. Strike: rule 4. Expiry: rule 5. Size: rule 6.
3. **Control.** Re-set the control to the delta of the put now open, or to no shares if none (section "The coin-flip
   twin").
4. **Record** everything read, decided and filled.

**4. Strike.** Target = reference price x (1 - moneyness); moneyness is 0 for the baseline. Take the highest listed
strike at or below the target, at the expiry from rule 5. This is PUT's "closest to but not greater than" rule (Cboe
methodology excerpt, T1, UNVERIFIED). If no listed strike lies within 1% below the target, fail closed. Ties cannot
happen. Two standard contracts at one strike and expiry mean bad data: fail closed.

**5. Expiry.** The latest listed expiry date that falls in the next calendar week (Monday to Friday). Normally that is
next Friday, 7 days out. If next Friday is a holiday, it is the last listed day before it in that week. If nothing is
listed in that week, fail closed. This keeps the cycle anchored on the week's last session after holidays.

**6. Size and capital.**
- Pretend capital: $100,000 at the start.
- Contracts: n = the whole-number part of cash / (100 x strike). Cash is measured after step 1, before the new premium.
  Whole contracts only.
- Fully cash-secured: the cash always covers 100 x strike x n.
- If n = 0, nothing is sold, the control holds no shares, and the alert "one contract does not fit" goes out once.
- All cash, premiums included, earns the T-bill rate (`research/CONVENTIONS.md`). No margin, no borrowing, no other
  position.
- Why $100,000: SPY closed at $728.08 on 2026-12-04 (T5, from the lead). One at-the-money put then needs $72,800 in cash
  (T0). The stock bot's $10,000 cannot hold one; only an underlying at or below $100 could (S1, item 11, T1).
  $100,000 holds one contract with room for SPY to rise about 37% before it no longer fits (T0). The book is therefore
  about 0.728 of a fully invested put-write like PUT or WPUT (T0).
- **A real version would need about $73,000 in cash for every contract.** That is the owner's decision, outside this
  project.

**7. Fills and fees.**
- A sale fills at the stored bid. A buy fills at the stored ask. Both come from the quote read in rule 2b. Whole
  contracts.
- A quote is **usable** when:
  - it has a bid and an ask, with 0 <= bid <= ask and ask > 0;
  - its timestamp is no more than 20 minutes before the decision moment, and no more than 5 seconds after it (an
    allowance for the difference between Alpaca's clock and the Mac's; clarification of 2026-12-05);
  - its size on the side used is at least n;
  - for a sale, the bid is at least $0.01.
- **Fees per contract** (Alpaca's schedule revised 2026-11-17, S3a, T1):
  - commission $0;
  - ORF $0.015, on buys and sells;
  - OCC clearing $0.025, on buys and sells. It is charged in December 2026 too, because Alpaca does not say whether it
    passes OCC's December fee holiday through;
  - CAT $0.0003, on buys and sells;
  - SEC fee 0.0000206 x the sale's value, on sells;
  - FINRA TAF $0 on sells until 2026-12-31, then $0.00329 from 2027-01-01;
  - each fee type is summed per book per day and rounded up to the next cent;
  - expiry, exercise and assignment cost no fee.
- **Example** (T0): a roll day that buys back one put and sells one at $6.00 pays $0.03 + $0.05 + $0.01 + $0.02 + $0 =
  $0.11 in 2026, and $0.12 in 2027.
- The fee table is a measurement input, kept with the date of each rate. Matching a fee Alpaca changes is a fix-lane
  entry, never a rule change.
- **Alpaca's free quotes are modified.** They are "not actual OPRA quotes", "randomized a bit", and possibly 15 minutes
  late (S3b, T1). The book fills at them because they are the only free quotes. The fill check below tests them.
- **Fill check, after the close.** For each fill, read the contract's trades from 5 minutes before to 5 minutes after
  the quote's timestamp (`GET /v1beta1/options/trades`, readable once 15 minutes old).
  - A sale passes if its price is at or below the highest trade in that window.
  - A buy passes if its price is at or above the lowest trade.
  - No trade in the window means unchecked.
  - The check never changes a fill. It feeds kill rule X.
  - On the free plan these trades may themselves be Alpaca's "derivatives" of the real prints (S3b, T1), so the check
    catches only gross errors. Real OPRA quotes cost $99 a month plus a signed OPRA agreement (S3b, T1); that needs the
    owner's yes.

**8. Exits.**
- **Take-profit: none.** No independent evidence supports it as a source of return (S2, CONTESTED). The costed tests
  found that early exits lowered returns. SPX straddles, 2024-2026: 11.56% held to expiry, 1.91% with a 25% take-profit
  and 50% stop (Wang et al. 2026, T1, preprint). A "50% or 21 days" rule lowered SPY returns at every strike tested
  (spintwig, T1, PRACTITIONER).
- **Stop-loss: none.** As a source of return it is DEAD (S2). Under a random walk a stop always lowers expected return
  (Kaminski and Lo 2014, T1). Buying a put back after a fall pays the highest price for it. A fully cash-secured book
  does not need a stop to survive.
- **Time exit.** The only one is rule 3, step 1: buy back at 15:45 on the expiry day. It leaves 15 minutes of the put's
  life unheld. In return the book is never assigned and never needs cash for two puts.
- **Roll.** At the same decision, the next one-week put is sold.
- The kill rules can suspend the bot. That is risk control, not a source of return.
- **The owner's preference for short holds** ("when theres a profit, or when the loss is only going to get worse") is
  honoured the way the evidence supports it: the hold is short because the expiry is short, not because of an early
  exit (S2's reading). His exits run live, beside the baseline, as neighbour 4.

**9. What the book earns, session by session.** A put sold at the decision of week-last session w, and bought back at
the decision of the next week-last session, earns its price change from the sale fill to the buy-back fill. That is
the last 15 minutes of session w, every night and every session in between, and the expiry session up to 15:45. All
cash earns the T-bill rate every night. After 15:45 on a roll day the book holds only the new put.

**10. Expiry, assignment, missed decisions, early closes, early assignment.**
- **Normal case.** The put is bought back at 15:45 on its expiry day, so it is never held through expiry.
- **A missed or skipped roll decision** (the Mac asleep, a crash, the deadline passed, or no usable quote to buy back):
  - the put stays open and expires at that session's close;
  - if SPY's official close (Alpaca daily bar `c`) is below the strike by at least $0.01, Alpaca's automatic-exercise
    threshold (S3b, T1), the book is assigned. It buys 100 x n shares at the strike, with no fee. It holds them
    overnight and sells them at the next session's official open (daily bar `o`), paying 1.5 bp of their value (the
    lab's fund cost convention, `research/CONVENTIONS.md`);
  - otherwise the put expires worthless;
  - no put is sold until the next sale session. A missed sale is never made later (constitution rule 6);
  - the session is not clean.
- **A missed decision on any other session** changes nothing in the option book. The control keeps its shares. The
  session is not clean.
- **Early closes.** Every time moves with the close: decision 12:45, deadline 12:55, reference bar ends 12:30, marks at
  13:20. A put that expires on an early-close day is bought back at 12:45.
- **Early assignment.** A holder may exercise an American put early, most likely when it is deep in the money. A shadow
  book has no counterparty and cannot know when that would happen, so it simulates none. At every decision it counts
  whether the stored bid is below the put's intrinsic value (strike - reference price), the condition under which
  exercising would pay the holder, and reports the count. (In a real or Alpaca paper account an assignment posts as
  activity `OPASN`, S3b. It would be booked as above: shares at the strike, sold at the next official open. That is
  not part of this card.)
- **Corporate actions.** If SPY's options are adjusted (a split or a special distribution), nothing new is sold, any
  open put is bought back at the next decision with a usable quote, and the owner is alerted.

**11. Fail closed.** No sale that session, one logged reason and one alert, when:
- the reference bar is missing (rule 2a);
- the chain request fails after three tries;
- rule 4 or rule 5 finds nothing;
- the chosen quote is not usable (rule 7);
- the exchange calendar and the chain disagree about an expiry date;
- the ledger cannot be read.

A close-out still happens if its own quote is usable. If the expiring put cannot be bought back, nothing is sold that
session, because the cash would have to cover two puts.

**12. Marks, records and the self-check.**
- **Marks.** At 16:20 (13:20 on early closes), read the latest indicative quote of each open put. The mark is its mid,
  (bid + ask) / 2. An unusable quote carries the previous mark forward and is flagged. The book's daily value is cash
  minus 100 x n x mark, plus any assigned shares at SPY's official close.
- **Records.** Each decision stores its raw responses (gzipped) and its fills. This also starts a forward archive of SPY
  put quotes, which Alpaca does not keep (S3b).
- **Self-check.** Each night every decision is replayed from its stored inputs. It must give the same actions and the
  same fills. A difference is a bug: an alert, an incident for the bank, and a session that is not clean (the stock
  bot's design, bank B016 and B022).
- Every message says PAPER, SHADOW and UNPROVEN.

**Clarification of 2026-12-05, made before any options data was opened.** The card first said the decision moment
"is when the chain request is sent". The builder pointed out that Alpaca stamps each quote with its own time. If the
free quotes are stamped as they change rather than 15 minutes late, a quote that changes while the request is in
flight is stamped after the request was sent, and the first wording would have rejected nearly every live quote,
although none of them comes from after the decision: the decision is taken only once the reads have returned. So the
moment is when the reads have returned, and a quote stamped up to 5 seconds after it counts as stamped at it, to allow
for the two clocks. No trading rule changes: the strike, the expiry, the time of day, the fill side, the size and the
exits are as written. The look-ahead test reads the same: nothing stamped after the moment (plus the 5 seconds) may
change a decision.

## When each input is known

| Input | When it is known | Used by the decision? |
|---|---|---|
| Exchange calendar; which weekdays have expiries | In advance | Yes |
| SPY one-minute bars ending by 15:30 | By 15:45, after the free feed's 15-minute delay (S3b, T1) | Yes (reference price) |
| Chain snapshot: listed puts and their indicative quotes | At the decision moment; quotes stamped up to 20 minutes before it | Yes |
| T-bill rate | The previous session | Yes |
| SPY's one-minute bar containing a quote's timestamp | After 16:00, but stamped before the decision | No: only the control uses it |
| Trades for the fill check | After the close | No |
| Marks (latest quote at 16:20) | 16:20 | No |

Before its first live session, the class must pass the look-ahead test: every input stamped after the decision moment
is scrambled, and the decision must not change (constitution rule 3).

## The coin-flip twin: a control with the same market exposure

**What it holds.** SPY shares equal to the open put's delta x 100 x n, re-set at every decision (so every session),
with the rest in T-bills. When no put is open, it holds no shares. Fractional shares are allowed: it is a measuring
device.

**How the delta is computed** (by the lab, never Alpaca's greeks, which are missing for same-day contracts and are
computed from modified quotes, S3b):
- Black-Scholes European put. The control holds e^(-qT) x N(-d1) x 100 x n shares, where
  d1 = [ln(S/K) + (r - q + sigma^2/2) T] / (sigma x sqrt(T)) and N is the standard normal distribution.
- sigma: the implied volatility that makes the Black-Scholes put price equal the mid of the stored quote used at that
  decision. Solve by bisection between 0.01 and 5.00, to $0.0001. If the mid is below the price at 0.01 or above the
  price at 5.00, use the nearer bound.
- S: the close of SPY's one-minute bar that contains the quote's timestamp.
- K: the strike. r: the T-bill rate of the previous session, used as a continuous rate.
- q: 1.0% a year, fixed. The analyst proposed 1.2% from general knowledge; before this card was committed the lead
  measured SPY's trailing yield in the lab's own data: dividends of $7.583 a share over the 12 months to 2026-12-04
  (ex-dates 2025-12-19 to 2026-09-18) against the $728.08 close, 1.04% (T5, `data/cache/daily/SPY.csv.gz`), rounded
  to 1.0%. Any value from 0.8% to 1.6% moves a one-week at-the-money delta by less than 0.002 (T0).
- T: from the quote's timestamp to the official close of the expiry session (exchange calendar), in calendar days,
  divided by 365.
- If the open put has no usable quote at a decision, the control keeps its shares and the session is flagged.

**How it trades.** At that same S. It pays half a cent a share on each side, about SPY's half-spread at a one-cent quote
(T0). SPY's cash dividends are credited on ex-dates. Its cash earns the T-bill rate exactly as the book's does.

**Why half a cent, not the lab's 1.5 bp.** The lab's cost conventions are pessimistic on purpose, for the lab's own
strategies. Charged to a benchmark that trades every session, they would flatter the option book, by roughly half a
percent a year (T0). The comparison is also reported with the control at 1.5 bp and at zero cost, as description only.

**Why it is not random.** The choice under test is binary: sell the put, or hold its exposure. A coin flip between the
two would only mix the book with its control.

**What the comparison tests.** Whether selling the put earns more than holding the same market exposure directly: the
put's premium, net of its spread and fees. This is the beta-matched mix of the index and T-bills that Asness and
Villalon, and Israelov, judge option strategies against (S1, T1), re-set every session to the put's own delta.

**What it does not test.**
- Whether the book beats SPY. It will lag SPY in rising markets: its beta is about 0.39 (T0: WPUT's 0.54 x 0.728).
- Whether the premium is enough pay for a crash worse than any in the record.
- Whether the strike, the expiry or the weekday is the best choice. The neighbours describe that; they never pick.
- Whether real fills would match Alpaca's modified quotes. The fill check looks at that, weakly.

**No randomized twin.** A twin with random strikes from 0% to 5% below SPY, drawn from the stored chain, would test the
strike choice, which the neighbours already describe. A twin with a random weekday would test the Friday choice; the
weekend effect is weak in S&P 500 index options (Jones and Shemesh, working paper via CXO, T1). Neither tests the claim,
so neither is built.

## Baseline parameters and why

- **SPY.** Penny quotes on every series, regardless of price (SEC Release 34-87681, T1). No commission at Alpaca (S3a,
  T1). Covered by Alpaca's free feed, with a stock price the lab can read. The control can hold exactly the underlying.
- **At the money.** WPUT and PUT sell at the money (T1). Per unit of crash loss, near-the-money front-month options
  paid best (Israelov and Tummala 2017, T1). Near-the-money options have the smallest spreads in percent: 8.7% of the
  mid quoted, against 28.7% for options 10% or more out of the money (Bryzgalova et al. 2023, retail, 2019-2021, T1).
- **One week, sold on the week's last session.** WPUT's design (T1). About PUT's Sharpe ratio with a smaller worst fall
  (T1). Shorter maturities pay more per unit of time (T1). 52 cycles a year (T0) give faster evidence than 12.
- **15:45, and the buy-back at 15:45 on the expiry day.** Sellers earn overnight (Muravyev and Ni 2020, T1), so the
  sale sits as late in the session as the data allows. Practitioner tests enter at 15:46 (spintwig, T1, PRACTITIONER)
  or near the close (Early Retirement Now, T1, PRACTITIONER). The minute itself is my choice (T0): it leaves ten
  minutes to finish before 15:55.
- **The reference bar ends at 15:30.** The free feed is 15 minutes late (S3b, T1); the stock bot reads the same bar
  (bank B010).
- **Quotes up to 20 minutes old.** Not from a note (T0): the free quotes may be 15 minutes late, plus five minutes of
  slack.
- **$100,000.** The smallest round sum that holds one SPY put with room to spare (rule 6).
- **q = 1.0% and half a cent for the control.** q is SPY's measured trailing yield (T5); half a cent is not from a
  note (T0). Both are explained in the control's section.

## Neighbours (four, declared now)

Each neighbour is its own silent shadow book of $100,000 with its own control, under the same rules as the baseline
except the change named. Neighbours are reported in the weekly summary only. The kill rules do not apply to them; only
the card's retirement ends them. They are never used to pick a winner later, and no neighbour can become the bot.

1. **Strike 2% below SPY's price** (`moneyness: 0.02`). Israelov and Tummala's "moderately below the money" (T1);
   Wysocki and Slepaczuk tested 2% out of the money on weekly SPX puts (T1).
2. **Strike 5% below SPY's price** (`moneyness: 0.05`). The best risk and return among fully collateralised 30-day puts
   (Schwalbach and McClelland 2018, T1, abstract). It also shows whether far out-of-the-money weekly puts are mostly
   costs.
3. **The monthly put, Cboe PUT's design on SPY** (`expiry: next_monthly`, `sale_sessions: monthly_expiry`). At the
   money. Sold on each standard monthly expiry session (the third Friday of the month, or the session before it if that
   Friday is not a session), for the next month's standard expiry, and bought back at 15:45 on that expiry session. The
   longest published record (PUT, 1986 on, T1). This is the brief's candidate (c), measured live. Its first sale is on
   2026-12-18 (T0, the calendar).
4. **The owner's exits** (`take_profit: 0.5`, `stop_multiple: 2.0`). The baseline, plus two exits checked at every
   decision while a put is open, before its expiry session:
   - buy it back at the ask when the ask is at or below half the sale price (take profit at 50% of the credit; vendor
     research, without stated costs, T1, PRACTITIONER);
   - buy it back at the ask when the ask is at or above twice the sale price (the stop: the loss is then about the
     credit; the common retail convention, S2's definition, not a tested result).
   - After either exit the book holds T-bills until the next sale session.
   - The evidence predicts this neighbour earns less (Wang et al. 2026; spintwig; T1). It runs so the owner can see his
     rule beside the baseline.

**How they count.** At a checkpoint the baseline's record counts only if the median of the four neighbours' leads per
year over their own controls is positive and at least half the baseline's. This is the lab's gate G7, transplanted.

## Expected trades, costs and feasibility

- **Trades.** 52 sales and 52 buy-backs a year, one contract each (T0). The monthly neighbour: 12 of each (T0).
- **Premium.** WPUT's average weekly premium was 0.71% of the index (2006-2018, T1). At $728 that is about $5.17 a
  share, $517 a contract (T0). Most of it pays for the market exposure. The part beyond beta, at PUT's published alpha
  (2.4% a year, T1), is about $35 a contract a cycle at a $728 strike (T0: 2.4% / 252 x 5 sessions x $72,800).
- **Costs a cycle.** Half the spread at the sale, half the spread at the buy-back, and the fees.
  - With one-cent quotes on both trades: $0.50 + $0.50 + $0.11 = $1.11 a contract (T0).
  - At the average quoted spread of ETF options for retail trades, 8.4% of the mid (Bryzgalova et al. 2023, T1), the
    sale alone would cost about $22 a contract (T0).
  - So costs could be anywhere from about $1 to $25 a cycle (T0), against about $35 of published premium beyond beta.
    No source measures SPY's real spreads by moneyness and expiry (S3a, T1). The bot measures them from its first
    cycle, and kill rule K watches them.
- **The lab's three-times-costs check** (MASTER-PROMPT, section 6). At one-cent quotes the published premium is about
  31 times the round trip (T0). At the ETF average it is about 1.4 times (T0), below the lab's bar. That is a stated
  risk, not a reason to change the rule.
- **Data.** Free: Alpaca's indicative chain snapshots, SPY's one-minute bars, and option trades once 15 minutes old.
  The owner's yes to open the data fence to Alpaca's options market-data endpoints is recorded (APPROVED.md, section 2,
  2026-12-04 at 20:31 Pacific). No history is needed.
- **No history can be evidence.** Alpaca keeps option bars and trades since February 2024 but no quotes (S3b, T1). A
  replay on them, if the owner says yes to Phase 2b, checks the plumbing only. It is reported as that, and no rule
  changes because of it.
- **Capacity.** One contract. Not an issue.

## Kill rules

All on the baseline only, in paper and shadow. They are read on the book's net return in excess of cash, like the
stock bot's (`docs/STOCK-BOT.md`, section 6a). A warning, a review or a retire condition is sent when it starts, not
every day it lasts.

| Rule | What | Flag (Discord warning) | Owner decides | Suspends (exits only) |
|---|---|---|---|---|
| A | Fall from the peak of the book's daily marked value, counted from the start or from the owner's last restart | 9% | 18% | 27% |
| C | The book's lead over its control, summed over the cycles that ended in the last 60 / 252 sessions (whole record kept after a restart) | behind by 4% / 8% | behind by 6% / 12% | |
| K | Costs: per cycle, half the quoted spread at the sale + half at the buy-back + fees, divided by the notional; median of the latest 50 cycles, from the 50th cycle on | above 0.024% a cycle | above 0.048% a cycle: the owner decides on retiring | |
| X | Fill check: of the latest 100 fills that had trades in their window, the number that failed | more than 10 | more than 25 | |
| E | Plumbing: a skipped, late (after 15:55), chased or fail-closed decision; a missing mark; a failed fill-check read; a self-check difference | the session is not clean | | |
| F | A tombstone condition, or a retire condition of the forward test | | the owner decides on retiring | yes |

**Where the numbers come from.**
- **A.** WPUT's worst fall was -24.2% (2006-2018, including 2007-2009, gross, T1). At this book's size, 0.728 of WPUT's,
  that is 17.6% (T0), rounded to 18% for "owner decides": the book has then fallen as far as the weekly index ever did.
  The flag is at half (9%). The suspension is at 1.5 times (27%), the lab's lockbox test for "worse than anything seen
  before" (MASTER-PROMPT, section 7). It is also beyond PUT's worst at this size: 32.7% x 0.728 = 23.8% (T1, T0).
- **C.** Two and three standard deviations of the published noise. WPUT's volatility 9.48%, beta 0.54 and the S&P 500's
  volatility 14.32% (2006-2018, T1) leave a residual of sqrt(9.48^2 - (0.54 x 14.32)^2) = 5.5% a year (T0). At 0.728
  that is 4.0% a year, and over 60 sessions 4.0% x sqrt(60/252) = 1.95% (T0). The flag is at two of these, the review
  at three. The book's left tail is fat (PUT's skewness was -2.09, T1), so these will trip more often than a normal
  table says.
- **K.** PUT's alpha, 0.2% a month (T1), is 2.4% a year, 0.0095% a session (T0). A weekly cycle has 5 sessions: 0.048%
  is the whole published premium per cycle, 0.024% half of it. At a $728 strike: $35 and $17 a contract (T0). If costs
  alone take the whole premium, the book cannot win even if the premium is as large as its history. 50 cycles are 100
  trades, the window of the stock bot's rule F. The quoted spreads come from the modified free quotes, a stated limit.
- **X.** Not from a note (T0). Alpaca says its free quotes are "randomized a bit" (S3b, T1). These counts are a
  judgment about how often a fill may fail the check before the book's fills stop being believable.
- **E.** The stock bot's rule E.

**Suspension** means exits only: the open put is bought back at the next decision with a usable quote, nothing new is
sold, and the control holds no shares, until the owner's `resume`.

## The forward test

Modelled on `research/bank/D09-forward-test.md`. Pre-registered here, before any options data exists. Any change to
this plan needs the owner's yes and a dated note.

**What the bot measures live.**

| How often | What |
|---|---|
| Every decision | Fills; the control's re-set; the early-exercise count |
| Every evening | Marks; kill rule A; the fill check (X); the self-check (E) |
| Every cycle | The cycle lead over the control (C); the cycle's costs (K) |
| The week's last session | A summary: the book, its control, SPY, the four neighbours and their controls, costs, clean sessions |

**The cycle lead.** A cycle runs from one sale-session decision to the next. At each boundary the book is all cash: the
close-out has happened and the new sale has not. The book's cycle return is its value at the next boundary divided by
its value at this one, minus 1. The control is valued at the same moments, at the close of SPY's one-minute bar that
contains the buy-back quote's timestamp (the sale quote's, if no put was open; the decision moment, if neither). The
**lead** is the book's cycle return minus the control's. Leads use fills only, never the modified mid marks. If a
boundary decision is missed, that boundary is dropped and the cycle runs on to the next one.

**When it is judged.**
- Only at checkpoints: every 252 sessions from the first live session (planned 2026-12-07; the first checkpoint then
  falls about 2027-12-07 on the exchange calendar). At most ten checkpoints.
- The statistic: the t-statistic of the mean cycle lead, over all completed cycles since the first live session, with
  Newey-West standard errors and the lab's lag rule (`research/CONVENTIONS.md`).
- **The multiple-look correction.** Ten looks give luck ten chances. To keep the chance of a false "proven" at the
  single-look level of a t of 2 (two-sided p 0.0455), each checkpoint needs p at or below 0.00455 (Bonferroni). That is
  a t of 2.84 (T0).
- The neighbours must agree (section "Neighbours").

**How long that takes.** The lead is the put's premium beyond its market exposure. The best published size is PUT's
alpha: 2.4% a year at full size (1986-2018, gross, T1). Its noise is WPUT's residual, 5.5% a year (T0, from T1). This
book is 0.728 of their size, which scales both and leaves their ratio, the information ratio, at 2.4 / 5.5 = 0.44 a
year (T0). A t-statistic grows as that ratio times the square root of the years.

| Premium beyond beta | Years to a t of 2 | Years to a t of 2.84 (ten looks) |
|---|---|---|
| 2.4% a year: PUT's long-run gross alpha | 21 | 42 |
| 1.2% a year: half lost to decay or costs | 83 | 168 |
| 0: Dew-Becker and Giglio's last 15 years | never | never |

All T0. A control re-set to the put's own delta every session removes more market noise than a fixed beta, so the real
noise may be smaller; no note measures it. Even at half the noise (2.75%), the published premium needs about 5 years
to a t of 2 and about 11 years to 2.84 (T0).

**So, plainly: this forward test will not confirm the premium within the owner's horizon** unless the premium is at
least as large as its long-run gross history and the daily control removes about half the noise. What it does well and
fast: it measures the real costs within a year (rule K reads 50 cycles), catches broken plumbing the same evening, and
stops a failing bot by rules fixed today.

**What would change the label.** The bot says UNPROVEN until the owner decides otherwise. He is asked to decide when
one of these happens:
- **Proven** (still paper): a checkpoint finds t at or above 2.84, with the neighbours agreeing.
- **Retire**, any one of:
  - a tombstone condition;
  - a suspension that the owner does not lift;
  - rule K or rule X reaches "owner decides", and he retires it;
  - at any checkpoint, t at or below -2.0: the lead is negative beyond chance (no correction, because stopping is the
    cautious direction);
  - **futility** at the third checkpoint (about three years): t below 0. A premium large enough to reach 2.84 by the
    tenth checkpoint (an information ratio of 0.90 a year) would show t above 0 at the third about 94% of the time
    (T0);
  - the tenth checkpoint passes without proof. The forward test ends as "not shown"; a new card may continue it.

**What would not change anything.**
- A day, a week or a month, in either direction.
- The book trailing SPY. With a beta of about 0.39 it will, whenever SPY rises fast.
- A neighbour doing better. Neighbours describe; they never pick.

## Why it may fail

- **The premium may be gone.** Index option alphas "indistinguishable from zero" for 15 years (Dew-Becker and Giglio,
  T1). The short-term premium "fallen to zero" since Covid (a view reported by Risk.net, attributed to Capstone, T1,
  PRACTITIONER, teaser only). SPX put skew compressed after daily expiries arrived in 2022, by up to 72 bp at 30 days
  (O'Donovan 2026, T1, abstract).
- **Costs.** No published put-writing result is net of costs. Costs cut gross short-volatility returns by 47% across
  34 markets (Fallon, Park and Yu 2015, T1). A short strangle's Sharpe ratio of 1.83 fell to 0.16 after costs and
  margin (Santa-Clara and Saretto, T1). Real funds lagged their own benchmarks, and over 2020-2025 only 14% of 99
  options-based funds beat a beta-matched mix (Asness and Villalon 2025, T1, PRACTITIONER).
- **The quotes.** Alpaca's free quotes are modified. The book's fills could be better or worse than real ones, and the
  fill check is weak.
- **Crashes.** The losses are rare and large: PUT's skewness was -2.09 against -0.81 for the S&P 500 (T1). A 2007-2009
  replay would cost about 18% at this size (rule A). A one-day fall of 20% through an at-the-money put would cost about
  $14,000, 14% of the book, in one session (T0, contract arithmetic).
- **The transplant.** Every pricing study uses SPX options; no opened academic paper prices short-dated SPY options
  (S2, item 10, T1). SPY options are American and settle in shares.
- **The evidence clock.** Decades, at the published premium (the table above).

## t hurdle

**2.0.** The index put-writing premium is a published effect, and this card measures what remains of it: a replication
(CLAUDE.md). With ten yearly looks the per-checkpoint bar is **2.84** (section "The forward test").

## Tombstone

Retire the card when any of these happens:
- SPY's options stop quoting in one-cent steps (SEC Release 34-87681 changed or withdrawn).
- SPY's weekly expiries end, or SPY's options change how they settle (to cash) or their style (to European).
- Alpaca's free indicative feed stops covering SPY options, or the owner withdraws his yes to the data fence.
- A retire condition of the forward test is met.

## Order of work

1. Commit O01 and O02 before anyone opens options data (constitution rule 4).
2. Build the class `cash_secured_put_roll` and its tests: the look-ahead scramble test; the fee arithmetic and daily
   rounding; the strike and expiry rules on hand-made chains, holidays and early closes included; missed decisions and
   assignment; the control's delta against a known Black-Scholes case; the fill check; the self-check.
3. Open the data fence exactly as APPROVED.md, section 2, says (a separate worktree, a test that the trading endpoints
   are still refused, a fast-forward merge at a safe hour).
4. Shadow from the first session the code is ready, planned for 2026-12-07. If it starts later, every date in this card
   counts from the actual first live session. O01's first sale is that week's last session (2026-12-11 if it starts
   on Monday).
5. The forward test as written. There is no lockbox and no clean-room audit of a backtest, because no backtest exists.

## Data and memory

- **Fresh data.** The forward test reads SPY put quotes and SPY prices from the first live session on. No lesson came
  from them. D06, D08, D09 and league-4 came from top-200 stock data, 2016-2026 (`research/bank/spent-data.yaml`). H004
  and H007 came from fund data to 2026-11-20. The stock bot's live record (`live-from-2026-11-30`) is top-200 stocks. I
  did not open `research/reports/` or `research/memory/regimes/`.
- **`post_publication_from` is 2019-01-02**: the first session after the samples of Bondarenko's 2019 study (PUT
  1986-2018, WPUT 2006-2018). Dew-Becker and Giglio's "last 15 years" of near-zero alphas fall partly after that date.
  The forward record starts about eight years later.
- **Lessons that shaped the design, never a number.** D09 (most of its return was market beta) is why the control holds
  the put's exposure. D06 (a rule that trades often must out-earn its spread) is why rule K exists. Rule K's numbers
  come from PUT's published alpha.
- **Graveyard.** No lab rule has sold or bought an option. H010, H021, H033, H015, L01, L11 and L16 owned SPY around
  option events or used hedging flows as a signal. H006 (FOMC days when VIX is high) and H029 (risk-control fund flows)
  do not price options. H001 and H012 (overnight holding of SPY and gold) and D04 and D06 (night winners) are about the
  overnight return of the asset itself, not of an option on it. Nothing rejected is re-proposed.
- **Bank.** B010 (bars up to 15:29:59) set the reference bar. B007 (re-read the clock; a late decision is skipped)
  set the deadline. B016 and B022 set the self-check. W001 (live and stored data differ slightly) and W002 (a decision's
  finish time is logged) apply to this bot too. R003 (hedge D09's market exposure) is an idea for D09. This card
  measures the market exposure with a control; it does not hedge it.
- **The week's card count.** R001 and H037 were this week's cards (BRIEF.md). O01 and O02 make four of six.
