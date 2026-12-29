# Fix loop: variables

Runner gpt-5.6-terra, critics grok-4.6 and Mistral-Large-3, owner and editor DeepSeek-V4-Pro.

| cycle | audit responses | points raised | accepted | audit responses corrected | test passed | rules | rules changed | spent so far |
|---|---|---|---|---|---|---|---|---|
| 1 | 400 | 191 | 95 | 22.0% |  | 4 | 4 | $1.56 |
| 2 | 300 | 163 | 92 | 29.7% | 71.6% of 95 | 4 | 6 | $2.88 |
| 3 | 300 | 180 | 108 | 34.0% | 50.8% of 187 | 12 | 8 | $4.45 |
| 4 | 300 | 199 | 108 | 33.3% | 50.8% of 295 | 14 | 4 | $6.41 |

Stopped: not yet (cycle cap or a stopped run).

## Rules in force

1. Remove target_group when the answer names the aim, a sector, an activity, a location, a policy, a programme, an object, a hazard, a problem or the economy, not a beneficiary group of people or organisations.
2. Remove instrument when the answer only restates or rephrases the commitment aim, topic or scope, not a concrete delivery means.
3. Set target_group to the specific beneficiary when the text names a distinct group of people or organisations intended to benefit, and it is not the whole population, a sector, or the object of reform.
4. Set instrument to a stated concrete delivery means (e.g. a facility, a platform, a system, a fund, or training modules) when the text provides one, overriding an answer that restates the aim.
5. Remove target_group when the answer is the whole population, citizens, or a generic term like users, individuals and institutions, or all communities.
6. Remove target_group when the answer is a sector, an industry, or a market being developed or attracted, not a beneficiary group.
7. Remove target_group when the answer is the object of reform, including government entities, implementers, or the topic of the commitment, not a distinct beneficiary group.
8. Remove instrument when the answer names a sector to build, historical background, or the object of adaptation, not a concrete delivery means.
9. Remove instrument when the answer is a policy, plan, programme, or strategy that restates the commitment topic, not a concrete means.
10. Remove instrument when the answer is a project, activity, or action that only restates the commitment name or aim, not a separate delivery means.
11. Set instrument to a concrete system, facility, or infrastructure named in the text, overriding an answer that names a policy, strategy, or activity that restates the aim.
12. Remove instrument when the answer is a partnership, negotiation, or participation that restates the commitment topic, not a delivery means.
13. Remove target_group when the answer is the workforce, labour input, or a group of partners being mobilised for the sector, not a beneficiary group.
14. Remove instrument when the answer names a legal or regulatory document that restates the policy aim or commitment name, not a separate delivery means.

## What the code checks dropped or changed in the last cycle

- value too long or its phrase not found, left blank: 5
