---
id: H017
title: Own SPY from a close below its lower Bollinger band until a close back at the middle line
family: liquidity_provision
status: CARD
novelty: transplant
strategy: band_reversion
params:
  symbol: SPY
  length: 20
  k: 2.0
  timing: close
'null': shift
t_hurdle: 3.0
registered: '2026-11-28'
neighbors:
- label: enter and exit at the next open (strict)
  params:
    timing: open
- label: lower band at 1.5 standard deviations
  params:
    k: 1.5
- label: QQQ
  params:
    symbol: QQQ
post_publication_from: '2007-01-01'
sources:
- Lento, Gradojevic & Wright (2007), Applied Financial Economics Letters 3(4)
- Leung & Chong (2003), Applied Economics Letters 10(6)
- Leeds (2013), arXiv 1212.4890 (preprint)
- Hsu & Kuan (2005), Journal of Financial Econometrics 3(4)
- Bajgrowicz & Scaillet (2012), JFE 106(3)
- Nagel (2012), RFS 25(7)
- EdgeTools on TradingView (undated), practitioner backtest, conflicting figures
---

## Why this card exists
The owner asked for a test of his idea in his own words: with Bollinger Bands, "if the price goes out of the
range, it comes back eventually". This card tests that claim on one fund, SPY, as he would draw it on a chart.
It is meant to be a faithful test, not a flattering one.

## Originality
Transplant. The only peer-reviewed tests of Bollinger Bands in the lab's notes are two short letters (Leung
and Chong 2003; Lento, Gradojevic and Wright 2007). Their markets are UNVERIFIED in the notes (a secondary
mirror says the DJIA and currencies). Lento et al. report that the contrarian use (buy at the lower band) does
better than the trend use. The notes found no peer-reviewed test of a lower-band fade on a US index ETF with
costs after 2010. So this card moves a weakly documented contrarian rule to SPY, traded only in the auctions,
with costs. That is a thin claim to novelty, and the card says so: the rule is the owner's, not the lab's
discovery.

## Mechanism
Who is on the other side: sellers in a hurry. When the market drops fast, some holders must sell whatever the
price: funds that cut risk when volatility rises, accounts meeting margin calls, stop-loss orders. Buying from
them supplies liquidity, and the buyer is paid by a temporary discount that fades as the selling ends (Nagel
2012, via the 2026-11-21 note, entry 5). The discount is largest when the people who normally absorb selling
are short of capital, which is also when the fall is largest relative to recent moves.

Why they would persist: forced sellers cannot wait, and liquidity providers have the least capital exactly when
the selling is heaviest.

How the band fits: the lower band is the 20-session average minus two standard deviations of the last 20
closes. A close below it is a fall that is large compared with the market's own recent range. If the
liquidity story is right, such a fall is more often noise than news, and part of it should come back.

## Prediction
When SPY closes below its lower band (20 sessions, 2 standard deviations), SPY held from that close until the
first close at or above the band's middle line earns more, after costs and in excess of the T-bill rate, than
SPY held for trades of the same lengths placed at other times. The excess is more than the plain exposure to
SPY explains.

Note what this does not test. "Price comes back to the middle line" is almost always true in the end, because
the middle line is a moving average: it falls toward the price as well as the price rising toward it. A rule
that waits for the touch will show a very high share of "successful" trades whether or not any edge exists.
So the share of trades that touched the line is reported but decides nothing. Only returns decide.

## Rules
Parameters of `band_reversion`:
- `symbol`: the fund traded (SPY).
- `length`: the number of sessions in the band window, the current session included (20).
- `k`: how many standard deviations below the average the lower band sits (2.0).
- `timing`: `close` means each decision made at a close is traded in that same closing auction (near-close);
  `open` means it is traded in the next opening auction (strict).

The band at the close of session t. Take the adjusted closes of sessions t-19 to t (20 values, session t
included). Middle line M[t] = their simple average. S[t] = their population standard deviation (divide by 20,
not 19). Lower band L[t] = M[t] - k x S[t]. Adjusted close means the total-return adjusted close of
`research/CONVENTIONS.md`, so an ex-dividend drop is not counted as a fall. The upper band is not used.

The state after the close of session t, on or off:
- If the state after t-1 was off: it turns on when close[t] < L[t]. Otherwise it stays off.
- If the state after t-1 was on: it turns off when close[t] >= M[t]. Otherwise it stays on.
- A second close below the band while the state is on changes nothing: no second purchase, no added size.
- There is no stop-loss and no time limit. A position stays open until a close at or above the middle line.
- A close below the band and a close at or above the middle line cannot happen on the same session (the band is
  below the line), so an exit and a new entry never fall on the same close.

