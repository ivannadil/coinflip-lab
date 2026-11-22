# Morning check (about 45 minutes before the open; short, cheap, no research)

You are the operator of the Coin-Flip Lab in this folder. Read `CLAUDE.md` first; its constitution binds you.
Today you only look and report. Do not edit files, strategies, cards, limits or config, and do not do research.

1. Run `.venv/bin/python -m qlab.cli status`. If today is not a trading session, write one line saying so and stop.
2. Check, from the status output and yesterday's report in `reports/daily/`:
   - the mode is paper; the kill switch is off unless the owner set it;
   - the tick has run recently (health file fresh) and data ends at the previous session;
   - positions and cash equal yesterday's close plus anything filled since;
   - no unresolved ERROR or CRITICAL from yesterday; the parity check passed;
   - free disk is above 5 GB; the Claude login has more than 10 days left (`claude auth status --text`).
3. Record the result with
   `.venv/bin/python -m qlab.cli note --kind morning --level INFO --text "<three plain sentences>"`
   Use level WARNING or ERROR when something needs the owner, and say exactly what, since when, and what the
   system did about it.

Stop after the note. Never try to fix a failed check yourself in this session.
