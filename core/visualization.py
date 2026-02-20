"""
Visualization functions for the study evaluation framework.

Provides domain-agnostic scatter plots, agent comparison charts,
and summary statistics. Dispatches visualization type based on
the number of theory groups in the domain config.
"""

import numpy as np


def scatter_dispatch(config, study_labels, study_type_labels, group_averages, title="Hypothesis Space"):
    """
    Dispatch to the appropriate scatter visualization based on theory group count.

    Args:
        config: DomainConfig dictionary.
        study_labels: List of study label strings.
        study_type_labels: List of study type strings (lowercase).
        group_averages: Dict mapping group_id to list of average values per study.
        title: Plot title.

    Returns:
        plotly Figure object.
    """
    n_groups = len(config["theory_groups"])
    if n_groups == 1:
        return scatter_1d(config, study_labels, study_type_labels, group_averages, title)
    elif n_groups == 2:
        return scatter_2d(config, study_labels, study_type_labels, group_averages, title)
    elif n_groups == 3:
        return scatter_3d(config, study_labels, study_type_labels, group_averages, title)
    else:
        return radar_chart(config, study_labels, study_type_labels, group_averages, title)


def _get_style_maps(config):
    """Build color and symbol maps from config study types."""
    color_map = {}
    symbol_map = {}
    for st in config["study_types"]:
        key = st["label"].lower()
        color_map[key] = st["color"]
        symbol_map[key] = st["symbol"]
    return color_map, symbol_map


def scatter_3d(config, study_labels, study_type_labels, group_averages, title="Hypothesis Space"):
    """
    Generate a 3D scatter plot for domains with 3 theory groups.

    Axes map to theory groups in order: X=group[0], Y=group[2], Z=group[1].
    This matches the original neuroscience layout (X=H1, Y=H3, Z=H2).
    """
    import plotly.graph_objects as go

    groups = config["theory_groups"]
    g0_id, g1_id, g2_id = groups[0]["id"], groups[1]["id"], groups[2]["id"]
    g0_vals = group_averages[g0_id]
    g1_vals = group_averages[g1_id]
    g2_vals = group_averages[g2_id]

    color_map, symbol_map = _get_style_maps(config)
    default_color = "#95a5a6"
    default_symbol = "circle"

    scale_min = config["scoring"]["scale_min"]
    scale_max = config["scoring"]["scale_max"]

    fig = go.Figure()

    # Group by study type for legend
    unique_types = sorted(set(study_type_labels), key=lambda x: x == "our data")
    for s_type in unique_types:
        indices = [i for i, x in enumerate(study_type_labels) if x == s_type]

        # Filter out (0,0,0) points
        filtered = [(study_labels[i], g0_vals[i], g1_vals[i], g2_vals[i])
                     for i in indices
                     if not (g0_vals[i] == 0.0 and g1_vals[i] == 0.0 and g2_vals[i] == 0.0)]
        if not filtered:
            continue

        texts, x_vals, z_vals, y_vals = zip(*filtered)

        c = color_map.get(s_type, default_color)
        s = symbol_map.get(s_type, default_symbol)

        fig.add_trace(go.Scatter3d(
            x=list(x_vals),    # Group 0 (H1)
            y=list(y_vals),    # Group 2 (H3)
            z=list(z_vals),    # Group 1 (H2)
            mode="markers",
            name=s_type.capitalize() if s_type != "our data" else s_type,
            marker=dict(size=6, color=c, symbol=s, opacity=1.0, line=dict(width=0)),
            hovertemplate=(
                "<b>%{text}</b><br>"
                f"Type: {s_type}<br>"
                f"{groups[0]['full_label']}: %{{x}}<br>"
                f"{groups[1]['full_label']}: %{{z}}<br>"
                f"{groups[2]['full_label']}: %{{y}}<extra></extra>"
            ),
            text=list(texts),
        ))

    # Projection lines
    for i in range(len(study_labels)):
        x_val, z_val, y_val = g0_vals[i], g1_vals[i], g2_vals[i]
        if x_val == 0.0 and z_val == 0.0 and y_val == 0.0:
            continue
        s_type = study_type_labels[i]
        c = color_map.get(s_type, default_color)
        for coords in [
            ([x_val, x_val], [y_val, y_val], [z_val, scale_min]),
            ([x_val, x_val], [y_val, scale_min], [z_val, z_val]),
            ([x_val, scale_min], [y_val, y_val], [z_val, z_val]),
        ]:
            fig.add_trace(go.Scatter3d(
                x=coords[0], y=coords[1], z=coords[2],
                mode="lines", showlegend=False, hoverinfo="none",
                line=dict(color=c, width=1, dash="dash"),
            ))

    def axis_style(title_text):
        return dict(
            title=dict(text=title_text, font=dict(size=12, color="black")),
            range=[scale_min - 0.2, scale_max + 0.2],
            tickmode="array", tickvals=[scale_min, 0, scale_max],
            ticktext=["Disagree", "", "Agree"],
            backgroundcolor="white", gridcolor="lightgrey", gridwidth=1,
            showgrid=True, zerolinecolor="black", zerolinewidth=2,
            showline=True, linecolor="black", linewidth=1,
        )

    fig.update_layout(
        title=dict(text=title, x=0.5, y=0.95, xanchor="center", yanchor="top", font=dict(size=20, color="black")),
        scene=dict(
            xaxis=axis_style(groups[0]["full_label"].upper()),
            yaxis=axis_style(groups[2]["full_label"].upper()),
            zaxis=axis_style(groups[1]["full_label"].upper()),
            aspectmode="cube",
        ),
        margin=dict(l=0, r=0, b=0, t=0),
        legend=dict(yanchor="top", y=0.9, xanchor="left", x=0.05, bgcolor="rgba(255,255,255,0.8)"),
        paper_bgcolor="white",
    )

    output_filename = f"hypothesis_space_3d_{title.replace(' ', '_').replace('(', '').replace(')', '')}.html"
    fig.write_html(output_filename)
    print(f"Plot saved to {output_filename}")
    return fig


