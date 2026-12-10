from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

from datasets import DATASETS


BASE_DIR = Path(__file__).resolve().parent
RESULTS_DIR = BASE_DIR / "results"
COMPARISON_FILE = RESULTS_DIR / "ga_cplex_comparison.csv"
SCENARIOS = list(DATASETS)
STATUS_LABELS = {"Feasible": "Faisable", "Infeasible": "Infaisable"}
SCENARIO_DETAILS = {
    "S0": "S0 · Baseline — problème original",
    "S1": "S1 · Poids — 5 / 8 / 6 t",
    "S2": "S2 · Volumes — 3000 / 4000 / 3000",
    "S3": "S3 · Disponibilités — 8 / 6 / 10 / 5 t",
    "S4": "S4 · Volume cargo — 700 / 850 / 750 / 600",
    "S5": "S5 · Minimum transporté — 45 %",
    "S6": "S6 · Équilibrage — 10 / 12 / 6",
}
SCENARIO_PAGE_LABELS = {
    "S0": "S0 · Référence",
    "S1": "S1 · Poids",
    "S2": "S2 · Volumes",
    "S3": "S3 · Disponibilités",
    "S4": "S4 · Volume cargo",
    "S5": "S5 · Minimum",
    "S6": "S6 · Équilibrage",
}
SCENARIO_DESCRIPTIONS = {
    "S0": "Cas de référence : paramètres initiaux, sans perturbation.",
    "S1": "Capacités de poids des compartiments fixées à 5, 8 et 6 tonnes.",
    "S2": "Capacités de volume des compartiments fixées à 3 000, 4 000 et 3 000.",
    "S3": "Disponibilités des quatre marchandises fixées à 8, 6, 10 et 5 tonnes.",
    "S4": "Volumes par tonne des marchandises fixés à 700, 850, 750 et 600.",
    "S5": "La quantité minimale à transporter est fixée à 45 %.",
    "S6": "Coefficients d’équilibrage des compartiments fixés à 10, 12 et 6.",
}
SCENARIO_PURPOSES = {
    "S0": "Point de référence pour comparer les effets des six perturbations.",
    "S1": "Évaluer l’effet de limites de poids plus strictes.",
    "S2": "Évaluer l’effet de limites de volume plus strictes.",
    "S3": "Mesurer la sensibilité à une disponibilité réduite des marchandises.",
    "S4": "Tester le chargement de marchandises plus volumineuses.",
    "S5": "Mesurer l’effet d’une exigence minimale de transport plus élevée.",
    "S6": "Comparer un profil d’équilibrage différent entre compartiments.",
}


st.set_page_config(
    page_title="GA équilibré | Comparateur CPLEX",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)


def load_comparison():
    if not COMPARISON_FILE.is_file():
        raise FileNotFoundError(
            f"Résultats absents : {COMPARISON_FILE}. "
            "Lancez d'abord `python main.py` dans GA_with_balance."
        )

    try:
        comparison = pd.read_csv(COMPARISON_FILE)
    except (OSError, pd.errors.ParserError) as error:
        raise ValueError(f"Lecture du fichier de résultats impossible : {error}") from error

    required_columns = {
        "Dataset",
        "Status",
        "Best Profit",
        "CPU Time",
        "CPLEX Status",
        "CPLEX Profit",
        "CPLEX CPU Time",
        "Relative Profit Gap (%)",
    }
    missing_columns = required_columns.difference(comparison.columns)
    if missing_columns:
        raise ValueError(
            "Colonnes absentes du tableau de comparaison : "
            + ", ".join(sorted(missing_columns))
        )
    if comparison["Dataset"].duplicated().any():
        raise ValueError("Le tableau contient plusieurs lignes pour un même scénario.")

    missing_scenarios = set(SCENARIOS).difference(comparison["Dataset"])
    if missing_scenarios:
        raise ValueError(
            "Scénarios absents : " + ", ".join(sorted(missing_scenarios))
        )

    comparison = comparison.set_index("Dataset").loc[SCENARIOS].reset_index()
    for column in (
        "Best Profit",
        "CPU Time",
        "CPLEX Profit",
        "CPLEX CPU Time",
        "Relative Profit Gap (%)",
    ):
        comparison[column] = pd.to_numeric(comparison[column], errors="coerce")

    if not comparison["Status"].isin(STATUS_LABELS).all():
        raise ValueError("Le tableau contient un état GA inconnu.")
    if not comparison["CPLEX Status"].eq(comparison["Status"]).all():
        raise ValueError("Les états de faisabilité GA et CPLEX ne correspondent pas.")

    feasible = comparison["Status"].eq("Feasible")
    if comparison.loc[feasible, ["Best Profit", "CPLEX Profit"]].isna().any().any():
        raise ValueError("Un scénario faisable doit avoir les deux profits renseignés.")

    return comparison


