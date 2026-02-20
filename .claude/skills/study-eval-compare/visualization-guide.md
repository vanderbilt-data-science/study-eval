# Visualization Guide

## 3D Scatter Plot (3 Theory Groups)

For domains with exactly 3 theory groups (e.g., neuroscience H1/H2/H3):

- **X-axis**: Theory Group 1 average scores
- **Y-axis**: Theory Group 3 average scores
- **Z-axis**: Theory Group 2 average scores
- **Color**: Study type (from `config.study_types[].color`)
- **Symbol**: Study type (from `config.study_types[].symbol`)
- **Projection lines**: Dashed lines from each point to the axis planes
- **Range**: `[scale_min - 0.2, scale_max + 0.2]`
- **Tick labels**: "Disagree" at min, "Agree" at max

## 2D Scatter Plot (2 Theory Groups)

- **X-axis**: Theory Group 1 average
- **Y-axis**: Theory Group 2 average
- Same color/symbol coding as 3D

## 1D Strip Plot (1 Theory Group)

- **X-axis**: Study labels
- **Y-axis**: Theory Group 1 average
- Color-coded by study type

## Radar/Spider Chart (4+ Theory Groups)

- One axis per theory group
- Each study is a polygon
- Color-coded by study type

## Agent Comparison Chart

For each context, creates N subplots (one per theory group):
- **X-axis**: Study names (categorical)
- **Y-axis**: Score values [-1.0, 1.0]
- **Traces**: One per model, color-coded
- **Legend**: Grouped by model name, shown only on first subplot

Excludes models: "Manual", "unknown", "local_uncategorized"

## Agent Comparison Summary

Two-subplot figure:
1. **Bar chart**: Average scores per model, grouped by context-hypothesis categories (e.g., LO-H1, LO-H2, GO-H1, ...)
2. **Heatmap**: NxN distance matrix of squared differences between model-context-hypothesis combinations

## Customization

All visualizations read labels, colors, and symbols from the DomainConfig. To customize:
- Change `theory_groups[].full_label` for axis titles
- Change `study_types[].color` and `.symbol` for visual encoding
- Change `contexts[].name` for subplot/tab titles

## Output

All plots are saved as interactive HTML files with filenames derived from the title parameter.
