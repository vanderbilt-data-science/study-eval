---
name: study-eval-neuro
description: >
  Evaluate neuroscience papers against the TcGLO 36-factor predictive
  coding glossary. Scores for Local Oddball (LO) and Global Oddball (GO)
  contexts across H1 (Suppression), H2 (Propagation), H3 (Ubiquitousness).
allowed-tools: Read, Bash(python3 *)
argument-hint: [path-to-pdf]
---

# Neuroscience Predictive Coding Study Evaluation

Evaluate a neuroscience research paper against the 36-factor TcGLO predictive coding glossary.

## Usage

Given a path to a PDF file, this skill:
1. Extracts text from the PDF
2. Scores 36 factors across 2 contexts (LO/GO) using AI
3. Returns structured Python dictionaries with scores

## Quick Start

```python
import sys
sys.path.insert(0, '<project_root>/core')
from config import load_domain_config
from evaluation import evaluate_study
from prompts import create_prompt

config = load_domain_config('<project_root>/domains/neuroscience_predictive_coding.json')
# Then use evaluate_study() with the config
```

## Domain: Predictive Coding in Neuroscience

Evaluates predictive coding mechanisms in neuroscience studies by scoring evidence across:

### Contexts
- **LO (Local Oddball)**: Short-term sensory deviance (immediate deviance, change from immediate repetition, physical salience)
- **GO (Global Oddball)**: Long-term/Sequence deviance (pattern violation "aaaa" vs "aaab", deviation from expectation). GO explicitly controls for short-term adaptation.

### Theory Groups (Hypotheses)
- **H1 — Suppression** (Factors 1-12): How the brain minimizes surprise locally. Prediction inhibits; prediction-error disinhibits.
- **H2 — Propagation** (Factors 13-24): How the brain calculates and sends error signals feedforward. Prediction-error happens earlier in lower-order areas, later in higher-order areas.
- **H3 — Ubiquitousness** (Factors 25-36): Universality/conservation of the mechanism across scales, areas, species, and modalities.

### Study Types
- **Empirical**: Experimental work with biological measurements
- **Theoretical**: Conceptual/mathematical frameworks
- **Computational**: Modeling and simulation work

## Prompt System

The evaluation uses a 4-part prompt:

1. **Role**: Sets the expert neuroscientist persona for predictive coding evaluation
2. **Logic/Definitions**: Context definitions (LO/GO), scoring scale, full glossary with definitions and relationships
3. **Constraints**: Strict independence of LO/GO, no hallucination, format compliance, glossary adherence
4. **Task Template**: Study text + glossary keys → required output format

## Output Format

The AI produces executable Python code:

```python
lo_evaluations = {
    "Subtractive Inhibition (SST)": 0.8,
    "Divisive Inhibition (PV)": np.nan,
    # ... all 36 factors
}
go_evaluations = {
    "Subtractive Inhibition (SST)": 0.3,
    # ... all 36 factors
}
first_author = "Smith"
publication_year = "2024"
study_type = "Empirical"
reasoning_log_text = """..."""
```

## References

- Full glossary: `glossary.json` and `glossary-reference.md` in this skill directory
- Domain config: `domains/neuroscience_predictive_coding.json`
- Scoring methodology: `.claude/skills/study-eval/scoring-guide.md`
- Output format details: `output-format.md` in this skill directory
