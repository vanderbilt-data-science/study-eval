"""
Generic study benchmark dashboard.

Parameterized by DomainConfig — supports N contexts, N theory groups,
and configurable study types. Replaces the hardcoded NeuroBenchmarkDashboard.
"""

import pandas as pd
import numpy as np
import json
import io
import os
import re
import collections

from .columns import (
    make_column_name, make_count_column, make_average_column,
    sanitize_factor_name, get_metadata_columns,
)


# Persistence helpers

def save_glossary(gloss_data, path):
    os.makedirs(path, exist_ok=True)
    file_path = os.path.join(path, "glossary_data.json")
    with open(file_path, "w") as f:
        json.dump(gloss_data, f, indent=4)
    print(f"Saved glossary to {file_path}")


def load_glossary(path):
    file_path = os.path.join(path, "glossary_data.json")
    if os.path.exists(file_path):
        with open(file_path, "r") as f:
            return json.load(f)
    return None


def save_table(df, path):
    os.makedirs(path, exist_ok=True)
    file_path = os.path.join(path, "table_data.csv")
    df.to_csv(file_path, index=False)
    print(f"Saved table to {file_path}")


def load_table(path):
    file_path = os.path.join(path, "table_data.csv")
    if os.path.exists(file_path):
        return pd.read_csv(file_path)
    return None


def save_metadata(meta, path):
    os.makedirs(path, exist_ok=True)
    file_path = os.path.join(path, "metadata_data.json")
    with open(file_path, "w") as f:
        json.dump(meta, f, indent=4)


def load_metadata(path):
    file_path = os.path.join(path, "metadata_data.json")
    if os.path.exists(file_path):
        with open(file_path, "r") as f:
            return json.load(f)
    return None


