from __future__ import annotations

import altair as alt
import pandas as pd
import streamlit as st

BIO_PALETTE = [
    "#00f5d4",  # bioluminescent cyan
    "#38bdf8",  # assay sky
    "#a855f7",  # receptor violet
    "#f43f5e",  # assay coral
    "#f59e0b",  # amber hit
    "#10b981",  # emerald lead
]


def apply_biolab_theme() -> None:
    st.markdown(
        """
        <style>
        /* pharmascreen-biolab-theme */
        .stApp {
            background:
                radial-gradient(circle at 12% 10%, rgba(0, 245, 212, 0.12), transparent 36%),
                radial-gradient(circle at 88% 18%, rgba(168, 85, 247, 0.14), transparent 40%),
                radial-gradient(circle at 50% 100%, rgba(245, 158, 11, 0.08), transparent 45%),
                #070b12 !important;
            color: #eef6ff !important;
        }
        [data-testid="stHeader"] {
            background: rgba(7, 11, 18, 0.72) !important;
            backdrop-filter: blur(10px);
        }
        [data-testid="stSidebar"] {
            background: linear-gradient(180deg, #0b1220 0%, #070b12 100%) !important;
            border-right: 1px solid rgba(56, 189, 248, 0.22);
        }
        [data-testid="stExpander"] details {
            background: linear-gradient(145deg, rgba(13, 21, 36, 0.92), rgba(9, 14, 25, 0.92)) !important;
            border: 1px solid rgba(0, 245, 212, 0.22) !important;
            border-radius: 14px !important;
            box-shadow: 0 10px 30px rgba(0, 0, 0, 0.45);
        }
        [data-testid="stExpander"] summary {
            color: #f4f9ff !important;
            font-weight: 600;
        }
        [data-testid="stDataFrame"], [data-testid="stTable"] {
            background: rgba(10, 16, 29, 0.92) !important;
            border: 1px solid rgba(168, 85, 247, 0.25) !important;
            border-radius: 12px !important;
        }
        [data-testid="stVegaLiteChart"] {
            background: linear-gradient(160deg, rgba(12, 19, 34, 0.94), rgba(18, 14, 34, 0.90)) !important;
            border: 1px solid rgba(56, 189, 248, 0.28) !important;
            border-radius: 14px !important;
            padding: 10px 12px 4px 12px;
            box-shadow: 0 0 28px rgba(0, 245, 212, 0.08);
        }
        .stDownloadButton button, .stButton button {
            background: linear-gradient(90deg, #00d4b6 0%, #38bdf8 50%, #a855f7 100%) !important;
            color: #061018 !important;
            font-weight: 700 !important;
            border: none !important;
            border-radius: 10px !important;
        }

        /* Vega-Lite / Streamlit chart action menus & popovers */
        .vega-embed summary,
        [data-testid="stActionButton"] button,
        [data-testid="stElementToolbar"] button,
        div[data-baseweb="popover"] ul,
        div[data-baseweb="popover"] li,
        div[data-baseweb="popover"] [role="menu"],
        div[data-baseweb="popover"] [role="menuitem"],
        .vegawrapper .vega-actions,
        .vega-actions a {
            background: #0b1322 !important;
            background-image: none !important;
            color: #e6f1ff !important;
            border-color: rgba(0, 245, 212, 0.35) !important;
        }
        .vega-embed summary svg,
        [data-testid="stActionButton"] svg,
        [data-testid="stElementToolbar"] svg,
        div[data-baseweb="popover"] svg {
            color: #00f5d4 !important;
            fill: #00f5d4 !important;
            stroke: #00f5d4 !important;
        }
        .vega-actions a:hover,
        div[data-baseweb="popover"] [role="menuitem"]:hover,
        [data-testid="stActionButton"] button:hover,
        [data-testid="stElementToolbar"] button:hover {
            background: rgba(0, 245, 212, 0.16) !important;
            color: #ffffff !important;
        }
        
        /* pharmascreen-dark-alerts-and-canvas */
        [data-testid="stAlert"],
        [data-testid="stAlert"] > div,
        div[role="alert"] {
            background: linear-gradient(135deg, rgba(14, 24, 42, 0.96), rgba(24, 18, 44, 0.94)) !important;
            color: #e6f6ff !important;
            border: 1px solid rgba(0, 245, 212, 0.35) !important;
            border-radius: 12px !important;
        }
        [data-testid="stAlert"] p,
        [data-testid="stAlert"] span,
        div[role="alert"] p {
            color: #e6f6ff !important;
        }
        [data-testid="stExpander"] [data-testid="stExpanderDetails"],
        [data-testid="stExpander"] details > div {
            background: rgba(9, 14, 25, 0.92) !important;
            color: #eef6ff !important;
        }
        .vega-embed,
        .vega-embed .chart-wrapper,
        .vega-embed canvas,
        .vega-embed svg {
            background: #0b1322 !important;
            background-color: #0b1322 !important;
        }

        </style>
        """,
        unsafe_allow_html=True,
    )


def render_feature_importance_chart(imp_df: pd.DataFrame, title: str = "Baseline Feature Importance") -> None:
    df = imp_df.reset_index()
    feat_col = df.columns[0]
    val_col = df.columns[1] if len(df.columns) > 1 else "importance"
    df = df.rename(columns={feat_col: "feature", val_col: "importance"}).sort_values("importance", ascending=False)

    chart = (
        alt.Chart(df)
        .mark_bar(
            cornerRadiusTopLeft=8,
            cornerRadiusTopRight=8,
            stroke="#e2e8f0",
            strokeOpacity=0.18,
            strokeWidth=0.8,
        )
        .encode(
            x=alt.X(
                "feature:N",
                sort="-y",
                title=None,
                axis=alt.Axis(
                    labelAngle=-32,
                    labelColor="#cbd5e1",
                    labelLimit=240,
                    ticks=False,
                    domainColor="#334155",
                ),
            ),
            y=alt.Y(
                "importance:Q",
                title="Importance",
                axis=alt.Axis(
                    labelColor="#94a3b8",
                    titleColor="#00f5d4",
                    gridColor="rgba(148, 163, 184, 0.14)",
                    domainColor="#334155",
                ),
            ),
            color=alt.Color(
                "importance:Q",
                legend=None,
                scale=alt.Scale(
                    range=["#2563eb", "#00f5d4", "#a855f7", "#f59e0b"],
                ),
            ),
            tooltip=[
                alt.Tooltip("feature:N", title="Descriptor"),
                alt.Tooltip("importance:Q", title="Importance", format=".4f"),
            ],
        )
        .properties(
            title=alt.TitleParams(
                text=title,
                color="#f8fafc",
                fontSize=16,
                anchor="start",
                offset=10,
            ),
            height=340,
            background="transparent",
        )
        .configure_view(strokeWidth=0, fill="#0b1322")
    )
    st.altair_chart(chart, use_container_width=True)