def profit_chart(frame, view):
    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.16,
        subplot_titles=("GA avec équilibre", "CPLEX"),
    )
    series = (
        ("Best Profit", "GA avec équilibre", "#758F9D", "circle", 1),
        ("CPLEX Profit", "CPLEX", "#C48778", "diamond", 2),
    )
    for column, label, color, symbol, row in series:
        if view == "Barres séparées":
            trace = go.Bar(
                x=frame["Dataset"],
                y=frame[column],
                name=label,
                marker_color=color,
                hovertemplate="%{x}<br>Profit : %{y:,.2f}<extra>"
                + label
                + "</extra>",
            )
        else:
            trace = go.Scatter(
                x=frame["Dataset"],
                y=frame[column],
                mode="lines+markers",
                name=label,
                connectgaps=False,
                line={"color": color, "width": 3, "shape": "spline"},
                marker={"color": color, "size": 10, "symbol": symbol},
                hovertemplate="%{x}<br>Profit : %{y:,.2f}<extra>"
                + label
                + "</extra>",
            )
        fig.add_trace(trace, row=row, col=1)
    fig.update_layout(
        title="Profit par scénario",
        hovermode="x unified",
        showlegend=False,
        margin={"t": 70, "b": 35},
        barmode="group",
    )
    fig.update_xaxes(title_text="Scénario", row=2, col=1)
    fig.update_yaxes(title_text="Profit", tickprefix="$", tickformat=",.0f")
    if view == "Courbes séparées":
        finite_profits = pd.concat(
            [frame["Best Profit"], frame["CPLEX Profit"]]
        ).dropna()
        if not finite_profits.empty:
            lower = finite_profits.min()
            upper = finite_profits.max()
            padding = max((upper - lower) * 0.18, upper * 0.015)
            fig.update_yaxes(range=[max(0, lower - padding), upper + padding])
    fig = style_chart(fig)
    fig.update_layout(height=500)
    return fig


def cpu_chart(frame):
    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.18,
        subplot_titles=("GA avec équilibre", "CPLEX"),
    )
    fig.add_trace(
        go.Bar(
            x=frame["Dataset"],
            y=frame["CPU Time"],
            name="GA avec équilibre",
            marker_color="#758F9D",
            texttemplate="%{y:.6f} s",
            textposition="outside",
            cliponaxis=False,
            hovertemplate="%{x}<br>Temps CPU : %{y:.6f} s<extra>GA équilibré</extra>",
        ),
        row=1,
        col=1,
    )
    fig.add_trace(
        go.Bar(
            x=frame["Dataset"],
            y=frame["CPLEX CPU Time"],
            name="CPLEX",
            marker_color="#C48778",
            texttemplate="%{y:.6f} s",
            textposition="outside",
            hovertemplate="%{x}<br>Temps CPU : %{y:.6f} s<extra>CPLEX</extra>",
        ),
        row=2,
        col=1,
    )
    for _, missing_row in frame.loc[frame["CPU Time"].isna()].iterrows():
        label = (
            "Non lancé"
            if missing_row["Status"] == "Infeasible"
            else "N/D"
        )
        fig.add_annotation(
            x=missing_row["Dataset"],
            y=0,
            text=label,
            yshift=14,
            showarrow=False,
            font={"color": "#77716a", "size": 11},
            row=1,
            col=1,
        )
    fig.update_layout(
        title="Temps CPU par scénario",
        showlegend=False,
        margin={"t": 70, "b": 35},
    )
    fig.update_yaxes(title_text="Secondes", row=1, col=1)
    fig.update_yaxes(title_text="Secondes", row=2, col=1)
    fig.update_xaxes(title_text="Scénario", row=2, col=1)
    for column, row, multiplier in (
        ("CPU Time", 1, 1.2),
        ("CPLEX CPU Time", 2, 1.35),
    ):
        maximum = frame[column].max()
        if pd.notna(maximum) and maximum > 0:
            fig.update_yaxes(range=[0, maximum * multiplier], row=row, col=1)
    fig = style_chart(fig)
    fig.update_layout(height=500)
    return fig


