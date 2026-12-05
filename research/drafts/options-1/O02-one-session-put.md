---
id: O02
title: Each session at 15:45, sell an at-the-money SPY put that expires at the next session, fully cash-secured, and buy it back at 15:45 on that session
family: volatility_risk_premium
status: DRAFT
novelty: intersection
engine: options
strategy: cash_secured_put_roll
params:
  underlying: SPY
  moneyness: 0.0
  expiry: next_session
  max_expiry_calendar_days: 5
  sale_sessions: every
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
t_hurdle: 3.0
drafted: '2026-12-04'
post_publication_from: '2019-01-02'
universe: SPY standard puts (OCC root SPY, 100 shares a contract)
scored_pre_lockbox: none
scored_lockbox: none
forward_from: '2026-12-07'
checkpoint_sessions: 252
checkpoints_max: 10
checkpoint_t: 3.64
benchmarks:
- SPY
neighbors:
- label: strike 1% below SPY's price
  params:
    moneyness: 0.01
- label: strike 2% below SPY's price
  params:
    moneyness: 0.02
- label: the put expiring two sessions ahead, sold every other session
  params:
    expiry: second_session
    max_expiry_calendar_days: 7
- label: no sale before a weekend or a holiday
  params:
    sale_sessions: single_night
sources:
- Muravyev & Ni (2020), JFE 136(1) (delta-hedged S&P 500 options lose buyers 1% overnight and gain them 0.3% by day)
- Dew-Becker, Giglio, Le & Rodriguez (2017), JFE 123(2) (only short-lived variance is priced)
- Andries, Eisenbach, Kahn & Schmalz, NY Fed Staff Report 736, revised 2025 (the price of variance risk falls with maturity)
- Jones & Shemesh (2018), JF 73(2) (option returns are lower over non-trading periods)
- O'Donovan (2026), CityU working paper (customer put buying concentrated at 0-2 days; put skew compressed after 2022)
- Vilkov (2023), SSRN 4641356, via CXO; Chong (2026 summary), SSRN 4933153 (same-day premium tiny or not exploitable after costs)
- MIAX alert, 14 Nov 2022 (SPY expiries on Tuesdays and Thursdays, so every weekday)
- Bondarenko (2016, 2019), via Cboe and CXO (WPUT, the closest published record; PRACTITIONER-funded)
- Early Retirement Now (2025), live record of one-session SPX puts, n = 1 (PRACTITIONER); Wysocki (2025), arXiv 2508.16598
- Bryzgalova, Pavlova & Sikorskaya (2023), JF 78(6); SEC Release 34-87681; Alpaca fee schedule and market-data docs (PRACTITIONER)
memory_checked: [H001, H006, H010, H012, H015, H021, H029, H033, L01, L11, L16, D04, D06, D08, D09, R001, R003, E001, H004, H007, H037, B007, B010, B016, B022, W001, W002, league-4, h004_month_end_rebalancing_flow_v1]
---

> Drafted Friday 2026-12-04, about 22:00 Pacific, by the mechanism analyst of options batch 1
> (`research/drafts/options-1/BRIEF.md`), from the literature notes alone. Nobody had opened any options data.
> **PAPER and SHADOW only**: no order is ever sent. The bot built from this card is labelled **UNPROVEN**. It is judged
> only forward, against its control. The rules are fixed now; a changed rule is a new card with a new id.
>
> This card shares its machinery with O01 (`O01-weekly-cash-secured-put.md`): the instrument, the decision's inputs,
> fills and fees, the fill check, the control's formula, marks, records and the self-check. Where a rule below says
> "as O01", it means O01's text word for word. Every difference is written out here.
>
> Notes: S1 to S3b as in O01. **Evidence tiers**: T1 published (from the notes), T0 my arithmetic or my choice, T5 live
> market data. No number here is T2 to T4.

## Words used

As O01, plus:
- **One-session put.** A put sold today that expires at the next session's close. Traders call it "1DTE" (one day to
  expiry). **0DTE** means an option traded on its own expiry day.
- **Overnight.** From one session's close to the next session's open. **Intraday.** From the open to the close.
- **Variance premium.** The amount by which an option's implied variance exceeds the variance the market then shows. It
  is what option sellers are paid, on average, for carrying volatility risk.
- **Cycle.** Here, one session: from one decision to the next.

## Mechanism