def scatter_2d(config, study_labels, study_type_labels, group_averages, title="Hypothesis Space"):
    """Generate a 2D scatter plot for domains with 2 theory groups."""
    import plotly.graph_objects as go

    groups = config["theory_groups"]
    g0_vals = group_averages[groups[0]["id"]]
    g1_vals = group_averages[groups[1]["id"]]

    color_map, symbol_map = _get_style_maps(config)
    default_color = "#95a5a6"
    default_symbol = "circle"
    scale_min = config["scoring"]["scale_min"]
    scale_max = config["scoring"]["scale_max"]

    fig = go.Figure()
    unique_types = sorted(set(study_type_labels))
    for s_type in unique_types:
        indices = [i for i, x in enumerate(study_type_labels) if x == s_type]
        filtered = [(study_labels[i], g0_vals[i], g1_vals[i]) for i in indices
                     if not (g0_vals[i] == 0.0 and g1_vals[i] == 0.0)]
        if not filtered:
            continue
        texts, x_vals, y_vals = zip(*filtered)
        c = color_map.get(s_type, default_color)
        s = symbol_map.get(s_type, default_symbol)
        # Map plotly 3d symbols to 2d equivalents
        symbol_2d = {"circle": "circle", "diamond": "diamond", "x": "x", "square": "square"}.get(s, "circle")
        fig.add_trace(go.Scatter(
            x=list(x_vals), y=list(y_vals), mode="markers", name=s_type.capitalize(),
            marker=dict(size=10, color=c, symbol=symbol_2d),
            text=list(texts), hovertemplate="<b>%{text}</b><br>%{x:.2f}, %{y:.2f}<extra></extra>",
        ))

    fig.update_layout(
        title=title,
        xaxis=dict(title=groups[0]["full_label"], range=[scale_min - 0.2, scale_max + 0.2]),
        yaxis=dict(title=groups[1]["full_label"], range=[scale_min - 0.2, scale_max + 0.2]),
        plot_bgcolor="white", paper_bgcolor="white",
    )
    output_filename = f"hypothesis_space_2d_{title.replace(' ', '_')}.html"
    fig.write_html(output_filename)
    print(f"Plot saved to {output_filename}")
    return fig


def scatter_1d(config, study_labels, study_type_labels, group_averages, title="Score Distribution"):
    """Generate a 1D strip plot for domains with 1 theory group."""
    import plotly.graph_objects as go

    groups = config["theory_groups"]
    g0_vals = group_averages[groups[0]["id"]]

    color_map, _ = _get_style_maps(config)
    default_color = "#95a5a6"

    fig = go.Figure()
    for s_type in sorted(set(study_type_labels)):
        indices = [i for i, x in enumerate(study_type_labels) if x == s_type]
        fig.add_trace(go.Scatter(
            x=[study_labels[i] for i in indices],
            y=[g0_vals[i] for i in indices],
            mode="markers", name=s_type.capitalize(),
            marker=dict(size=10, color=color_map.get(s_type, default_color)),
        ))
    fig.update_layout(
        title=title, yaxis_title=groups[0]["full_label"],
        xaxis=dict(tickangle=45), plot_bgcolor="white", paper_bgcolor="white",
    )
    output_filename = f"score_distribution_1d_{title.replace(' ', '_')}.html"
    fig.write_html(output_filename)
    print(f"Plot saved to {output_filename}")
    return fig


