"""
Prompt generation for the study evaluation framework.

Creates AI evaluation prompts from DomainConfig templates,
filling in context definitions, scoring scales, glossary definitions,
and study text.
"""


def build_context_definitions(config):
    """
    Build the context definitions string for the logic prompt.

    Args:
        config: DomainConfig dictionary.

    Returns:
        str: Formatted context definitions.
    """
    lines = []
    for ctx in config["contexts"]:
        lines.append(f"   - **{ctx['id']} ({ctx['name']})**: {ctx.get('description', '')}")
    return "\n".join(lines)


def build_scoring_scale(config):
    """
    Build the scoring scale string for the logic prompt.

    Args:
        config: DomainConfig dictionary.

    Returns:
        str: Formatted scoring scale.
    """
    lines = []
    for entry in config["scoring"].get("scale_descriptions", []):
        for score, desc in entry.items():
            lines.append(f"   - `{score}`: {desc}.")
    granularity = config["scoring"].get("granularity_note", "")
    if granularity:
        lines.append(f"   - *Granularity*: {granularity}")
    return "\n".join(lines)


def build_glossary_definitions(config):
    """
    Build the full glossary definitions string for the logic prompt.

    Args:
        config: DomainConfig dictionary.

    Returns:
        str: Formatted glossary definitions.
    """
    lines = []
    for factor_name, details in config["glossary"].items():
        definition = details.get("def", "No definition provided.")
        theory_group = details.get("theory_group", "General")

        raw_rel = details.get("rel", [])
        rel_parts = []
        if isinstance(raw_rel, list):
            for r in raw_rel:
                if isinstance(r, (list, tuple)) and len(r) >= 3:
                    rel_parts.append(f"{r[0]} {r[2]} {r[1]}")
                else:
                    rel_parts.append(str(r))
            rel = ", ".join(rel_parts)
        else:
            rel = str(raw_rel)

        lines.append(
            f"- {factor_name}:\n"
            f"  Definition: {definition}\n"
            f"  Theory Group: {theory_group}\n"
            f"  Related to: {rel}\n"
        )
    return "\n".join(lines)


def build_context_eval_blocks(config):
    """
    Build the evaluation output blocks for the task template.

    For each context, generates a variable assignment template like:
        lo_evaluations = {
            "Factor Name": 0.8,
            ...
        }

    Args:
        config: DomainConfig dictionary.

    Returns:
        str: Formatted evaluation blocks.
    """
    blocks = []
    for ctx in config["contexts"]:
        var_name = f"{ctx['id'].lower()}_evaluations"
        block_lines = [f'{var_name} = {{']
        factors_for_ctx = [
            name for name, details in config["glossary"].items()
            if ctx["id"] in details["modes"]
        ]
        for factor_name in factors_for_ctx:
            block_lines.append(f'    "{factor_name}": 0.0,')
        block_lines.append("}")
        blocks.append("\n".join(block_lines))
    return "\n".join(blocks)


def build_glossary_keys_list(config):
    """
    Build the glossary keys list string for the task template.

    Args:
        config: DomainConfig dictionary.

    Returns:
        str: Newline-separated list of factor names.
    """
    return "\n".join(f"- {name}" for name in config["glossary"].keys())


def create_prompt(study_text, config):
    """
    Create the full evaluation prompt from a DomainConfig and study text.

    Fills in all template placeholders in the 4-part prompt system:
    1. Role — sets the expert persona
    2. Logic — context definitions, scoring scale, glossary
    3. Constraints — evaluation rules
    4. Task — study text + required output format

    Args:
        study_text: The extracted text from the paper being evaluated.
        config: DomainConfig dictionary.

    Returns:
        str: The complete prompt string ready for AI model submission.
    """
    prompts = config.get("prompts", {})

    # Build template variables
    template_vars = {
        "domain_name": config["domain"]["name"],
        "domain_description": config["domain"].get("description", ""),
        "context_definitions": build_context_definitions(config),
        "context_ids_csv": ", ".join(ctx["id"] for ctx in config["contexts"]),
        "scoring_scale": build_scoring_scale(config),
        "scale_min": config["scoring"]["scale_min"],
        "scale_max": config["scoring"]["scale_max"],
        "full_glossary_definitions": build_glossary_definitions(config),
        "study_text": study_text,
        "glossary_keys": build_glossary_keys_list(config),
        "context_eval_blocks": build_context_eval_blocks(config),
    }

    # Fill each prompt part
    role = prompts.get("role", "").format(**template_vars)
    logic = prompts.get("logic", "").format(**template_vars)
    constraints = prompts.get("constraints", "").format(**template_vars)
    task = prompts.get("task_template", "").format(**template_vars)

    # Combine
    raw_prompt = f"{role}\n{logic}\n{constraints}\n{task}"
    return raw_prompt.strip()


def create_prompt_from_parts(study_text, glossary_data, p_role, p_logic_formatted, p_constraints, p_task_template):
    """
    Legacy-compatible prompt assembly from pre-formatted parts.

    This mirrors the original create_prompt_hpc() function for backward
    compatibility with the existing notebook.

    Args:
        study_text: Study text to insert into template.
        glossary_data: Glossary dictionary (used for key listing).
        p_role: Pre-formatted role prompt.
        p_logic_formatted: Pre-formatted logic prompt.
        p_constraints: Pre-formatted constraints prompt.
        p_task_template: Task template with {study_text} and {glossary_keys} placeholders.

    Returns:
        str: Complete prompt string.
    """
    glossary_keys = "\n".join(f"- {name}" for name in glossary_data.keys())
    raw_prompt = (
        p_role + "\n" +
        p_logic_formatted + "\n" +
        p_constraints + "\n" +
        p_task_template.format(
            study_text=study_text,
            glossary_keys=glossary_keys
        )
    )
    return raw_prompt.strip()
