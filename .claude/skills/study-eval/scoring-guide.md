# Universal Scoring Methodology

## Scoring Scale

The default scoring scale ranges from **-1.0 to +1.0** with `np.nan` for unaddressed factors.

| Score | Meaning |
|-------|---------|
| +1.0 | Strong quantitative evidence SUPPORTS the factor |
| +0.6 | Moderate evidence SUPPORTS the factor |
| +0.2 | Weak evidence SUPPORTS the factor |
| 0.0 | No evidence found, or neutral/contradictory result |
| -0.2 | Weak evidence AGAINST the factor |
| -0.6 | Moderate evidence AGAINST the factor |
| -1.0 | Strong quantitative evidence CONTRADICTS the factor |
| np.nan | Factor is NOT mentioned or cannot be evaluated |

Use intermediate floats (e.g., 0.8, -0.3) for precision.

## Key Distinction: 0.0 vs np.nan

- **0.0**: The study addresses the factor but finds no evidence or a neutral result
- **np.nan**: The study does not mention or address the factor at all

When in doubt, prefer `np.nan` over `0.0` to avoid false negatives.

## Evidence Priority

1. **Direct quantitative results** (figures, tables, statistics) — highest weight
2. **Qualitative descriptions** — acceptable when quantitative data unavailable
3. **Methodological observations** — for "Methodological" tagged factors

## Context Independence

Each context must be scored independently. A study may strongly support a factor in one context (+1.0) while contradicting it in another (-1.0). Do not average or conflate scores across contexts.

## Reasoning Log

For every non-`np.nan` score, the reasoning log should cite:
- The specific section, figure, or table providing evidence
- Why the score was assigned at that magnitude
- For `np.nan` scores on factors expected to be present: why it was marked as not addressed
- For `0.0` scores: what evidence was considered and why it was neutral
