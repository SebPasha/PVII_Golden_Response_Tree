# Fix loop: variables

Runner gpt-5.6-terra, critics grok-4.6 and Mistral-Large-3, owner and editor DeepSeek-V4-Pro.

| cycle | audit responses | points raised | raised by both critics | accepted | audit responses corrected | test passed | right on there or not | rules | rules changed | spent so far |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 400 | 201 | 23 | 12 | 3.0% |  |  | 2 | 2 | $1.40 |
| 2 | 300 | 103 | 11 | 2 | 0.7% | 33.3% of 12 | 41.7% | 2 | 0 | $2.48 |
| 3 | 300 | 104 | 11 | 5 | 1.7% | 28.6% of 14 | 57.1% | 2 | 0 | $3.57 |
| 4 | 300 | 135 | 14 | 4 | 1.3% | 26.3% of 19 | 47.4% | 2 | 2 | $4.64 |

Stopped: not yet (cycle cap or a stopped run).

## Rules in force

1. When the words name only a sector, activity, or abstract category and no countable group of persons or organisations, set target_group to "".
2. When the words name only bodies that enact, enforce, implement, fund, or plan the commitment and no separate group it acts on, set target_group to "".

## What the code checks dropped or changed in the last cycle

- value too long or its phrase not found, left blank: 6