def radar_chart(config, study_labels, study_type_labels, group_averages, title="Hypothesis Space"):
    """Generate a radar/spider chart for domains with 4+ theory groups."""
    import plotly.graph_objects as go

    groups = config["theory_groups"]
    categories = [g["full_label"] for g in groups]
    color_map, _ = _get_style_maps(config)
    default_color = "#95a5a6"

    fig = go.Figure()
    for i, label in enumerate(study_labels):
        values = [group_averages[g["id"]][i] for g in groups]
        values.append(values[0])  # Close the polygon
        s_type = study_type_labels[i]
        fig.add_trace(go.Scatterpolar(
            r=values, theta=categories + [categories[0]],
            fill="toself", name=label, opacity=0.5,
            line=dict(color=color_map.get(s_type, default_color)),
        ))
    fig.update_layout(
        title=title,
        polar=dict(radialaxis=dict(range=[config["scoring"]["scale_min"], config["scoring"]["scale_max"]])),
        paper_bgcolor="white",
    )
    output_filename = f"hypothesis_space_radar_{title.replace(' ', '_')}.html"
    fig.write_html(output_filename)
    print(f"Plot saved to {output_filename}")
    return fig


def agent_compare(df_melted_data, context_filter, title, config):
    """
    Create N-subplot comparison of agent scores, one subplot per theory group.

    Args:
        df_melted_data: Melted DataFrame with columns:
            Context, Model Name, Model Family, Base Study ID, + group_id columns
        context_filter: Context ID to filter by (e.g., "LO").
        title: Plot title.
        config: DomainConfig dictionary.

    Returns:
        plotly Figure or None.
    """
    import plotly.graph_objects as go
    from plotly.subplots import make_subplots

    groups = config["theory_groups"]
    n_groups = len(groups)

    filtered_df = df_melted_data[
        (df_melted_data["Context"] == context_filter) &
        (~df_melted_data["Model Family"].isin(["Manual", "unknown", "local_uncategorized"]))
    ].copy()

    if filtered_df.empty:
        print(f"No non-manual AI data found for context: {context_filter}.")
        return None

    subplot_titles = [f"{g['full_label']} Scores ({context_filter})" for g in groups]
    fig = make_subplots(rows=n_groups, cols=1, shared_xaxes=False,
                        vertical_spacing=0.1, subplot_titles=subplot_titles)

    unique_models = filtered_df["Model Name"].unique()
    colors = ["red", "blue", "green", "orange", "purple", "brown", "pink", "grey", "teal", "darkblue"]
    model_color_map = {model: colors[i % len(colors)] for i, model in enumerate(unique_models)}
    study_order = sorted(filtered_df["Base Study ID"].unique())

    for i, grp in enumerate(groups):
        for model_name in unique_models:
            model_data = filtered_df[filtered_df["Model Name"] == model_name]
            fig.add_trace(go.Scatter(
                x=model_data["Base Study ID"],
                y=model_data[grp["id"]],
                mode="markers", name=model_name,
                legendgroup=model_name, showlegend=(i == 0),
                marker=dict(color=model_color_map[model_name], size=8),
                hovertemplate=(
                    f"<b>Study:</b> %{{x}}<br>"
                    f"<b>Model:</b> {model_name}<br>"
                    f"<b>Group:</b> {grp['full_label']}<br>"
                    f"<b>Score:</b> %{{y:.2f}}<extra></extra>"
                ),
            ), row=i + 1, col=1)

        fig.update_xaxes(
            title_text="Study (Year)" if i == n_groups - 1 else "", tickangle=45,
            tickmode="array", tickvals=study_order, automargin=True,
            showticklabels=(i == n_groups - 1), showgrid=True,
            gridcolor="lightgrey", gridwidth=1, row=i + 1, col=1,
        )
        scale_min = config["scoring"]["scale_min"]
        scale_max = config["scoring"]["scale_max"]
        fig.update_yaxes(
            title_text=f"{grp['id']} Score",
            range=[scale_min - 0.1, scale_max + 0.1],
            showgrid=True, gridcolor="lightgrey", gridwidth=1,
            row=i + 1, col=1,
        )

    fig.update_layout(
        title_text=title, height=300 * n_groups, width=1200,
        showlegend=True, hovermode="closest",
        plot_bgcolor="white", paper_bgcolor="white",
        margin=dict(l=50, r=50, t=100, b=100),
    )

    output_filename = f"{title.replace(' ', '_').replace('(', '').replace(')', '')}.html"
    fig.write_html(output_filename)
    print(f"Plot saved to {output_filename}")
    return fig


