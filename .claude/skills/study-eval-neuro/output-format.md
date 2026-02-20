# Neuroscience Evaluation Output Format

## Required Output Variables

The AI model must produce valid, executable Python code containing these variables:

### 1. `lo_evaluations` (dict)
Scores for all 36 glossary factors in the **Local Oddball** context.
- Keys: Exact factor names from the glossary (string)
- Values: float in [-1.0, 1.0] or `np.nan`

### 2. `go_evaluations` (dict)
Scores for all 36 glossary factors in the **Global Oddball** context.
- Keys: Exact factor names from the glossary (string)
- Values: float in [-1.0, 1.0] or `np.nan`

### 3. `first_author` (str)
Last name of the first author.

### 4. `publication_year` (str)
Four-digit publication year as string.

### 5. `study_type` (str)
One of: "Empirical", "Theoretical", "Computational"

### 6. `reasoning_log_text` (str)
Multi-line string citing specific sections/figures for each non-`np.nan` score.

## Column Mapping

When stored in the benchmark DataFrame, factors become columns:

| Factor | LO Column | GO Column |
|--------|-----------|-----------|
| Subtractive Inhibition (SST) | `Local_Oddball_Subtractive_Inhibition_SST` | `Global_Oddball_Subtractive_Inhibition_SST` |
| Precision Weighting (Gain) | `Local_Oddball_Precision_Weighting_Gain` | `Global_Oddball_Precision_Weighting_Gain` |

Plus computed columns:
- `Local_Oddball_Count` / `Global_Oddball_Count`: Number of non-NaN factors
- `Local_Oddball_Averages_H1` through `H3`: Mean scores per hypothesis group
- `Global_Oddball_Averages_H1` through `H3`: Mean scores per hypothesis group

## Example

```python
lo_evaluations = {
    "Subtractive Inhibition (SST)": 0.8,
    "Divisive Inhibition (PV)": np.nan,
    "Inhibition (GABA)": 0.5,
    "Habituation to Sequence": 0.6,
    "Synaptic Depression (Adaptation)": 0.4,
    "Activity SUPPRESSION": 0.7,
    "Selective sharpening": np.nan,
    "Alpha/Beta Mediated SUPPRESSION": 0.3,
    "VIP-Mediated Disinhibition of Prediction-error": np.nan,
    "Precision Weighting (Gain)": 0.5,
    "E/I Balance Shift": np.nan,
    "Omission Response": np.nan,
    "FEEDFORWARD Deviance Detection": 0.6,
    # ... remaining factors ...
}
```
