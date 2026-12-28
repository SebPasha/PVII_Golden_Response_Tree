# Fix loop: risk

Runner gpt-5.6-terra, critics grok-4.6 and Mistral-Large-3, owner and editor DeepSeek-V4-Pro.

| cycle | audit responses | points raised | accepted | audit responses corrected | test passed | rules | rules changed | spent so far |
|---|---|---|---|---|---|---|---|---|
| 1 | 400 | 82 | 34 | 7.5% |  | 5 | 5 | $0.97 |
| 2 | 300 | 80 | 25 | 8.3% | 47.1% of 34 | 6 | 11 | $1.78 |
| 3 | 300 | 51 | 16 | 5.3% | 54.2% of 59 | 7 | 1 | $2.60 |
| 4 | 300 | 64 | 27 | 8.7% | 48.0% of 75 | 5 | 10 | $3.54 |
| 5 | 300 | 78 | 17 | 5.7% | 38.2% of 102 | 6 | 3 | $1.03 |

Stopped: not yet (cycle cap or a stopped run).

## Rules in force

1. Do not assign the risk 'Technological Change' when digitalisation, automation, or AI is mentioned only as a means to deliver a service, as a sector name, or as a gap to bridge, without being a pressure or change the response answers.
2. When a present-tense verb or present-perfect verb phrase signals a condition is already happening, set horizon to 'here'.
3. When a future-tense verb phrase (e.g., 'will be intensified', 'will be strengthened', 'will advance') ties a pressure or change to the plan's implementation period, set horizon to 'plan'.
4. When a phrase signals a risk with no specific timing stated and no explicit present or plan-period link, set horizon to 'open'.
5. Do not assign the risk 'Pandemics' when disease wording appears only as a list item alongside other health areas or as context for another response, without being the core pressure that motivates this response.
6. Do not assign a risk when the passage only names a programme, sector, or initiative without stating the problem that motivates the response.

## What the code checks dropped or changed in the last cycle

- phrase not found in the words shown: 1
- timing phrase not found, horizon set to none: 10