def display_cpu_note(frame):
    missing_times = frame["CPLEX CPU Time"].isna()
    if missing_times.any():
        message = (
            "Temps CPU CPLEX non fourni"
            if missing_times.all()
            else "Temps CPU CPLEX manquant pour certains scénarios"
        )
        st.markdown(
            f'<div class="chart-note">{message}</div>',
            unsafe_allow_html=True,
        )


def gap_chart(frame):
    feasible = frame.loc[frame["Status"].eq("Feasible")].copy()
    colors = [
        "#C48778" if value > 0 else "#829889"
        for value in feasible["Relative Profit Gap (%)"].fillna(0)
    ]
    fig = go.Figure(
        go.Bar(
            x=feasible["Dataset"],
            y=feasible["Relative Profit Gap (%)"],
            marker_color=colors,
            hovertemplate="%{x}<br>Écart relatif : %{y:.3f}%<extra></extra>",
        )
    )
    fig.add_hline(y=0, line_color="#9b9288", line_width=1)
    fig.update_layout(
        title="Écart relatif (CPLEX − GA) / CPLEX",
        xaxis_title="Scénario",
        yaxis_title="Écart relatif (%)",
        margin={"t": 60, "b": 20},
    )
    return style_chart(fig)


def style_chart(fig):
    fig.update_layout(
        template="plotly_white",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"color": "#46433f", "family": "Inter, sans-serif"},
        height=390,
    )
    fig.update_xaxes(showgrid=False, linecolor="#ded7cd")
    fig.update_yaxes(gridcolor="#eee9e1", zerolinecolor="#d5cdc2")
    return fig


def display_results_table(frame):
    table = frame[
        [
            "Dataset",
            "Status",
            "Best Profit",
            "CPLEX Profit",
            "Relative Profit Gap (%)",
            "CPU Time",
            "CPLEX CPU Time",
        ]
    ].rename(
        columns={
            "Dataset": "Scénario",
            "Status": "État",
            "Best Profit": "Profit GA",
            "CPLEX Profit": "Profit CPLEX",
            "Relative Profit Gap (%)": "Écart relatif (%)",
            "CPU Time": "Temps CPU GA (s)",
            "CPLEX CPU Time": "Temps CPU CPLEX (s)",
        }
    )
    table.insert(1, "Perturbation", table["Scénario"].map(SCENARIO_DETAILS))
    table["État"] = table["État"].map(STATUS_LABELS)
    return table


def scenario_parameter_table(scenario_data):
    def format_values(values, suffix=""):
        return " / ".join(f"{value:g}" for value in values) + suffix

    return pd.DataFrame(
        [
            ("Capacité de poids par compartiment", format_values(scenario_data["W"], " t")),
            ("Capacité de volume par compartiment", format_values(scenario_data["V"])),
            ("Disponibilité des marchandises", format_values(scenario_data["D"], " t")),
            ("Volume par tonne", format_values(scenario_data["VOL"])),
            ("Profit par tonne", format_values(scenario_data["PROFIT"], " $")),
            ("Minimum total à transporter", f"{scenario_data['min_percentage']:.0%}"),
            ("Coefficients d’équilibrage", format_values(scenario_data["balance_weights"])),
        ],
        columns=["Paramètre", "Valeur"],
    )


