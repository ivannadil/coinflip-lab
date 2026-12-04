# The stock gates: the owner's decision

Paper trading only. Written Friday 2026-12-04 at about 15:30 Pacific, after the owner's answer and before any code for
the stock gates, any noise test on stocks, and any run of H037.

## The owner's words

Asked to choose A, B or C in `research/drafts/stock-gates/PROPOSAL.md` (how a stock card meets gates G1 and G5, which
no stock rule can meet as written because the stock data starts on 2016-01-04), the owner answered on Friday 2026-12-04
at about 15:20 Pacific:

> Yes, option A

## What the yes covers, and what it does not

It covers three things, and only these:
1. The stock versions of G1 and G5 written into `qlab/research/gates.py` as a separate stock function, with tests, a
   note in `RESEARCH_LOG.md`, and the rule that a stock card is never promoted without its ranks 201 to 400
   replication look. The fund gates stay exactly as they are.
2. The stock noise test (the calibration). If more than 5% of the no-edge stock rules pass, nothing runs until that is
   fixed.
3. H037's pre-lockbox run, with its four declared neighbours, through the lab's counted runner.

It does not cover, and each still needs the owner's own yes in the session that does it: H037's one lockbox look, its
ranks 201 to 400 replication look, any promotion, any push to GitHub, any download, and any change to a scheduled job.

## The proposal text as approved (option A and its consequences, copied from PROPOSAL.md)

**A. Stock cards get a stock version of G1 and G5 (recommended).** Everything else stays as written.
- G1 (stocks): at least 60 trades over **every** stock session before the lockbox the rule can score (from its first
  scoreable session to 2021-12-31), instead of 10 years.
- G5 (stocks): the card's pre-lockbox stock years split in two halves fixed by date before any run (2016 to 2018 and
  2019 to 2021; 2017 to 2019 and 2020 to 2021 for a rule that needs a year of history), both profitable after costs,
  at least 55% of years up, no year above 40% of the profit (the existing thresholds).
- To make up for the shorter history: a stock card is never promoted on the top 200 alone. After its lockbox it takes
  one **replication look** on ranks 201 to 400 (unseen by every rule but D09 and its change R001), unchanged, and must
  make money after costs and beat its twins there too (p at most 0.05).
- Before the first stock card runs: a stock noise test. 200 no-edge stock rules (random holding windows placed
  uniformly over the sessions, random top-200 stocks) through the stock gates, with the stock-swap twins. No more than
  5% may pass. Cost: about 5 minutes a rule with 500 twins (R001's runs took 280 to 290 s), so about 16 hours of the
  Mac's time, or about 4 hours with 100 twins a rule for the calibration only. It spends no hypothesis's data.

What a yes to A would set in motion:
1. The two stock gates written into `qlab/research/gates.py` (a separate stock function; the fund gates unchanged),
   with tests, and a note in `RESEARCH_LOG.md`.
2. The stock noise test run and reported. If more than 5% of no-edge rules pass, nothing runs until it is fixed.
3. H037's pre-lockbox run (its rules are already committed).

## How the lab reads it, written down before any code or result

These are the lab's readings where the proposal is short. They are fixed now so that no reading can be chosen after a
result is seen. The full interface is in `SPEC.md` beside this file.

1. **Separate code.** A new stock function in `gates.py`. The existing fund functions and thresholds are not edited:
   the change to that file only adds lines. The stock function uses the same thresholds (60 trades, 55% of years up,
   40% for the top year).
2. **G1 (stocks).** The trades are counted over the card's whole pre-lockbox stretch. That stretch must begin at the
   rule's first scoreable session and end at the last session before the lockbox (2021-12-31). A shorter stretch
   fails G1.
3. **G5 (stocks), the halves.** The year of the rule's first scoreable session picks the split. A start in 2016 gives
   the halves (start to 2018-12-31) and (2019-01-01 to 2021-12-31). A start in 2017 (a rule that needs a year of
   history, such as H037) gives (start to 2019-12-31) and (2020-01-01 to 2021-12-31). Any other start is not covered
   by the ruling, and the runner refuses it.
4. **G5 (stocks), the measures.** "Profitable after costs" means the mean daily return after costs, over cash, is
   above zero in each half. That is the same measure the fund G5 uses for its two periods. "Years up" counts the
   calendar years of the stretch with a positive result after costs. "No year above 40% of the profit" compares the
   best year with the sum of all years. If the years sum to a loss, that check fails.
5. **Everything else as written.** G0 (look-ahead), G2 (t hurdle), G3 (coin-flip twins, p at most 0.05), G4 (double
   costs), G6 (after the source paper's sample), G7 (neighbours), G8 (more than a stake in the market), G9 (deflated
   Sharpe), G10 (batch false-discovery check) and the verdict rule (a failure of G1 alone is INSUFFICIENT_DATA) are
   unchanged. For stocks: G3 uses the stock-swap twins matched on volatility (conventions 1.7), 500 of them for a card;
   G4 doubles the measured stock costs (conventions 1.4); G8 uses the alpha and beta against SPY that the stock
   metrics already compute (conventions section 8).
6. **The replication look.** A stock card is refused at promotion unless the ledger holds a passed replication verdict
   for it. That verdict needs the card unchanged since its lockbox look, a result after costs above zero on ranks 201
   to 400, and the stock-swap twins beaten with p at most 0.05. The look is taken once and recorded before it is
   computed. Its code is written when the owner says yes to a lockbox look, not now.
7. **The noise test.** 200 no-edge stock rules. Each holds random top-200 stocks over random windows placed uniformly
   over the scored sessions. Each is judged by the gates that need no card (G1, G2 at the lower t hurdle of 2.0, G3
   with 100 twins, G4, G5 and G8), as the fund noise test does. Half the rules are scored from 2016-04-01 and half from
   2017-01-03, so both splits of G5 are tested. The share that passes all six must be 5% or less. The result is kept
   in the ledger as a verdict, not as trials, so that rules which are not hypotheses do not change the trial count G9
   uses.
8. **H037's card.** Its machine-readable twin field says `custom` because the card parser knew only the fund twins'
   names; its text declares the stock-swap twin with 500 twins. Before its run the field is set to `stock_swap`, its
   status from AWAITING_DATA to CARD, and its "Blocked on" note says the ruling is in. Nothing in its rules,
   parameters or neighbours changes. That edit is committed on its own before the run.
