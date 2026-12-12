# Rules v2 (proposal, 2026-12-12): calibrate the gates instead of fixing a t of 3

Status: **PROPOSAL.** Nothing here is in force. It needs the owner's yes on this exact text, a note in RESEARCH_LOG.md
and fresh noise tests before any verdict uses it (the rule at the top of `qlab/research/gates.py`). It applies to new
cards only: every past verdict stands, and no old idea is re-judged under it.

## Why now

The owner, 2026-12-12: "some of the rules like t=3 is like not realistic really ... we made at the very beginning when
we didn't have that much like data and information and knowledge. So like we can even rewrite the rules. I'm open to
anything. I just want like the best success." The same morning he made stacking the lab's main direction
(`research/drafts/stack-reel/README.md`, `PLAN.md` beside this file).

## What the lab's own calibration shows

- **The gates together are about ten times stricter than the lab's own limit.** They passed 1 of 200 no-edge rules on
  funds (2026-11-21) and 1 of 200 on stocks (2026-12-04): 0.5% each, against the 5% the lab set as acceptable. Every
  bit of strictness beyond the limit is paid for in real edges rejected.
- **G2's t is mostly the market's t, not the rule's.** At a t of 2 it passed 39 of 200 no-edge stock rules (19.5%),
  because random stocks rose in 2016-2021. The S&P 500 itself reaches a t of only 2.27 over the 5.75 years the stock
  gates read (17.1% a year over cash, Sharpe 0.95), below the 3.0 a new card needs. A rule can pass G2 with no edge in a
  bull market and fail it with a real edge in a short or flat one. For a diversified fund mix it is easy: H041 had a t
  of 4.35 and no edge (twins p 0.71).
- **G8 (alpha t of 2 against SPY) repeats the twins' question with a bias of its own.** The median no-edge stock rule
  had an alpha t of -0.64 (equal-weight picks lagged a cap-weighted S&P 500 led by its largest stocks); G8 passed 1 of
  200.
- **G3, the coin-flip twins, is the test of edge,** and it behaves as a 5% test should: it passed 4.0% of no-edge stock
  rules and 1.5% of no-edge fund rules.

## The proposal

Keep, unchanged (these are what stop the coin-flip effect shown in `research/drafts/stack-reel/`):
1. Card first, fixed before any result; every run counted; at most six new cards a week (a stack is one card).
2. G0 (no look-ahead), G1 (enough history), G4 (positive at double costs), G5 (stable through time), G6 (holds after the
   source's sample), G7 (neighbours agree), G9 (deflated Sharpe) and G10 (the batch's false-discovery check).
3. G3, the coin-flip twins at p of 0.05 or less: the deciding test of edge.
4. One lockbox look; the red-team memo; a forward test on paper before any bot is trusted; promoted rules frozen; no
   change made because of live results.

Change:
5. **G2 becomes "positive after costs"**, with no t-hurdle on the return over cash.
6. **G8 is reported, not a gate.**
7. **Stacks:** H041's tombstone ("a stack can only be promoted if every component it holds has passed on its own") is
   dropped for a stack whose parts and weights are fixed by a written inclusion rule before any of their results. Such a
   stack is judged as one card, against its own twins.

Check before use:
8. On the saved stock noise test (`research/reports/noise_test_stocks.json`), this set (G1, positive after costs, G3,
   G4, G5) passes 6 of 200 no-edge rules: **3.0%, within the 5% limit** (today's set: 0.5%). Dropping G5 as well would
   give 4.0%; it is kept.
9. Before any verdict under v2: fresh noise tests for funds, for stocks, and a new one for stacks (no-edge stacks built
   exactly as a real stack would be, with no picking), each at most 5%. If any is above 5%, v2 is not used until the
   owner decides again.

## What this does and does not buy

- It raises the chance that a real but modest edge is recognised, most of all on stocks, where the t of 3 on the return
  over cash was out of reach in 5.75 years whatever the rule.
- It does not make anything pass that cannot beat its own coin-flip twins, its lockbox and then live paper trading.