Segments earned, with timing `close` (baseline, near-close). Let t be the close that turns the state on and t'
the close that turns it off. The fund is bought in the closing auction of t and sold in the closing auction of
t'. Returns earned: night[t+1], day[t+1], night[t+2], ..., night[t'], day[t']. In engine terms: the weight of
night[s] and of day[s] both equal the state after the close of s-1. A trade can be as short as one session
(night[t+1] and day[t+1]) when the very next close is back at the line.

Segments earned, with timing `open` (strict neighbour). The fund is bought in the opening auction of t+1 and
sold in the opening auction of t'+1. Returns earned: day[t+1], night[t+2], day[t+2], ..., night[t'+1]. In
engine terms: the weight of day[s] equals the state after the close of s-1, and the weight of night[s] equals
the state after the close of s-2 (it is the same position carried through the close of s-1, with no order).

Start of the data. The test starts on the fund's first date (SPY 1993-01-29; QQQ 1999-03-10 for its neighbour).
No state exists until 20 adjusted closes are available; before that the state is off and the bot holds cash.
The first possible signal is the 20th session of the test.

Missing values. If any of the 20 closes in the window, or the current close, is missing, the state is carried
unchanged from the previous session: no entry, no exit, no order. Validated data should never have such a gap;
if the backtester meets one it logs the date. In live trading the tick fails closed in the same way.

End of the test. A position still open on the last pre-lockbox session (2021-12-31) is marked to that close
and pays no exit cost, as `CONVENTIONS.md` says.

Position size: 100% of the bot's capital in the fund while the state is on; cash otherwise.

Near-close declaration (timing `close` only). The class sets `near_close_proxy = True`. The live order uses
the SPY price a few minutes before the close as a stand-in for close[t] in M[t], S[t] and L[t]. The order must
be sent before the broker's closing-auction cutoff (Alpaca rejects closing-auction orders from 15:50 New York
time, per MASTER-PROMPT section 12; the NYSE's own cutoff is UNVERIFIED in the notes). The backtest uses the
official close for both the decision and the fill. Only closes are read: no high, low or volume, so the only
stand-in needed is the closing price.

## When each input is known
- Adjusted closes of t-19 to t-1: known since the earlier closes.
- Close of t: with timing `close`, approximated by the price a few minutes before the close of t; with timing
  `open`, the official close, known after 16:00 (13:00 on early-close days), used for the order at the next
  open.
- Dividend adjustment factors: known from the ex-date onward; the band for session t uses only factors up to t.

## Baseline parameters and why
- `length` 20 and `k` 2.0: John Bollinger's standard settings, which are also the defaults on charting
  platforms, including thinkorswim, which the owner uses. These settings are not stated in the lab's literature
  notes, so their attribution is UNVERIFIED there. They are chosen because the claim under test is the owner's
  as he sees it on his chart; any other setting would be the lab picking one.
- Population standard deviation: the usual band convention (UNVERIFIED in the notes) and the one used in the
  feasibility counts below.
- Exit at the middle line, no stop, no time limit: this is the claim ("it comes back"). Adding a stop or a time
  limit would test a different idea.
- Timing `close` as the baseline: it is the rule as the owner reads it (the close is below the band, so buy
  that close), and it is how most published band and close-based re-tests fill (note 2026-11-28 on bands,
  point 7). The liquidity mechanism also says the discount is largest at the moment of forced selling, so
  waiting for the next open would give part of it away. The cost is a declared stand-in price, which is
  measured live every day. The strict version is a neighbour.
- SPY: the owner's question is about the market, and SPY has the longest history (28.9 years before the
  lockbox).

## Coin-flip twin
Shift: the same trades, with the same lengths, moved to other dates in SPY. This asks whether the sessions
after a close below the band pay more than other stretches of SPY of the same length. Because SPY rose over
the period, any long trade tends to make money; the twins carry the same drift, so beating them needs timing.

## Neighbours (declared before any run)
- Strict timing: decide at the close, trade at the next open (entry and exit). Tests whether the result
  depends on the near-close stand-in and on the first overnight segment.
- Lower band at 1.5 standard deviations: a milder "outside the range". The rule should not depend on the exact
  width.
- QQQ: a second large index fund. The claim is about index prices in general, not one fund.

