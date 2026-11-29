# League 1, round 2: 2020-01-02 to 2021-12-31

Paper trading: pretend money, real past prices. Run under the owner's approval in `research/drafts/league-1/APPROVED.md` (code 0c1243a).

1 run, each scored on the same 505 sessions; rules were handed the history from 2019-07-12. Costs are the measured bid-ask spreads plus 0.35 bp a side, and every run is repeated at double cost. 500 coin-flip twins a run.

## Result

Held up in round 2: none. Of those, meeting the history rule (at least 300 trades over rounds 1 and 2): none. Round 1's field-wide SPA p-value was 0.414. A champion is not named.

## The field-wide luck test

- One entrant, so there is no field to test here; round 1's test decides. For the record, its own bootstrap p-value against zero is 0.103.

## Baselines, best after costs first

| Rule | Trades a day | Before costs | Costs | After costs | At double cost | Sharpe | Twin p | Look-ahead | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| L08 Buy SPY one minute after a large up opening and hold to the close unless the gap is fully given back | 0.14 | +5.06% | +0.37% | +4.69% | +4.33% | 0.69 | 0.106 | ok | fails: beat its coin-flip twins |

## Baselines after costs, by year

| Rule | 2020 | 2021 |
|---|---|---|
| L08 | +4.10% | +5.05% |

Trades over the scored sessions count toward the history rule (at least 300 over rounds 1 and 2 together). Every run is recorded as a trial in the ledger.