**Who pays whom.**
- Buyers of short-dated index puts. Customers' net put buying is concentrated at 0 to 2 days to expiry (O'Donovan 2026,
  T1, abstract). Retail traders prefer cheap, short-dated options and lose money on them on average (Bryzgalova et al.
  2023, T1).
- They pay most where variance is short-lived. Over 1996-2014 only short-lived, unexpected variance was priced; hedging
  news about variance further out was about free (Dew-Becker et al. 2017, T1). The price of variance risk falls as
  maturity lengthens, and is higher in stress (Andries et al., T1). So per unit of time the premium is largest at the
  shortest maturities.
- They pay mostly for the night. Delta-hedged S&P 500 index options returned -0.7% a day to their buyers on average:
  -1% overnight and +0.3% during the trading day, at every maturity and moneyness (Muravyev and Ni 2020, T1, abstract).
  Option prices do not reflect that the market's variance arrives mostly while it is open. Option returns are also
  lower over weekends and holidays (Jones and Shemesh 2018, T1), though the working paper found little of this in S&P
  500 index options (via CXO, T1).

**Why it persists.** Muravyev and Ni, and Jones and Shemesh, read it as mispricing that persists, not as pay for risk
(T1). A dealer who is short options overnight cannot hedge while the market is closed, which may be part of why it
persists (T0, my reading). Costs keep outsiders out: lesson D06 (a rule that trades often must out-earn its spread)
applies with full force to a sale every session.

**Why SPY, every session.** SPY has had an expiry every weekday since 15 and 17 November 2022 (MIAX alert, T1). So
every session a put can be sold that lives exactly one night and most of one trading day.

**What the hold is.** A put sold at 15:45 and bought back at 15:45 on the next session holds the last 15 minutes of
today's session, the night, and the next session up to 15:45. With one decision a day the night cannot be held alone.
The book therefore earns the night (the paid part) and gives some of it back during the next day (when, on average,
buyers gained).

**What the book really is.** As in O01: about half an index position, delta about 0.5 at the money, plus the premium.
The control holds the same exposure.

## Originality

**An intersection of two documented effects.** (1) The variance premium is concentrated at the shortest maturities
(Dew-Becker et al. 2017; Andries et al.). (2) Option sellers' gains arrive overnight (Muravyev and Ni 2020). SPY's
daily expiries since 2022 make a one-night sale possible every session.

No opened source tests this rule. No academic paper the scouts opened prices short-dated SPY options; every pricing
study uses SPX or SPXW (S2, item 10, T1). No opened source re-tests Muravyev and Ni on data after daily expiries began
(S2, T1). The closest evidence is one trader's live record of one-session SPX puts sold near the close (77.3% of premium
kept in 2024, with overnight puts bringing two thirds of his earnings; Early Retirement Now, T1, PRACTITIONER, n = 1)
and a one-year preprint test (Wysocki 2025, T1). So this card is **new**, with a hurdle of 3.0.

**Graveyard.** H001 (hold SPY overnight only) and H012 (hold gold overnight only) were rejected. They earned the
overnight move of the asset itself. This card sells the overnight part of an option's price, a different asset and a
different mechanism, so it is not a rescue of either. D04 and D06 (night winners in stocks) are the same distinction.
For the option entries (H010, H021, H033, H015, L01, L11, L16), see O01.

## Prediction

From the first live session (planned for 2026-12-07) on, selling an at-the-money SPY put that expires at the next
session, at 15:45 each session, fully cash-secured, and buying it back at 15:45 on its expiry session, earns more per
cycle, after the bid-ask spread and fees, than a control that holds the put's delta in SPY shares and the rest in
T-bills.

It fails if the lead is negative with a t-statistic of -2 or below at a checkpoint.

## What was not chosen, and why

O01's list applies: no covered calls, no spreads, no single-stock options, no option buying, no XSP, no filters. Also:
- **The weekly put.** That is O01. The two cards run side by side, each against its own control.
- **Same-day (0DTE) puts sold during the day.** They hold no night. Their premium is "positive but tiny" (Vilkov 2023,
  T1) and not exploitable after costs (Chong, T1); verdict CONTESTED (S2).
- **An overnight-only hold** (sell near the close, buy back after the open). It would isolate Muravyev and Ni's night,
  but it needs two decisions a day. The brief allows one.
- **Far out-of-the-money one-session puts.** At 5% out of the money one trader's median SPX premium was $0.10 (T1,
  PRACTITIONER). SPY is about a tenth of the index, so that is about one cent on SPY (T0): no room above the tick.
