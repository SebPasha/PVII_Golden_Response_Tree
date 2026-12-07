# Tree v4 against the UNDP platform's tree (7 December 2026)

Sebastian decided to follow the UNDP platform's version of the tree and let it keep growing. This file records how the two trees differ and where we disagree with the platform's version, judged on where a lever belongs and what the evidence says, not only on how thin the literature is. Nothing in `tree_v4.json` or on the page has changed yet: the changes wait for Sebastian's read of the disagreements below.

**Compared**

- Ours: `tree/v4/tree_v4.json` on `main` at 1912c95: 201 levers (the 198 left after the 10 November drop, plus LV-177, LV-178 and LV-190 restored on 25 November).
- Theirs: `undp-cdo-studio/ai-unveils-public-platform-app`, branch `claude/tree-validation-agent-loop-5eec9b` at 0803319 (Raphael Schönball, 1 December 2026, not merged to their `main`):
  - `lib/plans/tree/mother-tree-v4.json`: 229 levers, imported on 17 November from our commit 14b2cfb (4 November, before the drop).
  - `lib/plans/tree/new-levers.json`: 10 new levers, LV-N01 to LV-N10.
  - `lib/plans/tree/new-levers-removed.json`: 3 more that were accepted and then removed as duplicates.
  - `lib/golden-tree/tree.json`: the 198-lever tree that their review loop of 24 November ran on.

## What differs

1. **28 restored levers.** The levers we dropped on 10 November are live again in their tree: LV-030, 031, 035, 062, 080, 095, 096, 099, 100, 104, 107, 108, 109, 123, 160, 170, 171, 172, 173, 179, 180, 183, 186, 187, 188, 197, 200 and 205. Their README gives the reason: thin literature is no reason to leave a government action out. (We had restored the other 3 of the 31 ourselves.) With these levers back, all five families we had closed have levers again: F-21, F-39, F-41, F-42 and F-48.
2. **10 new levers (LV-N01 to LV-N10) in 8 families.** They were proposed from the Thai 13th Plan strategies that the platform's run left on a family. A planner model (terra) proposed them, and a decision owner model (deepseek) accepted or reworded them. Each proposal saw one family only.
3. **joins_not names lever ids.** Their tests point to LV-… instead of our pathway ids (L3-…), and they drop the references a lever made to its own pathways. I checked the translation against `pathways[].lever_id` for all 229 levers, and every one is correct. It also removes the self-exclusion that 10 of the 229 levers carry. Eight of those 10 are live in our tree: LV-097, 111, 124, 133, 138, 175, 202 and 224.
4. **Several homes.** A strategy can sit in up to three families, with the primary one first. Our rule is one place per strategy.
5. **Nothing renamed or moved.** For all 229 levers, the name, full text, joins_when and family are the same as ours. All groups, families, subpillars and pillars are identical, and so are their definitions.
6. **Fields left out of their placement file.** `mother-tree-v4.json` does not carry the group `basis` (the framework document behind each framework family, such as Inclusion Matters or the Future-Ready Governance Index), the lever evidence columns, or our holding branch H-GOAL. Their viewer data (`tree-viewer.json`) keeps `basis`.
7. **Who can change the tree.**
   - In the lever tree, no model changes an existing node. Models can only add LV-N levers, through the planner and the owner.
   - The RHDR loop on the same branch locks the pillars, subpillars, groups, families and L4 nodes. Models may sharpen those nodes' definitions and add nodes below L4.
   - The older loop on their `main` lets its planner add, remove, merge and move any node. It runs on their v45 SDG tree, not on ours.

## Where we disagree

### Restored levers: agree with 24 of 28

We agree with restoring LV-030, 031, 035, 062, 080, 095, 099, 100, 104, 107, 108, 123, 170, 171, 172, 179, 180, 183, 186, 187, 188, 197, 200 and 205. Each is an action that plans name, and each sits in the right family. For several of them, the literature is stronger than our 10 November grade gave them credit for. The sources below are ones I know; I did not re-read them for this note:

- LV-104: Campante and Yanagizawa-Drott 2018 (QJE) on air links and economic activity.
- LV-099: Staubli and Zweimüller 2013 (J Public Econ) on the Austrian early-retirement-age rise.
- LV-031: Omotilewa et al. 2018 (J Dev Econ), a randomised trial of hermetic storage in Uganda.
- LV-080: Jones et al. 2016 (PNAS) on invasive-mammal eradication on islands.

The review's rewordings should come with these levers. Neither tree has applied them yet:

- LV-080: narrow it to ecological biosecurity. Farm pests go to LV-153.
- LV-031: say where it ends and LV-175 begins. A public grain store is a stock (LV-175); a farm silo is post-harvest handling (LV-031).
- LV-035: narrow it to people's legal help and community dispute resolution.
- LV-205: a plan aligned to the budget goes here; the plan itself goes to LV-178.
- LV-171 and LV-172: say which of the two takes a strategy that does both.
- LV-062: a school digital curriculum is LV-053.
- LV-183: delivery units go to LV-190.

We disagree with four:

