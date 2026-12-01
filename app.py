"""
app.py – Streamlit UI & orchestration for the AI-Powered EDA Dashboard Generator.

State management:
  All intermediate results (dataframe, profile, plan, KPIs, charts, generated
  code/image) are stored in ``st.session_state`` so that button clicks for
  code generation and image generation do NOT re-run the analysis pipeline.
  Uploading a new file resets all downstream state automatically.

Enhancements (v2):
  - Multi-step progress bar during analysis
  - Tabbed layout for results (KPIs / Charts / Insights / Code / Image)
  - Data filtering sidebar with dynamic widgets
  - KPI delta indicators with coloured arrows
  - Chart description captions
  - Polished data preview with column-type badges
  - Sidebar dataset stats widget
  - Analysis caching by prompt hash
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import traceback
from datetime import datetime
from pathlib import Path
from textwrap import dedent

import pandas as pd
import streamlit as st

# ── App-level logging ────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s  %(message)s",
)
logger = logging.getLogger(__name__)

# ── Local imports (must come after logging setup) ────────────────────────────
from config import GEMINI_API_KEY, GEMINI_BASE_URL, GEMINI_IMAGE_MODEL, GEMINI_TEXT_MODEL
from utils.data_loader import build_data_profile, load_data
from utils.eda_engine import build_charts, compute_kpis, sanitize_plan
from utils.filters import render_filters
from utils.gemini_client import GeminiClient

# ── Output directories ──────────────────────────────────────────────────────
CODE_DIR = Path("outputs/generated_code")
IMAGE_DIR = Path("outputs/generated_images")
CODE_DIR.mkdir(parents=True, exist_ok=True)
IMAGE_DIR.mkdir(parents=True, exist_ok=True)


# ── Cached Gemini client ──────────────────────────────────────────────────────

def _get_gemini_client() -> GeminiClient:
    """Singleton Gemini client – instantiated once per Streamlit server process."""
    if not GEMINI_API_KEY:
        st.error(
            "🔑 **No valid GEMINI_API_KEY found.** Create a key at "
            "https://aistudio.google.com/apikey, then paste only the key "
            "(it starts with `AIza`) into `.streamlit/secrets.toml` or `.env`, "
            "and restart the app."
        )
        st.stop()
    if not (
        GEMINI_API_KEY.startswith(("AIza", "AQ."))
        and " " not in GEMINI_API_KEY
        and len(GEMINI_API_KEY) >= 20
    ):
        st.error(
            "🔑 **GEMINI_API_KEY does not look like a Google API key.** It must "
            "be a single line starting with `AIza` or `AQ.`. Paste only the key "
            "from https://aistudio.google.com/apikey — not a curl command or code snippet."
        )
        st.stop()
    return GeminiClient(
        api_key=GEMINI_API_KEY,
        base_url=GEMINI_BASE_URL,
        text_model=GEMINI_TEXT_MODEL,
        image_model=GEMINI_IMAGE_MODEL,
    )


# ── Session-state helpers ───────────────────────────────────────────────────

_DOWNSTREAM_KEYS = [
    "df", "profile", "plan", "kpi_results", "chart_figures",
    "generated_code", "generated_image", "filename", "analysis_cache",
]


def _reset_downstream():
    """Clear all analysis results when a new file is uploaded."""
    for key in _DOWNSTREAM_KEYS:
        st.session_state.pop(key, None)


def _cache_key(profile: dict, user_request: str) -> str:
    """Compute a deterministic hash for (profile + request) to enable caching."""
    blob = json.dumps(profile, sort_keys=True, default=str) + "|" + user_request.strip().lower()
    return hashlib.sha256(blob.encode()).hexdigest()[:16]


# ── Page config ──────────────────────────────────────────────────────────────

st.set_page_config(
    page_title="Graphite · AI-Powered EDA",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ───────────────────────────────────────────────────────────
_THEME_CSS = Path(__file__).with_name("theme.css").read_text(encoding="utf-8")
st.markdown(f"<style>{_THEME_CSS}</style>", unsafe_allow_html=True)


# ── Theme helpers ────────────────────────────────────────────────────────

# Accent colours cycled across KPI cards and insight rows.
_ACCENTS = ["#22d3ee", "#8b5cf6", "#f59e0b", "#34d399", "#fb7185"]


def _render_hero(df: pd.DataFrame | None = None, profile: dict | None = None) -> None:
    """Graphic hero banner with live dataset stats when a file is loaded."""
    if df is not None:
        missing = (profile or {}).get("missing_pct", {}) or {}
        avg_missing = sum(missing.values()) / max(len(missing), 1)
        chips = (
            f'<span class="chip"><b>{df.shape[0]:,}</b> rows</span>'
            f'<span class="chip"><b>{df.shape[1]}</b> columns</span>'
            f'<span class="chip"><b>{avg_missing:.1f}%</b> missing</span>'
            f'<span class="chip"><b>AI</b> planned</span>'
        )
        lede = (
            "Your dataset is loaded. Ask a question below and Gemini designs the "
            "KPI and chart plan — every figure is computed in Python."
        )
    else:
        chips = (
            '<span class="chip"><b>AI</b> planned</span>'
            '<span class="chip"><b>10</b> chart types</span>'
            '<span class="chip"><b>0</b> hallucinated numbers</span>'
        )
        lede = (
            "Upload a CSV or Excel file and Gemini decides what to analyse — KPIs, "
            "charts and insights, with every number computed from your data."
        )

    st.markdown(
        dedent(
            f"""
            <div class="hero">
                <div class="hero-copy">
                    <div class="eyebrow"><span class="pulse"></span> Graphite · EDA Studio</div>
                    <h1>Analysis, <span class="grad">plotted.</span></h1>
                    <p class="lede">{lede}</p>
                    <div class="hero-chips">{chips}</div>
                </div>
                <div class="hero-art" aria-hidden="true">
                    <svg viewBox="0 0 340 200" fill="none" xmlns="http://www.w3.org/2000/svg">
                        <defs>
                            <linearGradient id="gArea" x1="0" y1="0" x2="0" y2="1">
                                <stop offset="0" stop-color="#22d3ee" stop-opacity="0.38"/>
                                <stop offset="1" stop-color="#22d3ee" stop-opacity="0"/>
                            </linearGradient>
                            <linearGradient id="gLine" x1="0" y1="0" x2="1" y2="0">
                                <stop offset="0" stop-color="#22d3ee"/>
                                <stop offset="1" stop-color="#8b5cf6"/>
                            </linearGradient>
                        </defs>
                        <g stroke="rgba(148,163,184,0.16)" stroke-width="1">
                            <path d="M8 38H332M8 78H332M8 118H332M8 158H332"/>
                            <path d="M8 18V178M88 18V178M168 18V178M248 18V178M328 18V178" stroke="rgba(148,163,184,0.08)"/>
                        </g>
                        <path d="M8 152 L48 128 L88 138 L128 104 L168 116 L208 78 L248 90 L288 52 L332 60 L332 178 L8 178 Z" fill="url(#gArea)"/>
                        <path d="M8 152 L48 128 L88 138 L128 104 L168 116 L208 78 L248 90 L288 52 L332 60" stroke="url(#gLine)" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>
                        <circle cx="288" cy="52" r="10" fill="#22d3ee" opacity="0.12"/>
                        <g fill="#22d3ee">
                            <circle cx="128" cy="104" r="3.4"/>
                            <circle cx="208" cy="78" r="3.4"/>
                            <circle cx="288" cy="52" r="4.4"/>
                        </g>
                        <g fill="#8b5cf6" opacity="0.55">
                            <rect x="18" y="164" width="8" height="10" rx="2"/>
                            <rect x="32" y="157" width="8" height="17" rx="2"/>
                            <rect x="46" y="148" width="8" height="26" rx="2"/>
                        </g>
                    </svg>
                </div>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )


def _render_empty_state() -> None:
    """Branded placeholder shown before a dataset is uploaded."""
    st.markdown(
        dedent(
            """
            <div class="empty-state">
                <div class="empty-icon">◔</div>
                <h3>Your canvas is blank</h3>
                <p>Drop a CSV or Excel file into the sidebar to begin. Graphite profiles
                the columns, then Gemini proposes the KPIs, charts and insights worth
                looking at.</p>
                <div class="empty-tags"><span>CSV</span><span>XLSX</span><span>XLS</span></div>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )


# ══════════════════════════════════════════════════════════════════════════════
# SIDEBAR
# ══════════════════════════════════════════════════════════════════════════════

with st.sidebar:
    st.markdown(
        dedent(
            """
            <div class="brand">
                <div class="brand-mark">◈</div>
                <div>
                    <div class="brand-name">GRAPHITE</div>
                    <div class="brand-sub">AI EDA Studio</div>
                </div>
            </div>
            <p class="brand-lede">Upload a dataset. Gemini plans the questions; Python computes every number.</p>
            """
        ),
        unsafe_allow_html=True,
    )
    st.divider()

    uploaded_file = st.file_uploader(
        "Upload your data",
        type=["csv", "xlsx", "xls"],
        help="Accepted formats: CSV, Excel (.xlsx / .xls)",
    )

    if uploaded_file is not None:
        # Reset state when a *different* file is uploaded
        if st.session_state.get("filename") != uploaded_file.name:
            _reset_downstream()
            st.session_state["filename"] = uploaded_file.name

        # Load data (only once per file)
        if "df" not in st.session_state:
            try:
                df = load_data(uploaded_file)
                st.session_state["df"] = df
                st.session_state["profile"] = build_data_profile(df)
            except Exception as exc:
                st.error(f"⚠️ Could not load file: {exc}")
                logger.error("File load error:\n%s", traceback.format_exc())
                st.stop()

        df: pd.DataFrame = st.session_state["df"]
        st.success(f"✅ **{uploaded_file.name}** loaded")

        # ── Sidebar dataset stats ────────────────────────────────────────
        profile = st.session_state["profile"]
        col_types = profile.get("column_types", {})

        n_numeric = sum(1 for v in col_types.values() if v == "numeric")
        n_cat = sum(1 for v in col_types.values() if v == "categorical")
        n_date = sum(1 for v in col_types.values() if v == "date")
        n_bool = sum(1 for v in col_types.values() if v == "boolean")
        avg_missing = sum(profile.get("missing_pct", {}).values()) / max(len(profile.get("missing_pct", {})), 1)

        stats = [
            (f"{df.shape[0]:,}", "Rows", "#22d3ee"),
            (f"{df.shape[1]}", "Columns", "#8b5cf6"),
            (f"{n_numeric}", "Numeric", "#f59e0b"),
            (f"{n_cat}", "Categorical", "#34d399"),
            (f"{n_date}", "Date", "#60a5fa"),
            (f"{avg_missing:.1f}%", "Avg missing", "#fb7185"),
        ]
        tiles = "".join(
            f'<div class="stat" style="--c:{color}">'
            f'<span class="stat-value">{value}</span>'
            f'<span class="stat-label">{label}</span></div>'
            for value, label, color in stats
        )
        st.markdown(f'<div class="stat-grid">{tiles}</div>', unsafe_allow_html=True)

        st.divider()

        # ── Data filters ─────────────────────────────────────────────────
        with st.expander("🔎 Filter Data", expanded=False):
            filtered_df = render_filters(df)
            st.session_state["filtered_df"] = filtered_df

    st.divider()
    st.caption("Powered by [Google Gemini](https://ai.google.dev/) · Built with Streamlit")


# ══════════════════════════════════════════════════════════════════════════════
# MAIN AREA
# ══════════════════════════════════════════════════════════════════════════════

if "df" not in st.session_state:
    _render_hero()
    _render_empty_state()
    st.stop()

df_raw = st.session_state["df"]
profile = st.session_state["profile"]
df = st.session_state.get("filtered_df", df_raw)

_render_hero(df_raw, profile)

# ── Data preview ─────────────────────────────────────────────────────────────
with st.expander("Data preview", expanded=False):
    # Column type badges
    col_types = profile.get("column_types", {})
    badge_map = {
        "numeric": ("∑", "numeric"),
        "categorical": ("◇", "categorical"),
        "date": ("◷", "date"),
        "boolean": ("◐", "boolean"),
    }
    badges_html = " ".join(
        f'<span class="col-badge {badge_map.get(ctype, ("", ""))[1]}">'
        f'{badge_map.get(ctype, ("❓", ""))[0]} {col}</span>'
        for col, ctype in col_types.items()
    )
    st.markdown(badges_html, unsafe_allow_html=True)
    st.dataframe(df.head(50), use_container_width=True)

    # Missing value summary
    missing = profile.get("missing_pct", {})
    cols_with_missing = {k: v for k, v in missing.items() if v > 0}
    if cols_with_missing:
        st.caption(f"⚠️ Columns with missing data: " +
                   ", ".join(f"**{k}** ({v}%)" for k, v in cols_with_missing.items()))
    st.caption(f"{df.shape[0]:,} rows × {df.shape[1]} columns")

# ── User prompt ──────────────────────────────────────────────────────────────
st.markdown('<div class="section-header">Ask the data</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="chart-desc" style="margin-top:-0.5rem">Type a question in plain English — Gemini plans the KPIs and charts, then Python computes them.</div>',
    unsafe_allow_html=True,
)
user_request = st.text_area(
    "What would you like to know about this data?",
    placeholder=(
        "e.g. 'Analyse the data', 'Show me the most important KPIs', "
        "'What are the main trends?', 'Compare sales by region' …"
    ),
    height=100,
    label_visibility="collapsed",
)

analyze_clicked = st.button("🚀 Analyze", type="primary", use_container_width=True)

# ── Run the analysis pipeline ────────────────────────────────────────────────
if analyze_clicked:
    if not user_request.strip():
        st.warning("Please describe what you'd like to analyse.")
        st.stop()

    gemini = _get_gemini_client()

    # Check analysis cache
    cache = st.session_state.get("analysis_cache", {})
    ck = _cache_key(profile, user_request)

    if ck in cache:
        # Restore from cache — no API call needed
        cached = cache[ck]
        st.session_state["plan"] = cached["plan"]
        st.session_state["kpi_results"] = cached["kpi_results"]
        st.session_state["chart_figures"] = cached["chart_figures"]
        # Clear generated artifacts (they depend on the plan)
        st.session_state.pop("generated_code", None)
        st.session_state.pop("generated_image", None)
        st.toast("⚡ Loaded from cache!", icon="⚡")
    else:
        # Clear previous results (keep df & profile)
        for key in ["plan", "kpi_results", "chart_figures", "generated_code", "generated_image"]:
            st.session_state.pop(key, None)

        # ── Progress stepper ─────────────────────────────────────────────
        progress_container = st.container()
        progress_bar = st.progress(0)

        # ── Step 1: Get analysis plan from Gemini ──────────────────────────
        with progress_container:
            st.markdown(
                '<div class="progress-step active">'
                '<span class="icon">🤖</span> Step 1/3 — Gemini is designing the analysis plan…</div>',
                unsafe_allow_html=True,
            )
        progress_bar.progress(10)

        try:
            # Build profile from filtered data for the API call
            filtered_profile = build_data_profile(df)
            raw_plan = gemini.get_analysis_plan(filtered_profile, user_request)
        except json.JSONDecodeError:
            st.error(
                "⚠️ Gemini returned malformed JSON. This can happen occasionally — "
                "please click **Analyze** again to retry."
            )
            logger.error("JSONDecodeError:\n%s", traceback.format_exc())
            st.stop()
        except Exception as exc:
            detail = str(exc)
            st.error(f"⚠️ Gemini API error: {detail}")
            lower = detail.lower()
            if "api key" in lower and ("not valid" in lower or "invalid" in lower):
                st.info(
                    "Google rejected the API key. Create a new key at "
                    "https://aistudio.google.com/apikey and paste **only** the "
                    "key into `.streamlit/secrets.toml` or `.env`, then restart "
                    "the app. Gemini keys start with `AIza` or `AQ.`."
                )
            elif "not found" in lower or "not supported" in lower:
                st.info(
                    "The configured model is not available for this API key. "
                    f"Current text model: `{GEMINI_TEXT_MODEL}`. Set "
                    "`GEMINI_TEXT_MODEL` in `.env` or Streamlit secrets to a "
                    "current model such as `gemini-3.5-flash-lite`, then restart the app."
                )
            elif "quota" in lower or "rate limit" in lower or "429" in lower:
                st.info(
                    "The Gemini quota was reached. Wait a minute and retry, or "
                    "check your plan and billing at https://aistudio.google.com/."
                )
            logger.error("Gemini API error:\n%s", traceback.format_exc())
            st.stop()

        progress_bar.progress(40)

        # ── Step 2: Validate the plan ────────────────────────────────────
        plan = sanitize_plan(raw_plan, df)
        st.session_state["plan"] = plan

        if not plan["kpis"] and not plan["charts"]:
            st.warning(
                "Gemini's analysis plan had no valid KPIs or charts after validation. "
                "Try rephrasing your request."
            )
            st.stop()

        # ── Step 3: Compute KPIs from real data ─────────────────────────
        with progress_container:
            st.markdown(
                '<div class="progress-step active">'
                '<span class="icon">📐</span> Step 2/3 — Computing KPIs from real data…</div>',
                unsafe_allow_html=True,
            )
        progress_bar.progress(55)

        kpi_results = compute_kpis(plan["kpis"], df)
        st.session_state["kpi_results"] = kpi_results

        # ── Step 4: Build charts from real data ──────────────────────────
        with progress_container:
            st.markdown(
                '<div class="progress-step active">'
                '<span class="icon">📊</span> Step 3/3 — Building interactive charts…</div>',
                unsafe_allow_html=True,
            )
        progress_bar.progress(75)

        chart_figures = build_charts(plan["charts"], df)
        st.session_state["chart_figures"] = chart_figures

        progress_bar.progress(100)

        # ── Cache the result ─────────────────────────────────────────────
        if "analysis_cache" not in st.session_state:
            st.session_state["analysis_cache"] = {}
        st.session_state["analysis_cache"][ck] = {
            "plan": plan,
            "kpi_results": kpi_results,
            "chart_figures": chart_figures,
        }

        st.toast("✅ Analysis complete!", icon="🎉")


# ══════════════════════════════════════════════════════════════════════════════
# RESULTS DISPLAY  (reads from session_state — survives reruns)
# ══════════════════════════════════════════════════════════════════════════════

if "kpi_results" in st.session_state:
    kpi_results = st.session_state["kpi_results"]
    plan = st.session_state["plan"]
    chart_figures = st.session_state.get("chart_figures", [])

    # ── Tabbed layout ────────────────────────────────────────────────────
    tab_kpis, tab_charts, tab_insights, tab_code, tab_image = st.tabs(
        ["📌 KPIs", "📊 Charts", "💡 Insights", "🧑‍💻 Code", "🖼️ Image"]
    )

    # ══════════════════════════════════════════════════════════════════════
    # TAB 1: KPI Metric Cards
    # ══════════════════════════════════════════════════════════════════════
    with tab_kpis:
        st.markdown('<div class="section-header">Key Performance Indicators</div>', unsafe_allow_html=True)

        cols = st.columns(min(len(kpi_results), 4)) if kpi_results else []
        for idx, kpi in enumerate(kpi_results):
            col = cols[idx % len(cols)]
            accent = _ACCENTS[idx % len(_ACCENTS)]
            with col:
                # Delta indicator
                delta = kpi.get("delta")
                delta_label = kpi.get("delta_label", "")
                if delta is not None:
                    if delta > 0:
                        delta_html = f'<div class="kpi-delta positive">▲ {delta:+.1f}% {delta_label}</div>'
                    elif delta < 0:
                        delta_html = f'<div class="kpi-delta negative">▼ {delta:+.1f}% {delta_label}</div>'
                    else:
                        delta_html = f'<div class="kpi-delta neutral">● 0% {delta_label}</div>'
                else:
                    delta_html = ""

                st.markdown(
                    f"""
                    <div class="kpi-card" style="--accent:{accent}">
                        <div class="kpi-name">{kpi['name']}</div>
                        <div class="kpi-value">{kpi['formatted']}</div>
                        <div class="kpi-meta">{kpi['agg'].upper()}({kpi['column']})</div>
                        {delta_html}
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

    # ══════════════════════════════════════════════════════════════════════
    # TAB 2: Interactive Charts
    # ══════════════════════════════════════════════════════════════════════
    with tab_charts:
        if chart_figures:
            st.markdown('<div class="section-header">Interactive Charts</div>', unsafe_allow_html=True)

            for i in range(0, len(chart_figures), 2):
                chart_cols = st.columns(2)
                for j, c in enumerate(chart_cols):
                    if i + j < len(chart_figures):
                        fig, desc = chart_figures[i + j]
                        with c:
                            st.plotly_chart(
                                fig,
                                use_container_width=True,
                                key=f"chart_{i+j}",
                            )
                            if desc:
                                st.markdown(
                                    f'<div class="chart-desc">💬 {desc}</div>',
                                    unsafe_allow_html=True,
                                )
        else:
            st.info("No charts were generated for this analysis.")

    # ══════════════════════════════════════════════════════════════════════
    # TAB 3: AI Insights
    # ══════════════════════════════════════════════════════════════════════
    with tab_insights:
        insights = plan.get("insights", [])
        if insights:
            st.markdown('<div class="section-header">AI-Generated Insights</div>', unsafe_allow_html=True)
            st.caption("_These observations are AI-generated commentary grounded in the computed data profile._")
            for idx, insight in enumerate(insights):
                accent = _ACCENTS[idx % len(_ACCENTS)]
                st.markdown(
                    f'<div class="insight-item" style="--a:{accent}">{insight}</div>',
                    unsafe_allow_html=True,
                )
        else:
            st.info("No insights were generated for this analysis.")

    # ══════════════════════════════════════════════════════════════════════
    # TAB 4: Code Generation
    # ══════════════════════════════════════════════════════════════════════
    with tab_code:
        st.markdown('<div class="section-header">EDA Code Generator</div>', unsafe_allow_html=True)
        st.caption("Generate a standalone Python script that reproduces this analysis.")

        generate_code_clicked = st.button(
            "⚡ Generate EDA Code",
            use_container_width=True,
            help="Generate a standalone Python script (pandas + matplotlib) for this analysis.",
            key="btn_generate_code",
        )

        if generate_code_clicked:
            gemini = _get_gemini_client()
            with st.spinner("🧑‍💻 Generating EDA script…"):
                try:
                    code = gemini.generate_eda_code(
                        plan,
                        profile,
                        st.session_state.get("filename", "data.csv"),
                    )
                    st.session_state["generated_code"] = code

                    # Save a timestamped copy
                    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
                    save_path = CODE_DIR / f"eda_script_{ts}.py"
                    save_path.write_text(code, encoding="utf-8")
                    logger.info("EDA script saved to %s", save_path)

                except Exception as exc:
                    st.error(f"⚠️ Code generation failed: {exc}")
                    logger.error("Code gen error:\n%s", traceback.format_exc())

        if "generated_code" in st.session_state:
            code = st.session_state["generated_code"]
            st.code(code, language="python")
            st.download_button(
                "⬇️ Download Python Script",
                data=code,
                file_name="eda_analysis.py",
                mime="text/x-python",
                key="dl_code",
            )

    # ══════════════════════════════════════════════════════════════════════
    # TAB 5: Dashboard Image
    # ══════════════════════════════════════════════════════════════════════
    with tab_image:
        st.markdown('<div class="section-header">Dashboard Mockup Generator</div>', unsafe_allow_html=True)
        st.caption("Generate a stylised dashboard mockup image (visual concept, not a literal chart re-render).")

        generate_image_clicked = st.button(
            "🎨 Generate Dashboard Image",
            use_container_width=True,
            help="Generate a stylised dashboard mockup image.",
            key="btn_generate_image",
        )

        if generate_image_clicked:
            gemini = _get_gemini_client()
            with st.spinner("🖼️ Generating dashboard mockup image…"):
                try:
                    image_bytes = gemini.generate_dashboard_image(
                        kpi_results,
                        plan.get("insights", []),
                    )
                    st.session_state["generated_image"] = image_bytes

                    # Save a timestamped copy
                    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
                    save_path = IMAGE_DIR / f"dashboard_{ts}.png"
                    save_path.write_bytes(image_bytes)
                    logger.info("Dashboard image saved to %s", save_path)

                except Exception as exc:
                    st.error(f"⚠️ Image generation failed: {exc}")
                    logger.error("Image gen error:\n%s", traceback.format_exc())

        if "generated_image" in st.session_state:
            image_bytes = st.session_state["generated_image"]
            st.caption(
                "⚠️ _This is an AI-generated **visual mockup** — not a literal "
                "re-render of the charts above. It illustrates a possible dashboard style._"
            )
            st.image(image_bytes, use_container_width=True)
            st.download_button(
                "⬇️ Download Dashboard Image",
                data=image_bytes,
                file_name="dashboard_mockup.png",
                mime="image/png",
                key="dl_image",
            )
