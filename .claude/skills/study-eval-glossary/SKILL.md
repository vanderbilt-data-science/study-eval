---
name: study-eval-glossary
description: >
  View, search, and edit glossary factors for any study evaluation domain.
  Works with any DomainConfig glossary — neuroscience, electronics, etc.
allowed-tools: Read, Write, Edit, Bash(python3 *)
argument-hint: [domain-name] [action: view|search|add|edit]
---

# Glossary Management Skill

Domain-agnostic utility for managing study evaluation glossaries.

## Actions

### View Glossary
Display all factors grouped by theory group for a given domain.

```
/study-eval-glossary neuro view
```

### Search Glossary
Search factors by name, definition, or relationship keywords.

```
/study-eval-glossary neuro search "inhibition"
```

### Add Factor
Add a new factor to a domain's glossary.

```
/study-eval-glossary neuro add
```

### Edit Factor
Modify an existing factor's definition, relationships, or group assignment.

```
/study-eval-glossary neuro edit "Factor Name"
```

## Glossary Structure

Each factor in any domain's glossary has:

| Field | Type | Description |
|-------|------|-------------|
| `id` | int | Unique numeric identifier |
| `def` | string | Human-readable definition |
| `rel` | list[tuple] | Relationship keywords (evidence cues for AI) |
| `tag` | string | "Quantitative", "Qualitative", or "Methodological" |
| `modes` | list[string] | Context IDs where this factor applies |
| `theory_group` | string | Theory group ID (e.g., "H1", "G2") |

## File Locations

- Neuroscience glossary: `domains/neuroscience_predictive_coding.json` (in the `glossary` key)
- Electronics glossary: `domains/electronics_architecture.json` (in the `glossary` key)
- Skill-local copies: `.claude/skills/study-eval-<domain>/glossary.json`

## Programmatic Access

```python
from core.config import load_domain_config

config = load_domain_config('domains/neuroscience_predictive_coding.json')
glossary = config['glossary']

# List factors by theory group
for factor_name, details in glossary.items():
    if details['theory_group'] == 'H1':
        print(f"  {factor_name}: {details['def']}")
```
