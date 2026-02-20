"""
Column naming utilities for the study evaluation framework.

Provides consistent column name generation from domain config contexts
and glossary factor names.
"""


def sanitize_factor_name(factor_name):
    """
    Sanitize a factor name for use in DataFrame column names.

    Replaces spaces with underscores, removes parentheses.

    Args:
        factor_name: Original factor name (e.g., "Subtractive Inhibition (SST)")

    Returns:
        Sanitized name (e.g., "Subtractive_Inhibition_SST")
    """
    return factor_name.replace(" ", "_").replace("(", "").replace(")", "")


def make_column_name(column_prefix, factor_name):
    """
    Generate a DataFrame column name from a context prefix and factor name.

    Args:
        column_prefix: Context column prefix (e.g., "Local_Oddball")
        factor_name: Original factor name (e.g., "Subtractive Inhibition (SST)")

    Returns:
        Column name (e.g., "Local_Oddball_Subtractive_Inhibition_SST")
    """
    return f"{column_prefix}_{sanitize_factor_name(factor_name)}"


def make_count_column(column_prefix):
    """Generate the count column name for a context."""
    return f"{column_prefix}_Count"


def make_average_column(column_prefix, group_id, group_name):
    """
    Generate the averages column name for a context and theory group.

    Args:
        column_prefix: Context column prefix (e.g., "Local_Oddball")
        group_id: Theory group ID (e.g., "H1")
        group_name: Theory group name (e.g., "Suppression")

    Returns:
        Column name (e.g., "Local_Oddball_Averages_H1_(Suppression)")
    """
    group_label = f"{group_id}_({group_name})"
    return f"{column_prefix}_Averages_{group_label}"


def get_all_factor_columns(config):
    """
    Generate all factor column names for all contexts.

    Args:
        config: DomainConfig dictionary.

    Returns:
        dict: Mapping from context_id to list of (factor_name, column_name) tuples.
    """
    result = {}
    for ctx in config["contexts"]:
        columns = []
        for factor_name, details in config["glossary"].items():
            if ctx["id"] in details["modes"]:
                col_name = make_column_name(ctx["column_prefix"], factor_name)
                columns.append((factor_name, col_name))
        result[ctx["id"]] = columns
    return result


def get_all_column_names(config):
    """
    Generate a complete ordered list of all DataFrame column names.

    Returns metadata columns, count columns, average columns, and
    factor columns in canonical order.

    Args:
        config: DomainConfig dictionary.

    Returns:
        list: Ordered column names.
    """
    cols = ["Study_Name_", "Year_", "Agent_", "Type_"]

    # Count columns
    for ctx in config["contexts"]:
        cols.append(make_count_column(ctx["column_prefix"]))

    # Average columns (interleaved by theory group)
    for grp in config["theory_groups"]:
        for ctx in config["contexts"]:
            cols.append(make_average_column(ctx["column_prefix"], grp["id"], grp["name"]))

    # Factor columns (sorted by factor name, interleaved by context)
    for factor_name in sorted(config["glossary"].keys()):
        for ctx in config["contexts"]:
            if ctx["id"] in config["glossary"][factor_name]["modes"]:
                cols.append(make_column_name(ctx["column_prefix"], factor_name))

    return cols


def get_metadata_columns():
    """Return the standard metadata column names."""
    return ["Study_Name_", "Year_", "Agent_", "Type_"]
