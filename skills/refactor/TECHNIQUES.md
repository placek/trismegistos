# Technique cheatsheet

Reached from `refactor` S4 or S5, when you have a smell and need its Rank and the named
Technique that removes it. A Technique is one named refactoring: "Extract Function",
"Rename", "Move Method".

## Ranks

| Rank | Meaning | Examples |
|---|---|---|
| **Blocker** | prevents understanding or safe change | a 200-line function, a god class |
| **Major** | real duplication, coupling, or complexity | |
| **Minor** | naming, small structure | |

## Smell to Technique

| Smell | Technique |
|---|---|
| Long function | Extract Function; Replace Temp with Query; Decompose Conditional |
| Duplicated code | Extract Function / Class; Pull Up Method |
| Large class, divergent change | Extract Class along the axes of change |
| Long parameter list, data clumps | Introduce Parameter Object; Preserve Whole Object |
| Primitive obsession | Replace Primitive with Object; Replace Type Code with Class |
| Repeated switch on type | Replace Conditional with Polymorphism, or one shared map |
| Nested conditionals | Replace Nested Conditional with Guard Clauses |
| Magic numbers / strings | Replace Magic Literal with Constant |
| Feature envy, message chains | Move Function; Hide Delegate |
| Middle man, lazy class | Inline Function / Class; Remove Middle Man |
| Speculative generality, dead code | Delete it; Collapse Hierarchy; Remove Parameter |
| Refused bequest | Replace Subclass with Delegate |

Full catalogue: [refactoring.com/catalog](https://refactoring.com/catalog/).
