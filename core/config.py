"""
DomainConfig loader and validator.

Loads a domain configuration JSON file and validates its structure,
ensuring all required fields are present and cross-references are valid.
"""

import json
import os


REQUIRED_TOP_LEVEL_KEYS = ["domain", "contexts", "theory_groups", "study_types", "scoring", "glossary"]
REQUIRED_DOMAIN_KEYS = ["id", "name"]
REQUIRED_CONTEXT_KEYS = ["id", "name", "column_prefix"]
REQUIRED_THEORY_GROUP_KEYS = ["id", "name", "full_label"]
REQUIRED_STUDY_TYPE_KEYS = ["id", "label", "color", "symbol"]
REQUIRED_SCORING_KEYS = ["scale_min", "scale_max"]
REQUIRED_FACTOR_KEYS = ["id", "def", "modes", "theory_group"]


class DomainConfigError(Exception):
    """Raised when a DomainConfig is invalid."""
    pass


def load_domain_config(config_path):
    """
    Load and validate a DomainConfig JSON file.

    Args:
        config_path: Path to the JSON config file.

    Returns:
        dict: The validated configuration dictionary.

    Raises:
        DomainConfigError: If the config is invalid.
        FileNotFoundError: If the config file doesn't exist.
    """
    if not os.path.exists(config_path):
        raise FileNotFoundError(f"DomainConfig not found: {config_path}")

    with open(config_path, "r") as f:
        config = json.load(f)

    validate_domain_config(config)
    return config


def validate_domain_config(config):
    """
    Validate a DomainConfig dictionary.

    Checks:
    - All required top-level keys present
    - All required sub-keys present in each section
    - Cross-references: glossary modes reference valid context IDs
    - Cross-references: glossary theory_group references valid theory group IDs
    - Column prefixes are unique

    Args:
        config: Dictionary to validate.

    Raises:
        DomainConfigError: If validation fails.
    """
    # Top-level keys
    for key in REQUIRED_TOP_LEVEL_KEYS:
        if key not in config:
            raise DomainConfigError(f"Missing required top-level key: '{key}'")

    # Domain section
    for key in REQUIRED_DOMAIN_KEYS:
        if key not in config["domain"]:
            raise DomainConfigError(f"Missing required domain key: '{key}'")

    # Contexts
    if not config["contexts"]:
        raise DomainConfigError("At least one context is required")
    context_ids = set()
    column_prefixes = set()
    for i, ctx in enumerate(config["contexts"]):
        for key in REQUIRED_CONTEXT_KEYS:
            if key not in ctx:
                raise DomainConfigError(f"Context [{i}] missing required key: '{key}'")
        if ctx["id"] in context_ids:
            raise DomainConfigError(f"Duplicate context ID: '{ctx['id']}'")
        context_ids.add(ctx["id"])
        if ctx["column_prefix"] in column_prefixes:
            raise DomainConfigError(f"Duplicate column_prefix: '{ctx['column_prefix']}'")
        column_prefixes.add(ctx["column_prefix"])

    # Theory groups
    if not config["theory_groups"]:
        raise DomainConfigError("At least one theory group is required")
    group_ids = set()
    for i, grp in enumerate(config["theory_groups"]):
        for key in REQUIRED_THEORY_GROUP_KEYS:
            if key not in grp:
                raise DomainConfigError(f"Theory group [{i}] missing required key: '{key}'")
        if grp["id"] in group_ids:
            raise DomainConfigError(f"Duplicate theory group ID: '{grp['id']}'")
        group_ids.add(grp["id"])

    # Study types
    if not config["study_types"]:
        raise DomainConfigError("At least one study type is required")
    for i, st in enumerate(config["study_types"]):
        for key in REQUIRED_STUDY_TYPE_KEYS:
            if key not in st:
                raise DomainConfigError(f"Study type [{i}] missing required key: '{key}'")

    # Scoring
    for key in REQUIRED_SCORING_KEYS:
        if key not in config["scoring"]:
            raise DomainConfigError(f"Missing required scoring key: '{key}'")

    # Glossary
    if not config["glossary"]:
        raise DomainConfigError("At least one glossary factor is required")
    for factor_name, details in config["glossary"].items():
        for key in REQUIRED_FACTOR_KEYS:
            if key not in details:
                raise DomainConfigError(f"Factor '{factor_name}' missing required key: '{key}'")
        # Validate modes reference valid context IDs
        for mode in details["modes"]:
            if mode not in context_ids:
                raise DomainConfigError(
                    f"Factor '{factor_name}' references unknown context '{mode}'. "
                    f"Valid contexts: {sorted(context_ids)}"
                )
        # Validate theory_group references valid group ID
        if details["theory_group"] not in group_ids:
            raise DomainConfigError(
                f"Factor '{factor_name}' references unknown theory group '{details['theory_group']}'. "
                f"Valid groups: {sorted(group_ids)}"
            )


def get_context_by_id(config, context_id):
    """Get a context definition by its ID."""
    for ctx in config["contexts"]:
        if ctx["id"] == context_id:
            return ctx
    return None


def get_theory_group_by_id(config, group_id):
    """Get a theory group definition by its ID."""
    for grp in config["theory_groups"]:
        if grp["id"] == group_id:
            return grp
    return None


def get_factors_by_group(config, group_id):
    """Get all glossary factors belonging to a specific theory group."""
    return {
        name: details
        for name, details in config["glossary"].items()
        if details["theory_group"] == group_id
    }


def get_factors_for_context(config, context_id):
    """Get all glossary factors applicable to a specific context."""
    return {
        name: details
        for name, details in config["glossary"].items()
        if context_id in details["modes"]
    }


def get_study_type_labels(config):
    """Get list of study type display labels."""
    return [st["label"] for st in config["study_types"]]


def get_study_type_color_map(config):
    """Get mapping from lowercase study type label to color."""
    return {st["label"].lower(): st["color"] for st in config["study_types"]}


def get_study_type_symbol_map(config):
    """Get mapping from lowercase study type label to plotly symbol."""
    return {st["label"].lower(): st["symbol"] for st in config["study_types"]}