class StudyBenchmarkDashboard:
    """
    Domain-agnostic interactive benchmark dashboard.

    Parameterized by a DomainConfig dictionary, this dashboard:
    - Creates N context tabs (not hardcoded LO/GO)
    - Groups factors by N theory groups (not hardcoded H1/H2/H3)
    - Supports configurable study types
    - Uses dynamic column naming from config
    """

    def __init__(self, domain_config, initial_glossary=None, initial_df_benchmark=None,
                 initial_study_metadata=None, model_save_path=".", app_verbose=False):
        """
        Args:
            domain_config: Full DomainConfig dictionary.
            initial_glossary: Optional override glossary (defaults to config glossary).
            initial_df_benchmark: Optional initial DataFrame.
            initial_study_metadata: Optional metadata dict.
            model_save_path: Directory for saving data files.
            app_verbose: Enable debug output.
        """
        self.config = domain_config
        self.glossary = initial_glossary or dict(domain_config["glossary"])
        self.factors_config = list(self.glossary.keys())
        self.study_metadata = initial_study_metadata or {}
        self.model_save_path = model_save_path
        self.app_verbose = app_verbose

        # Context and group lookups
        self.contexts = domain_config["contexts"]
        self.theory_groups = domain_config["theory_groups"]
        self.study_types = domain_config["study_types"]

        # Standardize initial DataFrame
        if initial_df_benchmark is not None:
            self.df_benchmark = self._standardize_df_format(initial_df_benchmark)
        else:
            self.df_benchmark = pd.DataFrame()

        # Widget storage: {context_id: {factor_name: {'check': widget, 'slider': widget}}}
        self.widgets_by_context = {ctx["id"]: {} for ctx in self.contexts}

        # Will be set up by display_ui() if ipywidgets available
        self.out_table = None
        self.out_status = None

    def _standardize_df_format(self, df_input):
        """
        Standardize a DataFrame to the canonical flat format.

        Ensures all metadata columns, factor columns, count columns,
        and average columns exist with proper naming.
        """
        df = df_input.copy()

        # Ensure metadata columns
        for col in get_metadata_columns():
            if col not in df.columns:
                df[col] = "Unknown" if col != "Year_" else "YYYY"

        # Ensure all glossary factor columns exist
        for factor_name, details in self.glossary.items():
            for ctx in self.contexts:
                if ctx["id"] in details.get("modes", []):
                    col = make_column_name(ctx["column_prefix"], factor_name)
                    if col not in df.columns:
                        df[col] = np.nan

        # Recalculate counts and averages
        df = self._recalculate_counts_and_averages(df)

        # Order columns
        canonical = self._get_canonical_column_order()
        final_cols = [c for c in canonical if c in df.columns]
        extra_cols = [c for c in df.columns if c not in final_cols]
        final_cols.extend(extra_cols)
        final_cols = list(dict.fromkeys(final_cols))

        if not df.empty and final_cols:
            df = df[final_cols].copy()

        return df

    def _recalculate_counts_and_averages(self, df):
        """Recalculate count and average columns for all contexts and groups."""
        if df.empty:
            return df

        for ctx in self.contexts:
            # Count non-NaN factors
            factor_cols = []
            for factor_name, details in self.glossary.items():
                if ctx["id"] in details.get("modes", []):
                    col = make_column_name(ctx["column_prefix"], factor_name)
                    if col in df.columns:
                        factor_cols.append(col)

            count_col = make_count_column(ctx["column_prefix"])
            df[count_col] = df[factor_cols].notna().sum(axis=1) if factor_cols else 0

            # Averages per theory group
            for grp in self.theory_groups:
                group_factor_cols = []
                for factor_name, details in self.glossary.items():
                    if (details.get("theory_group") == grp["id"] and
                            ctx["id"] in details.get("modes", [])):
                        col = make_column_name(ctx["column_prefix"], factor_name)
                        if col in df.columns:
                            group_factor_cols.append(col)

                avg_col = make_average_column(ctx["column_prefix"], grp["id"], grp["name"])
                if group_factor_cols:
                    df[avg_col] = df[group_factor_cols].mean(axis=1, skipna=True).fillna(0.0)
                else:
                    df[avg_col] = 0.0

        return df

    def _get_canonical_column_order(self):
        """Build canonical column order from config."""
        cols = list(get_metadata_columns())

        # Counts
        for ctx in self.contexts:
            cols.append(make_count_column(ctx["column_prefix"]))

        # Averages (interleaved)
        for grp in self.theory_groups:
            for ctx in self.contexts:
                cols.append(make_average_column(ctx["column_prefix"], grp["id"], grp["name"]))

        # Individual factors (sorted by name, interleaved by context)
        for factor_name in sorted(self.glossary.keys()):
            for ctx in self.contexts:
                if ctx["id"] in self.glossary[factor_name].get("modes", []):
                    cols.append(make_column_name(ctx["column_prefix"], factor_name))

        return cols

    def add_evaluation_result(self, result, model_name):
        """
        Add an AI evaluation result to the benchmark.

        Args:
            result: Dict from get_study_eval() with 'evaluations', 'first_author', etc.
            model_name: Name of the AI model used.
        """
        author = str(result.get("first_author") or "Unknown").strip()
        year = str(result.get("publication_year") or "YYYY").strip()
        study_type = result.get("study_type", self.study_types[0]["label"] if self.study_types else "Unknown")

        row_data = {
            "Study_Name_": author,
            "Year_": year,
            "Agent_": model_name,
            "Type_": study_type,
        }

        evaluations = result.get("evaluations", {})
        for ctx in self.contexts:
            ctx_evals = evaluations.get(ctx["id"], {})
            for factor_name in self.factors_config:
                if ctx["id"] in self.glossary[factor_name].get("modes", []):
                    col = make_column_name(ctx["column_prefix"], factor_name)
                    row_data[col] = ctx_evals.get(factor_name, np.nan)

        new_row_df = pd.DataFrame([row_data])
        new_row_df = self._standardize_df_format(new_row_df)

        # Align columns
        for col in self.df_benchmark.columns:
            if col not in new_row_df.columns:
                new_row_df[col] = np.nan
        for col in new_row_df.columns:
            if col not in self.df_benchmark.columns:
                self.df_benchmark[col] = np.nan
        new_row_df = new_row_df[self.df_benchmark.columns]

        self.df_benchmark = pd.concat([self.df_benchmark, new_row_df], ignore_index=True)
        self.df_benchmark = self._filter_empty_studies(self.df_benchmark)

        # Update metadata
        study_id = f"{author} et al. ({year}) ({model_name})"
        self.study_metadata[study_id] = {
            "First Author": author, "Year": year, "Type": study_type,
        }

        save_table(self.df_benchmark, self.model_save_path)
        save_metadata(self.study_metadata, self.model_save_path)

    def _filter_empty_studies(self, df):
        """Remove rows where all context counts are 0."""
        if df.empty:
            return df

        count_cols = [make_count_column(ctx["column_prefix"]) for ctx in self.contexts]
        existing_count_cols = [c for c in count_cols if c in df.columns]
        if not existing_count_cols:
            return df

        # Recalculate counts first
        df = self._recalculate_counts_and_averages(df)

        mask = df[existing_count_cols].sum(axis=1) > 0
        return df[mask].copy()

    def display_ui(self):
        """
        Render the interactive dashboard UI with ipywidgets.

        Creates:
        - Metadata input fields
        - N-context tabbed scoring panels
        - Save/export buttons
        - Benchmark table display
        """
        import ipywidgets as widgets
        from IPython.display import display, clear_output

        self.out_table = widgets.Output()
        self.out_status = widgets.Output()

        style_desc = {"description_width": "200px"}
        layout_slider = widgets.Layout(width="60%")
        layout_meta = widgets.Layout(width="45%")

        # Metadata inputs
        meta_author = widgets.Text(placeholder="Smith", description="Author:",
                                   style={"description_width": "80px"}, layout=layout_meta)
        meta_year = widgets.Text(placeholder="2024", description="Year:",
                                 style={"description_width": "80px"}, layout=layout_meta)
        type_options = [st["label"] for st in self.study_types]
        meta_type = widgets.Dropdown(options=type_options, description="Type:",
                                     style={"description_width": "80px"}, layout=layout_meta)

        domain_name = self.config["domain"]["name"]

        # Scoring panels — one tab per context
        tab_children = []
        tab_titles = []
        for ctx in self.contexts:
            ctx_widgets = {}
            rows = []
            # Group factors by theory group
            grouped = {grp["id"]: [] for grp in self.theory_groups}
            grouped["Other"] = []
            for factor_name in self.factors_config:
                if ctx["id"] not in self.glossary[factor_name].get("modes", []):
                    continue
                grp_id = self.glossary[factor_name].get("theory_group", "Other")
                if grp_id in grouped:
                    grouped[grp_id].append(factor_name)
                else:
                    grouped["Other"].append(factor_name)

            first = True
            for grp in self.theory_groups:
                factors = sorted(grouped.get(grp["id"], []))
                if not factors:
                    continue
                if not first:
                    rows.append(widgets.HTML('<hr style="border: 1px solid #ddd; margin: 10px 0;">'))
                first = False
                rows.append(widgets.HTML(f"<b>{grp['full_label']}</b>"))
                for factor_name in factors:
                    chk = widgets.Checkbox(value=True, indent=False, layout=widgets.Layout(width="30px"))
                    slider = widgets.FloatSlider(
                        value=0.0, min=self.config["scoring"]["scale_min"],
                        max=self.config["scoring"]["scale_max"], step=0.01,
                        description=f"{factor_name} ({grp['id']})",
                        style=style_desc, layout=layout_slider,
                    )
                    def on_check_change(change, s=slider):
                        s.disabled = not change["new"]
                    chk.observe(on_check_change, names="value")
                    ctx_widgets[factor_name] = {"check": chk, "slider": slider}
                    rows.append(widgets.HBox([chk, slider]))

            # Other group
            other_factors = sorted(grouped.get("Other", []))
            if other_factors:
                rows.append(widgets.HTML('<hr style="border: 1px solid #ddd; margin: 10px 0;">'))
                rows.append(widgets.HTML("<b>Other</b>"))
                for factor_name in other_factors:
                    chk = widgets.Checkbox(value=True, indent=False, layout=widgets.Layout(width="30px"))
                    slider = widgets.FloatSlider(
                        value=0.0, min=self.config["scoring"]["scale_min"],
                        max=self.config["scoring"]["scale_max"], step=0.01,
                        description=factor_name, style=style_desc, layout=layout_slider,
                    )
                    ctx_widgets[factor_name] = {"check": chk, "slider": slider}
                    rows.append(widgets.HBox([chk, slider]))

            self.widgets_by_context[ctx["id"]] = ctx_widgets
            tab_children.append(widgets.VBox(rows))
            tab_titles.append(f"{ctx['name']} ({ctx['id']})")

        tabs = widgets.Tab(children=tab_children)
        for i, title in enumerate(tab_titles):
            tabs.set_title(i, title)

        # Save handler
        def save_study_handler(b):
            row_data = {
                "Study_Name_": meta_author.value.strip() or "Unknown",
                "Year_": meta_year.value.strip() or "YYYY",
                "Agent_": "Manual",
                "Type_": meta_type.value,
            }
            for ctx in self.contexts:
                ctx_w = self.widgets_by_context[ctx["id"]]
                for factor_name, w in ctx_w.items():
                    col = make_column_name(ctx["column_prefix"], factor_name)
                    row_data[col] = w["slider"].value if w["check"].value else np.nan

            new_row = pd.DataFrame([row_data])
            new_row = self._standardize_df_format(new_row)
            for col in self.df_benchmark.columns:
                if col not in new_row.columns:
                    new_row[col] = np.nan
            for col in new_row.columns:
                if col not in self.df_benchmark.columns:
                    self.df_benchmark[col] = np.nan
            new_row = new_row[self.df_benchmark.columns]
            self.df_benchmark = pd.concat([self.df_benchmark, new_row], ignore_index=True)
            self.df_benchmark = self._filter_empty_studies(self.df_benchmark)
            save_table(self.df_benchmark, self.model_save_path)
            with self.out_table:
                clear_output(wait=True)
                if not self.df_benchmark.empty:
                    display(self.df_benchmark)

        btn_save = widgets.Button(description="Save Study to Table", button_style="success", icon="save")
        btn_save.on_click(save_study_handler)

        def export_handler(b):
            export_path = os.path.join(self.model_save_path, f"{self.config['domain']['id']}_benchmark_export.csv")
            self.df_benchmark.to_csv(export_path, index=False)
            with self.out_status:
                print(f"Exported to {export_path}")

        btn_export = widgets.Button(description="Export Table (CSV)", button_style="warning", icon="download")
        btn_export.on_click(export_handler)

        # Assemble UI
        ui = widgets.VBox([
            widgets.HTML(f"<h2>Study Benchmark: {domain_name}</h2>"),
            widgets.HBox([meta_author, meta_year]),
            meta_type,
            widgets.HTML("<br><b>Score Factors</b><br><i>Uncheck box if Factor is N/A.</i>"),
            tabs,
            widgets.HBox([btn_save, btn_export]),
            widgets.HTML("<hr><h3>Benchmark Table</h3>"),
            self.out_table,
            self.out_status,
        ])

        with self.out_table:
            if not self.df_benchmark.empty:
                display(self.df_benchmark)

        display(ui)
        return ui

    def save_benchmark_to_csv(self, filename=None):
        """Export the benchmark DataFrame to CSV."""
        if filename is None:
            filename = f"{self.config['domain']['id']}_benchmark_export.csv"
        path = os.path.join(self.model_save_path, filename)
        self.df_benchmark.to_csv(path, index=False)
        print(f"Saved to {path}")
        return path
