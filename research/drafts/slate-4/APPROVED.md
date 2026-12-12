# Slate 4 (the weekly sprint of Saturday 2026-12-12, run Friday 2026-12-11): the owner's words

Recorded by the sprint session, which asked these questions in its own chat. Quoted exactly.

## 1. Scope (Friday 2026-12-11, about 14:57 Pacific, typed in the sprint's chat)

> "no like im not saying ONLY just the strategies that i suggested, do deeper research and stuff into maybe adding
> more to them or modifying or doing stuff, i want something that works!"

Read as: research beyond the five families he named (carry, forced flows, trend, option selling with the tail
modelled, signal stacking) and the queued exit rules, including changes to them and combinations of them, and test
the ideas with the best evidence. The lab's rules still bind: card first, every trial counted, no rejected idea
rescued with a filter, the lockbox opened once and only after his yes, gates unchanged.

## 2. Two answers to the sprint's questions (same chat, about 15:00 Pacific)

Question: "May I download small free public data for this research: FRED Treasury yields, Cboe's option-selling
index histories (put-writing back to 1986), and Yahoo daily bars for about 15 more ETFs (countries, commodities),
under 200 MB in all?"

> Answer: "Yes, all of it"

Question: "The lab tests at most 6 new ideas a week, because every extra test makes a lucky false 'winner' more
likely and raises the bar for all of them. With wider research, should I keep 6 this week and pick the strongest?"

> Answer: "Keep 6 (Recommended)"

## What the yes covers and does not cover

- Covers: downloading those three kinds of free public data (FRED yield series; Cboe's published daily index
  histories; Yahoo daily bars for about 15 more ETFs), under 200 MB in all, for research only. Each file's source,
  size and checksum is written down before use.
- Does not cover: any change to what the live tick downloads, any trading endpoint, any paid data, any account, a
  push, a lockbox look, a promotion, or a change to a gate, cost, slice or risk limit.
- The cap stays at six new hypothesis cards this week.

## 3. The same yes, relayed by the parent session (received about 16:45 Pacific)

The parent session ("Trading bot system with research agents") relayed the owner's answer to its own question
"Allow small free public data downloads for these tests (under 200 MB total, each listed)?":

> "Yes, allow them" (2026-12-11, 14:48 Pacific)

Its scope as relayed: small free public downloads for this sprint's cards (for example FRED Treasury yields, the Cboe
PUT and BXM index histories, Alpaca daily bars for a few more ETFs through the existing fence), under 200 MB in all;
each download's source and size stated before use, each in its own new folder, read as untrusted data. Not covered:
anything paid, account creation, opening the fence to new endpoints, trading endpoints, or going past 200 MB.

What was used under the two yeses: one file, FRED T10Y3M, 186,905 bytes (DATA.md), downloaded into its own new
folder, then parsed with an isolated interpreter. The Cboe index histories were not downloaded: no free public file
was found (Cboe sells them through DataShop, which this yes does not cover), and Cboe's documents bar their use as
input to AI models without written consent. No Alpaca bars were downloaded.
