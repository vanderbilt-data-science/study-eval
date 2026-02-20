# DomainConfig JSON Schema

## Full Schema

```json
{
  "domain": {
    "id": "string — unique identifier (snake_case)",
    "name": "string — human-readable domain name",
    "description": "string — what this domain evaluates"
  },
  "contexts": [
    {
      "id": "string — short ID (e.g., 'LO', 'HF')",
      "name": "string — full name (e.g., 'Local Oddball')",
      "column_prefix": "string — DataFrame column prefix (e.g., 'Local_Oddball')",
      "description": "string — what this context represents"
    }
  ],
  "theory_groups": [
    {
      "id": "string — short ID (e.g., 'H1', 'G1')",
      "name": "string — short name (e.g., 'Suppression')",
      "full_label": "string — display label (e.g., 'H1 (Suppression)')",
      "description": "string — what this group tests"
    }
  ],
  "study_types": [
    {
      "id": "string — type identifier (e.g., 'empirical')",
      "label": "string — display label (e.g., 'Empirical')",
      "color": "string — hex color for visualizations",
      "symbol": "string — plotly marker symbol (circle, diamond, x, square)"
    }
  ],
  "scoring": {
    "scale_min": "number — minimum score (default: -1.0)",
    "scale_max": "number — maximum score (default: 1.0)",
    "scale_descriptions": [
      {"+1.0": "Strong evidence SUPPORTS"},
      {"+0.6": "Moderate evidence SUPPORTS"},
      {"+0.2": "Weak evidence SUPPORTS"},
      {"0.0": "No evidence or Neutral"},
      {"-0.2": "Weak evidence AGAINST"},
      {"-0.6": "Moderate evidence AGAINST"},
      {"-1.0": "Strong evidence AGAINST"},
      {"np.nan": "Factor NOT mentioned or cannot be evaluated"}
    ],
    "granularity_note": "Use intermediate floats (e.g., 0.8, -0.3) for precision."
  },
  "prompts": {
    "role": "string — role prompt template with {domain.name}, {domain.description} placeholders",
    "logic": "string — definitions/logic template with {context_definitions}, {scoring_scale}, {full_glossary_definitions} placeholders",
    "constraints": "string — constraints template with {context_ids_csv} placeholder",
    "task_template": "string — task template with {study_text}, {glossary_keys}, {context_eval_blocks} placeholders"
  },
  "glossary": {
    "Factor Name": {
      "id": "number — unique factor ID",
      "def": "string — factor definition",
      "rel": "array of tuples — relationship keywords",
      "tag": "string — 'Quantitative' | 'Qualitative' | 'Methodological'",
      "modes": "array of context IDs where this factor applies",
      "theory_group": "string — theory group ID this factor belongs to"
    }
  }
}
```

## Required Fields

All top-level fields (`domain`, `contexts`, `theory_groups`, `study_types`, `scoring`, `prompts`, `glossary`) are required. Within each:

- `domain`: `id`, `name` required; `description` optional
- `contexts`: At least 1 context required. All fields required.
- `theory_groups`: At least 1 group required. `id`, `name`, `full_label` required.
- `study_types`: At least 1 type required. All fields required.
- `scoring`: `scale_min`, `scale_max` required.
- `glossary`: At least 1 factor required. `id`, `def`, `modes`, `theory_group` required per factor.

## Validation Rules

1. All `modes` values in glossary factors must reference valid `contexts[].id` values
2. All `theory_group` values in glossary factors must reference valid `theory_groups[].id` values
3. `column_prefix` values must be unique across contexts
4. Factor names must be unique (they serve as dictionary keys)
5. Factor IDs should be unique but this is not strictly enforced
