# Fix loop: variables

Runner gpt-5.6-terra, critics grok-4.6 and Mistral-Large-3, owner and editor DeepSeek-V4-Pro.

| cycle | audit responses | points raised | accepted | audit responses corrected | test passed | right on there or not | rules | rules changed | spent so far |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 400 | 197 | 41 | 10.0% |  |  | 5 | 5 | $1.47 |
| 2 | 300 | 163 | 34 | 11.0% | 26.8% of 41 | 63.4% | 4 | 7 | $2.74 |
| 3 | 300 | 131 | 34 | 11.3% | 17.3% of 75 | 60.0% | 4 | 0 | $4.12 |
| 4 | 300 | 187 | 65 | 20.7% | 24.8% of 109 | 63.3% | 8 | 10 | $5.62 |

Stopped: not yet (cycle cap or a stopped run).

## Rules in force

1. When a group is named in the commitment title or passages, prefer the narrower, more specific subgroup over a broader general category for target_group.
2. When the words state a group as implementers, carriers, or partners who deliver or participate in the commitment, but not as those it serves or acts upon, set target_group to empty.
3. When the title or passages name a specific programme, agency, institutional framework, or forum as the delivery tool, give the instrument as "organisation" (or the type directly if only the category is needed, but the rule says classify as 'organisation').
4. When the words name a policy, law, regulation, convention, rules, or regulatory framework as the tool, give the instrument as "authority".
5. When a commitment's title explicitly names a countable group that the commitment serves or acts upon (e.g., 'pilgrims', 'workforce', 'vulnerable groups', 'persons with disabilities'), use that narrower group for target_group over any broader or implementer group.
6. When the words name 'everyone' terms like 'the community', 'population', 'women and men', or generic groups like 'actors' or 'beneficiaries', set target_group to empty.
7. When a passage names a specific project, programme, or initiative as the primary delivery mechanism, set that as the instrument value and classify it as 'organisation' if it is a named programme, project, forum, bank, or unit.
8. When the words state the delivery tool is 'expenditure', 'investment', 'tax reduction', or direct financial outlay, give the instrument as "money".

## What the code checks dropped or changed in the last cycle

- value too long or its phrase not found, left blank: 6