def display_scenario_page(results, scenario):
    row = results.loc[results["Dataset"].eq(scenario)].iloc[0]
    scenario_data = DATASETS[scenario]

    st.markdown(
        f'<p class="eyebrow">{scenario} · DÉTAIL DU SCÉNARIO</p>',
        unsafe_allow_html=True,
    )
    st.title(SCENARIO_PAGE_LABELS[scenario])
    st.write(SCENARIO_DESCRIPTIONS[scenario])

    metrics = st.columns(4)
    metrics[0].metric("Faisabilité", STATUS_LABELS[row["Status"]])
    metrics[1].metric(
        "Profit GA équilibré",
        f"${row['Best Profit']:,.2f}" if pd.notna(row["Best Profit"]) else "N/D",
    )
    metrics[2].metric(
        "Profit CPLEX",
        f"${row['CPLEX Profit']:,.2f}" if pd.notna(row["CPLEX Profit"]) else "N/D",
    )
    metrics[3].metric(
        "Écart de profit",
        f"{row['Relative Profit Gap (%)']:.3f}%"
        if pd.notna(row["Relative Profit Gap (%)"])
        else "N/D",
    )

    if row["Status"] == "Feasible":
        profit_column, cpu_column = st.columns(2)
        with profit_column:
            with st.container(border=True):
                st.plotly_chart(
                    profit_chart(
                        results.loc[results["Dataset"].eq(scenario)],
                        "Barres séparées",
                    ),
                    width="stretch",
                    key=f"{scenario}_profit_chart",
                )
        with cpu_column:
            with st.container(border=True):
                scenario_result = results.loc[results["Dataset"].eq(scenario)]
                st.plotly_chart(
                    cpu_chart(scenario_result),
                    width="stretch",
                    key=f"{scenario}_cpu_chart",
                )
                display_cpu_note(scenario_result)
    else:
        st.info(
            "Ce scénario est infaisable avec les contraintes définies. "
            "Aucun temps GA ni profit GA n’est calculé; le temps CPLEX reste affiché."
        )
        scenario_result = results.loc[results["Dataset"].eq(scenario)]
        with st.container(border=True):
            st.plotly_chart(
                cpu_chart(scenario_result),
                width="stretch",
                key=f"{scenario}_cpu_chart",
            )
            display_cpu_note(scenario_result)

    st.subheader("Paramètres appliqués")
    st.dataframe(
        scenario_parameter_table(scenario_data),
        hide_index=True,
        width="stretch",
    )

    if row["Status"] == "Feasible":
        solution_path = RESULTS_DIR / f"{scenario}_best_solution.npy"
        if not solution_path.is_file():
            st.warning(f"Fichier de solution absent : {solution_path.name}.")
            return

        solution = np.load(solution_path, allow_pickle=False)
        if solution.ndim != 2 or solution.shape[0] != 3:
            st.error(f"Format de solution inattendu : {solution.shape}.")
        else:
            cargo_names = [f"C{i + 1}" for i in range(solution.shape[1])]
            solution_table = pd.DataFrame(
                solution,
                index=["Avant", "Milieu", "Arrière"],
                columns=cargo_names,
            )
            st.subheader("Chargement GA par compartiment")
            st.dataframe(
                solution_table.style.format("{:.3f}"),
                width="stretch",
            )