## Expected trades, costs and feasibility
About 4.4 entries a year (127 in 28.9 years before the lockbox; see the counts below). Each trade pays 1.5
basis points a side, 3 basis points a round trip, so costs are about 13 basis points a year of capital. The
lab's feasibility rule wants an expected gross edge of at least three times the round trip, 9 basis points a
trade; for trades that last days to weeks that is not demanding. The average trade length has not been counted
and is not estimated here.

Capacity: SPY's closing auction is very deep; capacity is not a constraint at this size.

## Why it may fail
- Crowding. Bollinger Bands are a staple of trading videos, books and charting software. By the lab's rule
  (MASTER-PROMPT section 5) a staple is assumed competed away until our own data says otherwise.
- The academic record is against it. For mature US indices, simple technical rules are not significant after
  data-snooping corrections (Hsu and Kuan 2005) and are offset by low costs (Bajgrowicz and Scaillet 2012).
  Lento et al. (2007) find Bollinger Bands cannot beat buy-and-hold after costs; only "better" in the
  contrarian form, which is not the same as profitable. Leung and Chong (2003) find the bands no better than
  plain envelopes. No peer-reviewed test on a US index ETF with costs after 2010 was found.
- The closest graveyard entry. H008 ("buy SPY after a sharp three-day fall and hold three sessions") was
  REJECTED (failed G2, G8, G9). A close below the lower band is also a fall that is large compared with recent
  volatility, so many H017 entries will fall near H008 entries. H017 is a different rule (a 20-session level,
  not a three-day change, and a price-based exit with no time limit), registered because the owner asked for
  this exact rule, not as a rescue of H008 with a filter. The report should state what share of H017 entries
  lie within three sessions of an H008 signal; that number uses no returns. If H008's failure was the market's
  answer to "buy sharp falls in SPY", H017 is likely to fail too.
- No time limit means the losers are the long trades. Leeds (2013) shows, for a band trade on a price ratio,
  that a trade's return is guaranteed non-negative only if it lasts no longer than the window; losing trades
  in his sample ran more than twice as long as winners. In a falling market the line keeps falling, and the
  trade can stay open through a large loss before the price meets it.
- Losses arrive together. Reversal and liquidity provision lose most at the start of volatility shocks
  (Drechsler, Moreira and Savov, NBER w27959; Khandani and Lo, NBER w14465; both in the 2026-11-28 band note,
  entry 4). A few crash entries may decide the whole result.
- A high win rate will mean little. Buy-the-dip rules on a rising fund win often; the notes record a 70%-win
  rule whose worst trade was -13.4%. With 127 trades the win rate is itself uncertain.
- The practitioner evidence is weak and conflicting. The EdgeTools page reports a long lower-band edge, but
  fills at the signal bar's close, holds up to 252 days, and a summary of the same page gave a different sign.
- Long-only timing in SPY mostly holds less of the index. Gate G8 asks for alpha against holding SPY.
- The near-close stand-in can disagree with the official close when the close is near the band or the line.
- Few trades: 127 is above the G1 minimum of 60 but gives little power at a t hurdle of 3.0, and the deflated
  Sharpe (G9) counts every trial in the `liquidity_provision` family, including H008's.

## t hurdle
3.0. The effect is not an established, peer-reviewed result: the peer-reviewed letters found no profit after
costs. This is a new test, so the higher bar applies.

## Tombstone
Kill rules from the bootstrap (halve size beyond the 95th percentile drawdown, suspend beyond the 99th). A
written review after any single trade losing more than 10%, or any trade open longer than 60 sessions. Retire
if, over any 60-session live window, the stand-in price gives a different on/off state from the official
close on more than 10% of the sessions where the state changed.

## Sources note
Every source above is in `research/papers/2026-11-28-index-reversal-and-price-bands.md` (topics 2 and 4) except
Nagel (2012), which is in `research/papers/2026-11-21-intraday-liquidity-trend-and-niches.md` (entry 5). All
were read as abstracts or summaries only. The markets, sample periods and cost levels of Leung and Chong and of
Lento et al. are UNVERIFIED. `post_publication_from` is 2007-01-01, the publication year of Lento et al.,
because its sample end is unknown; every later date is certainly outside its sample. The 20-session, 2-standard-
deviation setting and the population standard deviation are not in the notes (UNVERIFIED there).

## Feasibility counts (no returns were looked at)
Counted by the lead agent from closes only: with a 20-session band at 2 population standard deviations, SPY has
127 entries in 28.9 years before the lockbox, about 4.4 a year; at 1.5 standard deviations, 174 entries; QQQ at
2 standard deviations, 100 entries in 22.8 years.