- **Early exits.** With one decision a day there is no moment between the sale and the close-out at which to exit.
  The owner's short hold is the design itself: every bet ends at the next decision.

## Rules

**1. Instrument.** As O01, rule 1: standard SPY puts only (OCC root exactly `SPY`, 100 shares a contract).

**2. One decision a session, at a fixed time.** As O01, rule 2 (with its clarification of 2026-12-05 on the decision moment): 15:45:00 New York (12:45:00 on a 13:00 early close),
deadline 15:55:00 (12:55:00), the same inputs and nothing else. The reference price is the close of SPY's one-minute
bar that ends at 15:30:00 (12:30:00). The chain snapshot covers expiry dates from today to the expiry chosen by rule 5,
strikes from 0.93 to 1.01 times the reference price.

**3. The steps at every decision, in this order.**
1. **Close-out.** If the open put expires today, buy it back at the ask.
2. **Sale.** If no put is open now, sell n puts at the bid (strike rule 4, expiry rule 5, size rule 6). Every session
   is a sale session.
3. **Control.** Re-set the control to the delta of the put now open (section "The coin-flip twin").
4. **Record.**

**4. Strike.** As O01, rule 4: target = reference price x (1 - moneyness), with moneyness 0 for the baseline. Take the
highest listed strike at or below the target. If no listed strike lies within 1% below the target, fail closed.