def display_guide_page(results):
    st.markdown(
        """
        <section class="hero">
          <div>
            <p class="eyebrow">Guide interactif · S0 à S6</p>
            <h1>Comprendre les scénarios et les graphiques</h1>
            <p>Découvrez ce que chaque scénario modifie et comment interpréter
            les résultats du GA équilibré et de CPLEX.</p>
          </div>
          <div class="hero-chip">Guide de lecture</div>
        </section>
        """,
        unsafe_allow_html=True,
    )
    st.markdown(
        "**S0** est le cas de référence. **S1 à S6** modifient un paramètre à la "
        "fois afin de montrer comment une contrainte différente influence la "
        "faisabilité, le profit et le temps de calcul."
    )

    scenario_table = pd.DataFrame(
        [
            {
                "Scénario": SCENARIO_PAGE_LABELS[scenario],
                "Modification": SCENARIO_DESCRIPTIONS[scenario],
                "Pourquoi le tester": SCENARIO_PURPOSES[scenario],
            }
            for scenario in SCENARIOS
        ]
    )
    st.dataframe(scenario_table, hide_index=True, width="stretch")

    st.subheader("Explorer un scénario")
    scenario = st.selectbox(
        "Choisissez un scénario pour afficher ses résultats et ses graphiques",
        SCENARIOS,
        format_func=lambda value: SCENARIO_PAGE_LABELS[value],
        key="guide_scenario",
    )
    scenario_result = results.loc[results["Dataset"].eq(scenario)]
    row = scenario_result.iloc[0]
    st.markdown(f"#### {SCENARIO_PAGE_LABELS[scenario]}")
    st.write(SCENARIO_DESCRIPTIONS[scenario])
    st.info(SCENARIO_PURPOSES[scenario])

    metrics = st.columns(4)
    metrics[0].metric("Faisabilité", STATUS_LABELS[row["Status"]])
    metrics[1].metric(
        "Profit GA",
        f"${row['Best Profit']:,.2f}" if pd.notna(row["Best Profit"]) else "N/D",
    )
    metrics[2].metric(
        "Temps CPU GA",
        f"{row['CPU Time']:.6f} s" if pd.notna(row["CPU Time"]) else "Non lancé",
    )
    metrics[3].metric(
        "Temps CPU CPLEX",
        f"{row['CPLEX CPU Time']:.6f} s"
        if pd.notna(row["CPLEX CPU Time"])
        else "N/D",
    )

    profit_column, cpu_column = st.columns(2)
    with profit_column:
        if row["Status"] == "Feasible":
            st.plotly_chart(
                profit_chart(scenario_result, "Courbes séparées"),
                width="stretch",
                key="guide_profit_chart",
            )
        else:
            st.info("Aucun profit GA à tracer : le scénario est infaisable.")
    with cpu_column:
        st.plotly_chart(
            cpu_chart(scenario_result),
            width="stretch",
            key="guide_cpu_chart",
        )
        display_cpu_note(scenario_result)

    st.subheader("Paramètres du scénario sélectionné")
    st.dataframe(
        scenario_parameter_table(DATASETS[scenario]),
        hide_index=True,
        width="stretch",
    )

    st.subheader("Comment lire les graphiques")
    profit_guide, cpu_guide = st.columns(2)
    with profit_guide:
        st.markdown(
            """
            **Profit**
            - Les deux panneaux montrent les mêmes scénarios : GA en haut,
              CPLEX en bas.
            - Les profits sont exprimés en dollars; des valeurs proches
              indiquent des résultats similaires.
            - S1 et S2 sont infaisables : aucun profit GA n’est affiché.
            """
        )
    with cpu_guide:
        st.markdown(
            """
            **Temps CPU**
            - GA et CPLEX ont des panneaux séparés et donc des échelles
              verticales adaptées à leurs durées.
            - Lisez la valeur inscrite sur chaque barre; ne comparez pas
              directement la hauteur entre les deux panneaux.
            - « Non lancé » signifie que le GA n’a pas été exécuté pour un
              scénario infaisable.
            """
        )
    st.caption(
        "L’écart relatif est calculé par (profit CPLEX − profit GA) / profit "
        "CPLEX × 100. Un écart positif signifie que le profit CPLEX est supérieur."
    )