def agent_compare_summary(df_melted_data, title, config):
    """
    Create summary comparison: average scores bar chart + distance matrix heatmap.

    Args:
        df_melted_data: Melted DataFrame.
        title: Plot title.
        config: DomainConfig dictionary.

    Returns:
        plotly Figure or None.
    """
    import plotly.graph_objects as go
    from plotly.subplots import make_subplots
    import pandas as pd

    groups = config["theory_groups"]
    group_ids = [g["id"] for g in groups]

    filtered_df = df_melted_data[
        ~df_melted_data["Model Family"].isin(["Manual", "unknown", "local_uncategorized"])
    ].copy()

    if filtered_df.empty:
        print(f"No non-manual AI data found for summary.")
        return None

    fig = make_subplots(
        rows=2, cols=1,
        subplot_titles=("Average Scores per Model", "Distance Matrix (Squared Difference)"),
        vertical_spacing=0.1, row_heights=[0.6, 0.4],
    )

    unique_models = filtered_df["Model Name"].unique()
    colors = ["red", "blue", "green", "orange", "purple", "brown", "pink", "grey", "teal", "darkblue"]
    model_color_map = {model: colors[i % len(colors)] for i, model in enumerate(unique_models)}

    # Melt group columns
    context_ids = [ctx["id"] for ctx in config["contexts"]]
    avg_scores_melted = filtered_df.melt(
        id_vars=["Model Name", "Context", "Base Study ID", "Model Family"],
        value_vars=group_ids, var_name="Group", value_name="Score",
    )
    avg_scores_for_plot = avg_scores_melted.groupby(["Model Name", "Context", "Group"])["Score"].mean().reset_index()
    avg_scores_for_plot["X_Category"] = avg_scores_for_plot["Context"] + "-" + avg_scores_for_plot["Group"]

    x_order = [f"{ctx}-{g}" for ctx in context_ids for g in group_ids]
    avg_scores_for_plot["X_Category"] = pd.Categorical(avg_scores_for_plot["X_Category"], categories=x_order, ordered=True)
    avg_scores_for_plot.sort_values(by="X_Category", inplace=True)

    for model_name in unique_models:
        model_data = avg_scores_for_plot[avg_scores_for_plot["Model Name"] == model_name]
        fig.add_trace(go.Bar(
            x=model_data["X_Category"], y=model_data["Score"],
            name=model_name, marker_color=model_color_map[model_name], showlegend=True,
        ), row=1, col=1)

    scale_min = config["scoring"]["scale_min"]
    scale_max = config["scoring"]["scale_max"]
    fig.update_yaxes(title_text="Average Score", range=[scale_min - 0.1, scale_max + 0.1], row=1, col=1)
    fig.update_xaxes(title_text="Context-Group", tickangle=45, automargin=True, row=1, col=1)

    # Distance matrix
    mch_data = avg_scores_for_plot.copy()
    mch_data["MCH_Label"] = mch_data["Model Name"] + "-" + mch_data["Context"] + "-" + mch_data["Group"]

    context_sort = {ctx: i for i, ctx in enumerate(context_ids)}
    group_sort = {g: i for i, g in enumerate(group_ids)}
    mch_data["Sort_Key"] = mch_data.apply(
        lambda r: (context_sort.get(r["Context"], 99), group_sort.get(r["Group"], 99), r["Model Name"]), axis=1
    )
    mch_data = mch_data.sort_values(by="Sort_Key").drop(columns=["Sort_Key"])

    labels = mch_data["MCH_Label"].tolist()
    scores = mch_data["Score"].tolist()
    n = len(labels)
    dist_matrix = np.zeros((n, n))
    for r in range(n):
        for c in range(n):
            dist_matrix[r, c] = (scores[r] - scores[c]) ** 2

    fig.add_trace(go.Heatmap(
        z=dist_matrix, x=labels, y=labels, colorscale="Viridis",
        colorbar=dict(title="Squared Difference"),
    ), row=2, col=1)

    fig.update_layout(
        title_text=title, height=1000, width=1200,
        showlegend=True, hovermode="closest",
        plot_bgcolor="white", paper_bgcolor="white",
        margin=dict(l=50, r=50, t=100, b=100),
        xaxis2=dict(tickangle=-45, automargin=True, tickfont=dict(size=8)),
        yaxis2=dict(automargin=True, tickfont=dict(size=8)),
    )

    output_filename = f"{title.replace(' ', '_')}_summary.html"
    fig.write_html(output_filename)
    print(f"Plot saved to {output_filename}")
    return fig
