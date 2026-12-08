# Peer learning: the questions steps S and K answer

Written 7 December 2026. Steps S (`s_run.py`, one call a country) and K (`k_run.py`, one call a plan) are built
around these questions. Every card step S writes names the question it answers, so the page can group by question.

| Id | The question a minister asks | What answers it | Status |
|---|---|---|---|
| Q1 | Where are our plans ahead of, or behind, countries like us? | strength scores vs income group, RHDR group, the same exposure to the problem, policy twins (`compare.py`) | answered |
| Q2 | What are we exposed to that our plans under-answer? | exposure against the theme score, for every theme with a series (21 of 24; World Bank, WHO, ND-GAIN, V-Dem, Red List Index); WEAK list | answered |
| Q3 | Are our plans moving the right way, plan to plan? | plan-by-plan counts per theme | answered where a country has 3+ editions |
| Q4 | Who has already faced our problem, and at what income and stage? | teachers + the year they stood where we stand on the theme's own series, and their income then | answered for the 11 themes with a steady level series; not for governance, trade, savings or short series |
| Q5 | What exactly do they do that we do not? | levers where the teacher has responses and we have none, with response ids and quotes | answered |
| Q6 | How sure can we be that it works? | literature grade of each lever | half: plans are promises; no outcome data yet (suggestion 2) |
| Q7 | Would it fit here, and what would have to change first? | income gap, twin similarity, sector-plan coverage; the model judges fit | answered, but the fit judgement is the model's |
| Q8 | What should we build now, before the problem arrives? | AHEAD: countries that stood where we stand at least ten years ago (ageing, and each weak theme with a level series), their dated reforms | answered where `reform_milestones.csv` has rows (11 so far: pensions, health, climate, social protection, exports, civil service) |
| Q9 | What can we offer others, and to whom? | STRONG list: weaker peers in the same or next income group | answered |
| Q10 | Where should we act with our neighbours rather than copy them? | TOGETHER: same-region countries answering the same storms | candidates only; the model keeps it to cross-border problems |
| Q11 | What can the plans not tell us? | missing documents, bundled responses, few editions | caveats + `to_check` |

## The rule that answers "how do we know?"

Every fact on a card carries a source id from the input: a response id (`japan_ndp_2026-2026#s173`), a World
Bank value (`WB:japan:1961`) or a dated reform with a published source (`MS:japan-1961-uhc-pension`). After the
run, the script drops any source or lever the input does not contain, marks a card with no source left as
unsourced (the page hides it), and lists any number in a card that is not in the input. Facts the model
believes but cannot cite go to `to_check`, written as questions for a researcher, never onto a card.

## Where the Japan 1961 point came from

Not from a plan. It was written by hand into `case_studies.json` from general knowledge when the case studies
were drafted (3 Dec). It is correct: Japan's health ministry dates universal health insurance and the National
Pension to 1961. What the plans do say: Japan's Basic Policy 2026 (p.32) commits to "maintain universal health
insurance and universal pensions". The World Bank series gives Japan 5.8% aged 65+ in 1961; Bangladesh is at
6.7% now. The case study now cites all three. Other facts in the case-study texts that came the same way: Japan's
care insurance (now sourced, 2000), China's retirement age rise (now sourced, 2025), Thailand's universal coverage
(sourced, 2002); still unsourced: China's 2024 silver economy guideline and the Gold Plan dates.

## Suggestions

1. Grow `reform_milestones.csv` from one public source: the ISSA/US SSA "Social Security Programs Throughout
   the World" gives the year of each country's first law for old-age pensions, sickness, work injury,
   unemployment and family benefits. About five rows a country turns Q8 ("build before it arrives") into a
   cited, stage-matched lesson for every country.
2. Put outcomes beside promises (Q6): add three World Bank series to `context_fetch.py` (UHC service coverage
   index SH.UHC.SRVS.CV.XD, youth not in education, employment or training SL.UEM.NEET.ZS, social protection
   coverage per_allsp.cov_pop_tot). A teacher would then be a country that commits and delivers.
3. Do Q4 and Q8 for youth too: the countries that went through a youth bulge (South Korea, Thailand, China) and
   what their plans did at that stage. This needs their older plans (Korea's five-year plans of the 1960s-80s).
4. Lesson cards on the country explorer: each card carries its lever ids and response ids, so clicking a card
   can light up those branches of the tree.
5. Small fix: the ageing word pattern also catches "aging coal power plants"; add "coal" to its exclusions when
   the case-study numbers are next re-read.

## Every area at the same depth (8 December 2026)

Sebastian: "I am worried there has been an over focus on demographics because of me; I want all areas brought up
to this standard." What demography had and the other areas now have too:

- **Exposure.** Each storm and RHDR subpillar has a published series of how much a country faces the problem
  (`compare.py` EXPOSURE, fetched by `context_fetch.py`). Growing Populism and Export-led have none yet (export
  concentration from UNCTAD is the candidate). The four governance subpillars use World Bank governance indicators
  as stand-ins until the Future-Ready Governance Index exists. Technological change is read as exposure to
  automation (high-tech share of manufacturing); the internet series is fetched too, for the other reading.
- **Word cues.** The storms have word patterns, as the demographic themes do (`RISK_CUES`); subpillars are read
  through the tree. The measures count now exists for every theme.
- **Stage matching** reads each theme's own series (`stage_on`), where it is a level that moves steadily.
- **Milestones and case studies** cover climate, social protection, exports and the civil service, and four case
  studies sit beside the demographic ones: Thailand-Bangladesh (climate), Indonesia-Brazil (structural exclusion),
  Cambodia-India (export-led growth), China-Indonesia (delivery capability).