st.markdown(
    """
    <style>
    .block-container {padding-top: 1.25rem; padding-bottom: 2rem; max-width: 1680px;}
    [data-testid="stAppViewContainer"] {
        background:
            radial-gradient(ellipse at 82% 0%, rgba(189, 162, 137, 0.11), transparent 34%),
            #f6f3ee;
    }
    [data-testid="stSidebar"] {
        width: 17rem !important; min-width: 17rem !important;
        background: #fffefa; border-right: 1px solid #e9e2d9;
    }
    .hero {
        display: flex; justify-content: space-between; align-items: center;
        gap: 1rem; padding: 1.35rem 1.65rem; margin-bottom: 1.25rem;
        border: 1px solid #e9e2d9; border-radius: 16px;
        background: linear-gradient(115deg, #fffefa 35%, #f0e9df 100%);
        box-shadow: 0 8px 26px rgba(79, 67, 55, 0.06);
    }
    .hero h1 {font-size: clamp(1.5rem, 3vw, 2.15rem); margin: 0.1rem 0 0.45rem 0;}
    .hero p {color: #77716a; margin: 0;}
    .hero .eyebrow {
        color: #788f83; font-size: 0.72rem; font-weight: 700;
        letter-spacing: 0.16em; text-transform: uppercase;
    }
    .hero-chip {
        white-space: nowrap; border: 1px solid #d5c6b5;
        border-radius: 999px; padding: 0.55rem 0.85rem;
        color: #746355; background: #f4eee6;
        font-size: 0.82rem; font-weight: 600;
    }
    .chart-note {
        margin: -0.5rem 0 0.75rem; padding: 0.35rem 0.5rem;
        color: #806b5e; text-align: center; font-size: 0.82rem;
    }
    [data-testid="stSidebar"] [data-testid="stRadio"] label {
        padding: 0.3rem 0.5rem; margin: 0;
        border: 1px solid transparent; border-radius: 10px;
        transition: background 150ms ease, border-color 150ms ease;
    }
    [data-testid="stSidebar"] [data-testid="stRadio"] [role="radiogroup"] {
        gap: 0.1rem;
    }
    [data-testid="stSidebar"] [data-testid="stRadio"] label p {
        font-size: 0.9rem; line-height: 1.25;
    }
    [data-testid="stSidebar"] [data-testid="stRadio"] label:hover {
        background: #f5f2ed; border-color: #e9e2d9;
    }
    [data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) {
        background: #edf1ed; border-color: #dce5dc;
    }
    [data-testid="stMetric"] {
        min-height: 112px; background: #fffefa;
        border: 1px solid #e9e2d9; border-top: 3px solid #b89a80;
        border-radius: 14px; padding: 1rem 1.1rem;
        box-shadow: 0 6px 18px rgba(79, 67, 55, 0.05);
    }
    [data-testid="stMetricLabel"] {color: #77716a;}
    [data-testid="stMetricValue"] {color: #34312d;}
    [data-testid="stWidgetLabel"] p {color: #5f5952;}
    .stTabs [data-baseweb="tab-list"] {gap: 0.5rem; border-bottom: 1px solid #e9e2d9;}
    .stTabs [data-baseweb="tab"] {
        height: 3rem; padding: 0 1.05rem; color: #77716a;
        border-radius: 10px 10px 0 0;
    }
    .stTabs [aria-selected="true"] {color: #758f9d !important;}
    div.stButton > button, div.stDownloadButton > button {
        border: 1px solid #ddd2c5; border-radius: 9px;
        transition: all 150ms ease;
    }
    div.stButton > button:hover, div.stDownloadButton > button:hover {
        border-color: #9eaa9b; color: #5c7568;
    }
    [data-testid="stDataFrame"] {
        border: 1px solid #e9e2d9; border-radius: 12px;
        overflow: hidden;
    }
    hr {border-color: #e9e2d9;}
    </style>
    """,
    unsafe_allow_html=True,
)

with st.sidebar:
    st.header("Navigation")
    st.caption("Vue globale, guide interactif ou détail d’un scénario.")
    page = st.radio(
        "Pages du tableau de bord",
        ["overview", "guide", *SCENARIOS],
        format_func=lambda value: (
            "Vue d’ensemble · S0–S6"
            if value == "overview"
            else (
                "Guide de lecture"
                if value == "guide"
                else SCENARIO_PAGE_LABELS[value]
            )
        ),
        label_visibility="collapsed",
        key="dashboard_page",
    )
    st.divider()
    if st.button("Actualiser les résultats", width="stretch"):
        st.rerun()

