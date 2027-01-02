# When not to refactor

Reached from `refactor` S1, before you read a file. If one condition holds, do what its row
states, then go to STOP. Name the condition in the STOP report.

| Condition | What to do |
|---|---|
| The code works and nobody needs to change it: no benefit, only risk | Go to STOP |
| The code is about to be deleted or rewritten | Go to STOP |
| There are no tests and no way to add them, and the user does not accept manual verification (S2 finds this) | Go to STOP |
| The user cares more about a deadline than about this cleanup | Note the debt in the STOP report, then go to STOP |
| Inside a `ship` run, the cleanup spans modules or needs new tests | Write a ticket instead of refactoring in the verify stage, then go to STOP |
