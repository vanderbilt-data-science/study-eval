---
name: study-eval-compare
description: >
  Compare evaluations across AI models for any study evaluation domain.
  Generates comparison charts, distance matrices, and agreement analysis.
allowed-tools: Read, Bash(python3 *)
argument-hint: [domain-name] [data-path]
---

# Model Comparison Skill

Domain-agnostic utility for comparing AI model evaluations of research papers.

## Usage

```
/study-eval-compare neuro path/to/benchmark_export.csv
```

## Capabilities

### 1. Per-Context Agent Comparison
Generate subplot visualizations showing each theory group's scores across models, filtered by context.

### 2. Summary Statistics
Bar chart of average scores per model, grouped by context and theory group.

### 3. Distance Matrix
NxN heatmap of squared differences between model-context-hypothesis combinations, using pairwise euclidean distances.

## Visualization Dispatch

The framework automatically selects the appropriate visualization based on theory group count:

| Groups | Visualization |
|--------|--------------|
| 1 | 1D strip plot |
| 2 | 2D scatter |
| 3 | 3D scatter (cube, with projection lines) |
| 4+ | Radar/spider chart |

## Data Format

Input CSV must have the standard flat format:
- Metadata columns: `Study_Name_`, `Year_`, `Agent_`, `Type_`
- Factor columns: `{context_prefix}_{sanitized_factor_name}`
- Average columns: `{context_prefix}_Averages_{theory_group}`
- Count columns: `{context_prefix}_Count`

## Programmatic Usage

```python
from core.config import load_domain_config
from core.visualization import scatter_dispatch, agent_compare, agent_compare_summary

config = load_domain_config('domains/neuroscience_predictive_coding.json')

# 3D scatter for 3-group domain
scatter_dispatch(config, df_benchmark)

# Agent comparison per context
for ctx in config['contexts']:
    agent_compare(df_melted, ctx['id'], f"{ctx['name']} Agent Comparison", config)
```

See `visualization-guide.md` for detailed customization options.