try:
    results = load_comparison()
except (FileNotFoundError, ValueError) as error:
    st.error(str(error))
    st.stop()

if page == "overview":
    st.markdown(
        """
        <section class="hero">
          <div>
            <p class="eyebrow">Comparaison complète · S0 à S6</p>
            <h1>Vue d’ensemble</h1>
            <p>Comparez les résultats du GA équilibré et de CPLEX pour les sept scénarios.
            Choisissez un scénario dans le menu pour consulter ses paramètres et sa solution.</p>
          </div>
          <div class="hero-chip">7 scénarios</div>
        </section>
        """,
        unsafe_allow_html=True,
    )
    feasible_results = results.loc[results["Status"].eq("Feasible")]
    best_row = (
        feasible_results.loc[feasible_results["Best Profit"].idxmax()]
        if not feasible_results.empty
        else None
    )
    mean_gap = (
        feasible_results["Relative Profit Gap (%)"].abs().mean()
        if not feasible_results.empty
        else np.nan
    )

    metric_columns = st.columns(4)
    metric_columns[0].metric("Scénarios analysés", len(results))
    metric_columns[1].metric(
        "Faisables / infaisables",
        f"{int(results['Status'].eq('Feasible').sum())} / "
        f"{int(results['Status'].eq('Infeasible').sum())}",
    )
    metric_columns[2].metric(
        "Meilleur profit GA",
        f"${best_row['Best Profit']:,.2f}" if best_row is not None else "N/D",
        best_row["Dataset"] if best_row is not None else None,
    )
    metric_columns[3].metric(
        "Écart moyen absolu au CPLEX",
        f"{mean_gap:.3f}%" if pd.notna(mean_gap) else "N/D",
    )

    view_controls, chart_hint = st.columns([1, 3])
    with view_controls:
        profit_view = st.radio(
            "Présentation du profit",
            ["Courbes séparées", "Barres séparées"],
            horizontal=True,
            key="profit_chart_view",
        )
    with chart_hint:
        st.caption(
            "Les résultats GA et CPLEX sont séparés pour faciliter la lecture. "
            "Les temps exacts apparaissent au-dessus des barres; survolez-les "
            "pour afficher les détails."
        )

    overview_tab, comparison_tab = st.tabs(
        ["Vue d’ensemble", "Comparaisons avancées"]
    )

    with overview_tab:
        first_chart, second_chart = st.columns(2)
        with first_chart:
            with st.container(border=True):
                st.plotly_chart(
                    profit_chart(results, profit_view),
                    width="stretch",
                    key="overview_profit_chart",
                )
        with second_chart:
            with st.container(border=True):
                st.plotly_chart(
                    cpu_chart(results),
                    width="stretch",
                    key="overview_cpu_chart",
                )
                display_cpu_note(results)

        st.subheader("Résultats complets · S0–S6")
        st.dataframe(
            display_results_table(results),
            hide_index=True,
            width="stretch",
        )
        st.download_button(
            "Télécharger tous les résultats (CSV)",
            data=results.to_csv(index=False).encode("utf-8"),
            file_name="comparaison_ga_cplex.csv",
            mime="text/csv",
            width="stretch",
        )
    with comparison_tab:
        with st.container(border=True):
            st.plotly_chart(
                profit_chart(results, profit_view),
                width="stretch",
                key="comparison_profit_chart",
            )
        gap_column, cpu_column = st.columns(2)
        with gap_column:
            with st.container(border=True):
                st.plotly_chart(
                    gap_chart(results),
                    width="stretch",
                    key="comparison_gap_chart",
                )
        with cpu_column:
            with st.container(border=True):
                st.plotly_chart(
                    cpu_chart(results),
                    width="stretch",
                    key="comparison_cpu_chart",
                )
                display_cpu_note(results)
elif page == "guide":
    display_guide_page(results)
else:
    display_scenario_page(results, page)