**5. Expiry.** The earliest listed expiry date after today. Normally that is the next session. Across a weekend or a
holiday it is the next session after the closure (for example, Friday's sale expires on Monday). If that date is more
than 5 calendar days after today, fail closed. If a holiday removes the next session's expiry, the earliest later
listed one is used, and the book holds it through any session in between, closing it out on its own expiry session.

**6. Size and capital.** As O01, rule 6: $100,000 of pretend capital; n = the whole-number part of cash / (100 x
strike), cash measured after step 1 and before the new premium; whole contracts; fully cash-secured; no margin; T-bill
interest on all cash. At SPY's $728.08 close of 2026-12-04 (T5) one contract needs $72,800 (T0). **A real version needs
about $73,000 in cash for every contract.**

**7. Fills and fees.** As O01, rule 7: sell at the stored bid, buy at the stored ask, with the same usable-quote test,
the same fee table and daily rounding, and the same fill check against the contract's delayed trades. Here a sale and
a buy-back happen at the same decision every session.
- Example (T0): buying back one put and selling one at $2.75 pays $0.03 + $0.05 + $0.01 + $0.01 + $0 = $0.10 in 2026,
  and $0.11 in 2027.
- Alpaca's free quotes are modified (S3b, T1). The fill check catches only gross errors.

**8. Exits.**
- **Take-profit: none. Stop-loss: none.** The reasons are as O01, rule 8 (take-profit CONTESTED, stops DEAD as a source
  of return, S2). There is also no decision between the sale and the close-out at which one could act.
- **Time exit.** Every put is bought back at 15:45 on its expiry session, 15 minutes before it expires. So the book is
  never assigned in the normal case and never needs cash for two puts.
- **Roll.** At the same decision the next one-session put is sold.
- **The owner's preference for short holds** is the design itself: the shortest hold the evidence supports, one night
  and one trading day, short because the expiry is short (S2's reading).

**9. What the book earns, session by session.** A put sold at the decision of session t and bought back at the
decision of session t+1 earns its price change from the sale fill to the buy-back fill. That is the last 15 minutes of
session t, the night (or the weekend or holiday), and session t+1 up to 15:45. All cash earns the T-bill rate every
night.

**10. Expiry, assignment, missed decisions, early closes, early assignment.** As O01, rule 10, with one difference.
After a missed decision, the open put expires at that session's close: it is assigned if SPY's official close is below
the strike by at least $0.01, and the shares are sold at the next official open with 1.5 bp of cost. The **next
decision that runs on time sells as usual**. That is the normal schedule, not a chase. Early closes, early assignment
(none simulated; the count of bids below intrinsic value is reported) and corporate actions are as O01.

**11. Fail closed.** As O01, rule 11, plus rule 5's 5-day limit. A failed sale costs one session in T-bills.

**12. Marks, records and the self-check.** As O01, rule 12. Because every put is closed at the next decision, the 16:20
mark covers only the put sold that day.

## When each input is known

As O01's table. The decision reads SPY's one-minute bars ending by 15:30 (15 minutes old at 15:45), one chain snapshot
whose quotes are stamped at most 20 minutes before the decision moment (the moment and its 5-second allowance as
O01, rule 2 and its clarification of 2026-12-05), the previous session's T-bill rate, the ledger
and the calendar. The control's SPY price, the fill-check trades and the marks are read after the decision and never
feed it. The class must pass the look-ahead test before its first live session.

## The coin-flip twin: a control with the same market exposure

As O01's section of the same name, word for word:
- SPY shares equal to the open put's Black-Scholes delta x 100 x n, re-set at every decision, the rest in T-bills;
- sigma from the stored quote's mid; S from SPY's one-minute bar containing the quote's timestamp; r the T-bill rate;
  q = 1.0% a year (SPY's measured trailing yield, O01); T in calendar days to the expiry session's close, divided by 365;
- trades at half a cent a share each side; dividends credited; fractional shares.

**What the comparison tests.** Whether the one-session put's premium beyond its market exposure is larger than its
spread and fees. That is close to the delta-hedged seller's return that Muravyev and Ni measure, here net of costs and
re-hedged once a day.

**What it does not test.** Whether the book beats SPY (beta about 0.36: delta near 0.5 x 0.728, T0). Whether the night
alone is paid: the hold includes most of a trading day. Whether real fills match Alpaca's modified quotes.

**No randomized twin**, for O01's reasons.

## Baseline parameters and why

- **SPY, at the money, 15:45, the reference bar at 15:30, quotes up to 20 minutes old, $100,000, q = 1.0%, half a cent
  for the control:** as O01. At the money also gives the largest premium in dollars, which matters most when the
  premium is small next to a penny spread (Bryzgalova et al.: percent spreads are smallest near the money, T1).
- **Expiring at the next session.** The shortest maturity that still holds a night. The premium per unit of time is
  largest at the shortest maturities (Dew-Becker et al. 2017; Andries et al.; T1).
- **Every session.** About 250 cycles a year (T0), so costs and plumbing are measured fast.
- **The 5-day limit on rule 5.** Not from a note (T0). The longest normal gap between sessions is a four-day weekend.

## Neighbours (four, declared now)

Silent shadow books of $100,000, each with its own control, under the same rules except the change named. The kill
rules do not apply to them; only the card's retirement ends them. They are never used to pick a winner, and no
neighbour can become the bot.

1. **Strike 1% below SPY's price** (`moneyness: 0.01`). About one session's standard deviation at 15% a year (T0:
   15% / sqrt(252) = 0.95%). "Moderately below the money" (Israelov and Tummala 2017, T1).
2. **Strike 2% below SPY's price** (`moneyness: 0.02`). A put worth a few cents (T0). It shows whether cheap
   one-session puts are all costs: spreads are largest in percent out of the money (Bryzgalova et al. 2023, T1).
3. **The put expiring two sessions ahead** (`expiry: second_session`, `max_expiry_calendar_days: 7`). The
   second-earliest listed expiry after today. It is sold only when no put is open, so every other session, and closed
   out at 15:45 on its expiry session. This is one step longer in maturity, on the side O01 does not cover.
4. **No sale before a weekend or a holiday** (`sale_sessions: single_night`). A put is sold only on a session whose next
   session is the next calendar day. So every bet spans one ordinary weekday night. Its difference from the baseline
   describes what weekend and holiday nights add (Jones and Shemesh, T1).

**How they count.** At a checkpoint the baseline's record counts only if the median of the four neighbours' leads per
year over their own controls is positive and at least half the baseline's (gate G7, transplanted).

## Expected trades, costs and feasibility

- **Trades.** About 250 sales and 250 buy-backs a year (T0), one contract each.
- **Premium.** At an assumed 15% implied volatility, a one-session at-the-money put is worth about 0.4 x price x
  volatility x sqrt(1/252) = $2.75 a share, $275 a contract (T0).
- **Costs a cycle.** With one-cent quotes on both trades: $0.50 + $0.50 + $0.10 = $1.10 a contract (T0). With two-cent
  quotes: $2.10 (T0). No source measures SPY's one-session spreads (S3a, verdict CONTESTED, T1).
- **Costs against the premium. This is the card's central risk.** No note gives the one-session premium for SPY. Two
  readings bracket it:
  - At PUT's alpha per session (2.4% a year / 252 = 0.0095% of the notional, T1 and T0), the premium beyond beta is
    about $6.93 a contract a cycle (T0). One-cent quotes take about a sixth of it; four-cent quotes ($4.10) about 60%.
  - At Muravyev and Ni's average across maturities, 0.7% of the option's price a day (T1), it is about $1.93 a cycle
    (T0). One-cent quotes take 57% of it; two-cent quotes take all of it and more.
  - Short maturities pay more per unit of time (Dew-Becker et al.; Andries et al.; T1), which favours the first
    reading. The same-day premium is "positive but tiny" (Vilkov, T1), which warns against it.
  - Either way the book can win only if SPY's one-session puts usually quote about a cent wide. Lesson D06 applies.
- **The lab's three-times-costs check** (MASTER-PROMPT, section 6). About 6 times at one-cent quotes under the first
  reading; under 2 times under the second (T0). That is a stated risk, not a reason to change the rule.
- **Data and feasibility.** As O01: free indicative quotes, the data fence's yes recorded (APPROVED.md, section 2), no
  history needed. No history can be evidence (O01).

## Kill rules

The same table and the same meanings as O01 (section "Kill rules"). Rules A, C, X, E and F have the same numbers.
Rule K is scaled to one session.

| Rule | What | Flag (Discord warning) | Owner decides | Suspends (exits only) |
|---|---|---|---|---|
| A | Fall from the peak of the book's daily marked value, counted from the start or from the owner's last restart | 9% | 18% | 27% |
| C | The book's lead over its control, summed over the cycles that ended in the last 60 / 252 sessions | behind by 4% / 8% | behind by 6% / 12% | |
| K | Costs per cycle (half the quoted spread at the sale + half at the buy-back + fees) divided by the notional; median of the latest 50 cycles, from the 50th cycle on | above 0.0048% a cycle | above 0.0095% a cycle: the owner decides on retiring | |
| X | Fill check: of the latest 100 checked fills, the number that failed | more than 10 | more than 25 | |
| E | Plumbing: a skipped, late, chased or fail-closed decision; a missing mark; a failed fill-check read; a self-check difference | the session is not clean | | |
| F | A tombstone condition, or a retire condition of the forward test | | the owner decides on retiring | yes |

**Where the numbers come from.**
- **A and C.** From WPUT, the closest published record: weekly, at the money, cash-secured (O01 gives the arithmetic).
  No published record exists for a one-session put. As a check, a normal approximation gives a one-session at-the-money
  put's lead a noise of about 4.5% of the notional a year (T0: 0.30 x 0.95% a session x sqrt(252)), close to WPUT's
  5.5%.
- **K.** PUT's alpha per session: 0.0095% of the notional is the whole published premium for one cycle, 0.0048% half of
  it (T1 and T0). At a $728 strike that is $6.93 and $3.47 a contract (T0). 50 cycles are 100 trades, about ten weeks.
- **X and E.** As O01.

**Gap risk is real.** On 5 August 2024 a 3.66% opening gap erased four to five months of one trader's put income
within the day (Early Retirement Now, T1, PRACTITIONER, n = 1). This book holds a night every session.

## The forward test

As O01's section of the same name (`research/bank/D09-forward-test.md` is the model), with these differences:
- **A cycle is one session.** Each decision is a boundary, so there are about 250 cycle leads a year.
- **The bar is higher.** The single-look hurdle is a t of 3.0 (two-sided p 0.0027). Ten yearly looks need p at or below
  0.00027 at each checkpoint (Bonferroni): a **t of 3.64** (T0).
- Checkpoints every 252 sessions from the first live session (planned 2026-12-07, so the first checkpoint about
  2027-12-07), at most ten. The t-statistic of the mean cycle lead, with Newey-West errors and the lab's lag rule. The
  neighbours must agree.

**How long that takes.** No note gives a published alpha for one-session SPY puts. Two estimates:

1. **If the lead had PUT's information ratio** (0.44 a year, T0, from O01): about 21 years to a t of 2, 47 years to 3,
   and 69 years to 3.64 (T0).
2. **From the size of the one-session premium.** Let p be how far the put's implied volatility exceeds the volatility
   SPY then shows (p = implied / realized - 1). A normal approximation (T0) gives the lead a mean of 0.40 x S x sigma x
   p a cycle and a noise of 0.30 x S x sigma a cycle, with sigma one session's volatility. So its information ratio is
   about 1.32 x p a session before costs. One-cent quotes take about 0.005 off it (T0).

| p | Years to a t of 2 | Years to a t of 3.64 (ten looks) |
|---|---|---|
| 0.10 | about 1 | about 3 |
| 0.05 | about 4 | about 14 |
| 0.02 | about 35 | about 117 |
| 0 | never (costs make the lead negative) | never |

All T0. For 30-day S&P 500 options p averaged about 0.28 over 1990-2018 (19.3 / 15.1 - 1, T1 and T0). That would prove
the card in under half a year, which is not believable: real tails are much fatter than normal, and the same-day
premium was "positive but tiny" (Vilkov, T1). Both point to the lower rows.

**So, plainly:** this card could be proven within the ten checkpoints only if its one-session premium is large: p of
about 0.06 or more, with one-cent quotes (T0). Otherwise the test runs out first. Costs show within weeks (rule K reads
50 cycles, about ten weeks). Plumbing shows the same evening.

**What would change the label.** The bot says UNPROVEN until the owner decides otherwise.
- **Proven** (still paper): a checkpoint finds t at or above 3.64, with the neighbours agreeing.
- **Retire**, any one of:
  - a tombstone condition;
  - a suspension the owner does not lift;
  - rule K or rule X reaches "owner decides", and he retires it;
  - at any checkpoint, t at or below -2.0;
  - **futility** at the third checkpoint: t below 0. A premium large enough to reach 3.64 by the tenth checkpoint (an
    information ratio of 1.15 a year) would show t above 0 at the third about 98% of the time (T0);
  - the tenth checkpoint passes without proof ("not shown").
- **What would not change anything:** a day, a week or a month; the book trailing SPY; a neighbour doing better.

## Why it may fail

- **Costs against a small premium** (above). Two spreads every session. A one-cent widening of SPY's one-session quotes
  costs about $1 a contract a cycle, about $250 a year, 0.34% of the notional (T0).
- **The night may no longer be paid.** Muravyev and Ni's sample predates daily SPX expiries (their article was in press
  by December 2018; T0, inference), and no opened source re-tests it after 2022 (S2, T1). SPX put skew compressed after
  2022 (O'Donovan, T1). The short-term premium may have been zero since Covid (Risk.net, attributed to Capstone, T1,
  PRACTITIONER, teaser only). Option alphas have been near zero for 15 years (Dew-Becker and Giglio, T1).
- **The day gives some of it back.** The hold includes most of a trading day, when buyers gained 0.3% a day on average
  (Muravyev and Ni, T1).
- **Gaps.** The book holds a night every session, and loses like about half an index position below the strike (T0).
- **SPY specifics.** Every pricing study the scouts opened uses SPX; none prices short-dated SPY options (S2, T1). No
  measured spreads exist for SPY's one-session puts (S3a, T1).
- **The quotes.** Alpaca's free quotes are modified, and possibly 15 minutes late (S3b, T1). For an option with one day
  left, 15 minutes is a large share of its life. The fill check is weak.

## t hurdle

**3.0.** No published study tests this rule; it combines two documented effects into a new one (CLAUDE.md: 3.0 for
anything new). With ten yearly looks the per-checkpoint bar is **3.64**.

## Tombstone

Retire the card when any of these happens:
- SPY loses its every-weekday expiries, or SPY's options stop quoting in one-cent steps, or change settlement or style.
- Alpaca's free indicative feed stops covering SPY options, or the owner withdraws his yes to the data fence.
- A retire condition of the forward test is met.

## Order of work

As O01: commit both cards before anyone opens options data, build and test the shared class, open the data fence as
APPROVED.md says, then run in shadow from the first session the code is ready (planned 2026-12-07). O02's first sale is
that session's own decision. If the start is later, every date here counts from the actual first live session.

## Data and memory

As O01: the forward data (SPY put quotes and SPY prices from the first live session on) is fresh, since no lesson came
from it. D09 shaped the control, and D06 shaped rule K and this card's attention to costs; neither set a number. No
rejected idea is re-proposed (section "Originality").

- **`post_publication_from`.** Muravyev and Ni's sample end is not in the notes. Their article's identifier
  (10.1016/j.jfineco.2018.12.006) suggests it was in press by December 2018, so its sample ends before 2019 (T0,
  inference). The date that matters more is SPY's first Tuesday and Thursday expiries, 15 and 17 November 2022 (T1).
  The forward record starts after both.
- **The week's card count.** O01 and O02 together make four of the week's six.
