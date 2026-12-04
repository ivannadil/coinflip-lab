# How a stock card meets gates G1 and G5: a proposal for the owner

Written 2026-12-04 by the weekly research sprint. Nothing here is in force. Gates are code (`qlab/research/gates.py`)
and change only on the owner's yes, with a note in `RESEARCH_LOG.md` and a fresh noise test (CLAUDE.md).

## The problem

The gates were written for funds with 20 or more years of daily history. The lab's stock data (Alpaca) starts on
2016-01-04. Two gates can never be met by a card that trades single stocks:

| Gate | Asks for | What stock data can give |
|---|---|---|
| G1 | at least 60 trades **and 10 years** before the lockbox (2022) | 6 years (2016 to 2021); 5 for a rule that needs a year of history first |
| G5 | a profit in the **development** period, which ends 2015-12-31 (`qlab/config.py`), and in validation | no stock data before 2016, so the development slice is empty and G5 fails |

`gates.verdict_pre_lockbox` turns a failure of G1 alone into INSUFFICIENT_DATA, but a G5 failure into REJECTED.
So any stock card run today is rejected whatever the stocks did, and a rejected idea may not come back. League 4
avoided this with its own conditions, approved for league 4 only (`research/drafts/league-4/APPROVED.md`).

Every idea the lab can test with many independent bets (the owner's criterion for reaching t of 3 in ten years)
lives in single stocks: about 800 earnings reports a year in the top 200, against 12 month-ends a year in a fund.
H037 (the earnings-announcement premium) is registered and waits on this.

## Three ways forward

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

**B. Keep the gates; every stock rule goes through a league with its own approved conditions**, as league 4 did. It
works, but each league needs the owner's approval of its conditions, and league conditions are looser than G0 to G10
(no G5, G8 or G9 in league 4's rounds).

**C. Wait.** Ten years of stock history before the lockbox would need the lockbox moved or data from before 2016,
which the lab does not have. In practice this means no stock card is ever tested.

## What a yes to A would set in motion

1. The two stock gates written into `qlab/research/gates.py` (a separate stock function; the fund gates unchanged),
   with tests, and a note in `RESEARCH_LOG.md`.
2. The stock noise test run and reported. If more than 5% of no-edge rules pass, nothing runs until it is fixed.
3. H037's pre-lockbox run (its rules are already committed).
