# Options batch 1: the brief (2026-12-04, night)

Written 2026-12-04 at about 20:40 Pacific by the session "options-bot", before any options data was opened. **Paper
only.** Nothing in this batch places an order, opens a trading endpoint, or reads a key.

## What the owner asked for

Friday 2026-12-04, evening, quoted exactly: "the bot that runs daily, there should be a separate one that trades
options based on the most likely to win strategy that we researched. if the research we did doesnt apply to options
then we can redo. id rather do research tonight and tomorrow night and have an options bot ready for monday open, no
need to rush or anything or have a time limit. i just want the best possible options bot, shuffle data, make sure not
to backtest, all of the rules and stuff."

He likes short holds: selling "when theres a profit, or when the loss is only going to get worse".

## How this batch reads "make sure not to backtest"

- The rules are chosen from published research and frozen in a committed card **before any options data is opened**.
- Any history Alpaca offers is used once, only to replay the frozen rules as an implementation check (fills, expiry,
  assignment, marks). It is reported as that, and the rules are never changed because of it.
- The evidence is the forward record in shadow, against a coin-flip control. The bot is labelled **UNPROVEN**.
- Shuffling stays where the lab already uses it: the coin-flip twins and the look-ahead scramble test.

## Where the lab starts

- **None of the lab's researched rules carries over to options.** D09 (the shadow stock bot) is UNPROVEN and failed
  two fresh tests; H004 and H007 trade about 12 times a year in funds. Wrapping either in options adds costs and time
  decay, not edge. This batch therefore starts from the options literature itself.
- **The lab has no options data.** It has daily bars for 21 funds (SPY, QQQ, IWM, DIA, EFA, EEM, the nine sector
  funds, TLT, IEF, SHY, LQD, HYG, GLD), Cboe's VIX, the T-bill yield, one-minute bars for the 21 funds since 2016
  (Alpaca), and daily bars for S&P 500 stocks since 2016.
- **Graveyard entries that touch options** (none sells or buys an option): H010 (own SPY in option-expiration week),
  H021 (the monthly expiration morning), H033 (VIX settlement Wednesdays), all rejected; the earlier note
  `research/papers/2026-11-29-options-pinning-and-dealer-gamma.md` (pinning, dealer gamma, 0DTE and volatility).
  Do not repeat that note; build on it.
- **The week's card count.** The ledger shows R001 (2026-12-01) and H037 (2026-12-04) this week: two of six. This
  batch may write at most two cards, O01 and O02.

## Hard limits the cards must respect

- **Paper and shadow only.** One decision a day at a fixed New York time, using only data available then.
- **Fully cash-secured, no leverage.** The account holds, in cash, everything the position could have to pay at the
  worst outcome the structure allows. For a short put that means strike x 100 x contracts. No naked calls, no margin.
- **Whole contracts.** An option contract is 100 shares. At about $680 to $720 a share, one SPY or one XSP contract
  is about $70,000 of exposure; one IWM contract about $24,000; one QQQ contract about $60,000. The stock bot's
  pretend capital is $10,000. Whichever structure is chosen, the card must say what pretend capital it uses and why.
- **Conservative fills.** Sell at the bid, buy at the ask, plus the fees a retail account really pays.
- **Data from Alpaca's market-data host only**, and only after the owner's yes to open the lab's data fence to the
  options market-data endpoints (`qlab/data/minute.py`, `_PATH`). Never a trading endpoint.

## The scouts (each writes one or two notes in `research/papers/`, dated 2026-12-04, name starting `options-`)

**Before anything else, every scout reads:** `CLAUDE.md` (the constitution), `STRATEGY_REGISTRY.md` (the graveyard),
`research/memory/README.md` and `research/memory/lessons.yaml` (not the `regimes/` folder), this brief, and
`research/papers/2026-11-29-options-pinning-and-dealer-gamma.md`. Name the ids checked at the top of each note.
Do not open `research/reports/` or `research/memory/regimes/`.

- **S1, selling options.** Which option-selling strategies show positive returns after realistic costs, out of
  sample, for a small trader: index put-writing and buy-writing (Cboe PUT, the weekly WPUT and its relatives, BXM and
  its out-of-the-money versions), covered calls, put spreads and other defined-risk structures, strike choice (at the
  money against out of the money by delta) and expiry choice (monthly, weekly, daily), index against single-stock
  options, how the premium held up after the papers' samples and after 2018, the worst drawdowns, and the funds
  launched to capture it and what became of them.
- **S2, short-dated options, buying, and exits.** 0DTE and weekly options (pricing, who wins, after costs); retail
  option buyers' outcomes; and exit rules for options (take profit at a share of the credit, stop at a multiple of
  the credit, time exits such as 21 days to expiry, rolling), with Kaminski and Lo (2014) on stops. Say plainly
  whether any independent evidence supports managing options early, and whether short-term buying loses on average.
- **S3, costs and data.** (b) Real bid-ask costs on SPY, QQQ and IWM options against single-stock options (quoted
  and effective, by moneyness and days to expiry) and the fees a retail account pays. (c) Alpaca's options
  market-data API, **from Alpaca's own documentation only**: endpoints and their host, how far history goes, the free
  (indicative) and paid (OPRA) feeds and what "indicative" means, delays, rate limits, whether index options (SPX,
  XSP) are offered, greeks and implied volatility in snapshots, how contracts are listed (and on which host), and the
  size of a realistic download.

Scouts record facts and verdicts (ALIVE, WEAKENED, CONTESTED, DEAD). They do not recommend parameters.

## Then the mechanism analyst (no web, no data)

At most two cards, `research/drafts/options-1/O01-*.md` and `O02-*.md`, from the notes alone. Each card states:
- the mechanism (who pays whom, and why it persists), and the falsifiable prediction;
- exact rules: underlying, strike by delta or percent out of the money, expiry, entry day and New York time, fully
  cash-secured size with no leverage, pretend capital, and the exits (take-profit, stop-loss, time exit, roll),
  with what happens at expiry, on assignment and on early exercise;
- its coin-flip control (what it holds, and what claim the comparison tests);
- four neighbours, declared now;
- kill rules (stop rules that suspend it), in numbers;
- what forward evidence would count, and by when, with the arithmetic of how long that takes;
- the evidence tier of every number it quotes.

The owner's short-hold preference is to be judged honestly: if the evidence says short-term option buying loses on
average, or that early exits are no edge, the card says so and uses the best-supported structure.