| lever | why |
|---|---|
| LV-173 Reducing concentration and dependence in trade and supply (F-39) | Wrong family. F-39 is hazard and exposure sensing, and diversifying suppliers or exports senses nothing. The lever also bundles two actions. Split it as the review proposes: supplier diversification and chokepoint security go with LV-175 under F-40, and export and commodity diversification go to F-22, beside LV-111. Neither part has intervention evidence. |
| LV-096 Long-term fiscal planning for ageing and future generations (F-18) | Its test is a motive, not an action ("it names future generations … as the reason"), so any strategy that gives that reason would join it. Restore it only if it is reworded around an instrument: long-run fiscal projections, generational accounts or ageing-cost reports. The test must also separate it from LV-094 (fiscal rules) and LV-177 (foresight). |
| LV-160 Reskilling and support for workers displaced by automation (F-35) | It duplicates LV-159, the family's only other lever, for the same action: supporting displaced workers. The cause of displacement belongs in the risk tag (Technological Change), not in a separate lever. Its "steers automation" clause duplicates LV-188. Merge it into LV-159 and widen LV-159 to cover displacement by trade or technology. |
| LV-109 Diversification of source markets and tourism crisis measures (F-21) | No evidence was found, no Thai strategy uses it, and it bundles two actions that each have a home. Market diversification goes with export diversification (the F-22 half of LV-173). Crisis relief for the sector goes to F-51. The review offers the alternative of folding it into LV-108. |

### New levers: agree with 2, agree with a fix for 3, hold 1, disagree with 4

Each proposal saw only its own family, so the checks below are mostly against levers in other families.

| lever | verdict | why |
|---|---|---|
| LV-N04 Foreign skilled talent attraction (F-24) | agree | This is a distinct action with a knowledge purpose, and its evidence is good: Kleven, Landais, Saez and Schultz 2014 (QJE) studied Denmark's tax scheme for foreigners. Add a tie-break with LV-163, which covers foreign workers in general, and with LV-162, which covers the country's own nationals. |
| LV-N10 Digital consumer protection oversight (F-46) | agree | It fills a real gap: no lever in the tree protects consumers. It may later be widened beyond digital markets. |
| LV-N05 Urban green and public-space provision (F-28) | agree, fix the test | Its joins_not reads "it does not regulate land-use … (LV-137)…". The negation is inverted, so as written it would exclude almost every strategy. It should read "it regulates land use or building rules (LV-137), plans serviced expansion (LV-138) or manages transport demand (LV-136)". |
| LV-N03 Preparedness and continuity planning incentives (F-14) | agree, narrow | Keeping public services running is already LV-198, and agency surge and preparedness training are LV-197. Keep the lever only for preparedness by households and firms. |
| LV-N06 Farm production transition and diversification (F-32) | agree, narrow | Shifting crops "based on suitability … or resilience" is LV-072 (crops zoned to suit the climate). Keep the lever for the shift to higher-value farm products only. |
| LV-N01 Language access to public services (F-02) | hold | The lever is sound in F-02, because the barrier comes from belonging to a language group. But the only strategy behind it, local-language learning materials, is teaching and belongs on LV-053. Keep the lever only once a plan's public-service strategy needs it. |
| LV-N02 Circular-economy and producer-responsibility regulation (F-13) | disagree | It duplicates LV-088 (waste, recycling and circular economy, F-17). Framing it as an emissions lever is forced: these laws manage material flows. |
| LV-N07 Producer organisation business capacity (F-32) | disagree | It duplicates LV-155 (cooperatives and producer groups, F-33). Widen LV-155's test to cover building the business capacity of producer organisations. |
| LV-N08 Digital market access and trading tools (F-33) | disagree | It duplicates LV-128 ("it brings producers or firms onto online markets", F-25). |
| LV-N09 Reducing certification and compliance costs (F-33) | disagree | It rests on one strategy, which their own rule says is not enough for a new lever. Certification is already covered by LV-101 for exporters and LV-030 for food. |

### Other points

- **Lever ids must not be reused.** LV-N ids are given by position (`LV-N${i+1}` in family order, `lever-propose.ts`), so a new run renumbers them. LV-N04, N06 and N08 already name both a removed lever and a live one. Ids should be fixed once given and never reused, as ours have been since 10 November.
- **Several homes: agree, with one condition.** The primary home must stay marked, and shares by subpillar and family should count primaries only. Otherwise the shares add up to more than 100 %, and agreement with the blind double coding cannot be compared.
- **The framework-family level stays (Sebastian's rule).** Their tree keeps all 33 groups, and their RHDR loop cannot remove, move or rename them. Two requests follow:
  - Carry the group `basis` in `mother-tree-v4.json`, so the RHDR and Future-Ready Governance framework names travel with the tree that strategies are placed on.
  - When the loop sharpens a definition at a framework level (pillar, subpillar, group or family), send it to us as a proposal rather than applying it in their version alone.
- **Their review tree is out of date.** `lib/golden-tree/tree.json` has 198 levers, so the review of 24 November ran without LV-177, 178 and 190 and without the 28 restored levers. This needs syncing; we do not disagree with anything in it.

## Applying it

Once Sebastian has settled the disagreements:

- `build.py` takes the 28 levers back, except where the table above says otherwise.
- The agreed LV-N levers are added with their ids kept.
- joins_not moves to lever ids.
- `inputs/lever_drops.json` keeps the levers that stay dropped.
- The workflow, the migration and the page are rebuilt.

The note in `README.md` (section "Merged to suit the UNDP platform tree") will then be updated with what was applied.
