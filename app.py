"""Streamlit UI for the AI KPI Narrator."""

import streamlit as st
from dotenv import load_dotenv

from src.analyzer import SUPPORTED_KPIS, compute_kpi_fact_pack, get_available_weeks, get_connection
from src.narrator import generate_executive_brief

load_dotenv()

st.set_page_config(page_title="AI KPI Narrator", page_icon="📈", layout="wide")

st.title("📈 AI KPI Narrator")
st.caption("Deterministic DuckDB Variance Math + Verified JSON Fact Pack + Gemini API Executive Brief")

conn = get_connection()
weeks = get_available_weeks(conn)

with st.sidebar:
    st.header("⚙️ Analysis Controls")
    kpi_key = st.selectbox(
        "Select KPI",
        options=list(SUPPORTED_KPIS.keys()),
        format_func=lambda k: SUPPORTED_KPIS[k],
    )
    current_week = st.selectbox("Current Period", options=weeks, index=len(weeks) - 1)
    prev_options = [w for w in weeks if w < current_week] or [weeks[0]]
    previous_week = st.selectbox("Comparison Period", options=prev_options, index=len(prev_options) - 1)
    generate_btn = st.button("Generate Executive Brief", type="primary", use_container_width=True)

fact_pack, drivers_df = compute_kpi_fact_pack(conn, kpi_key, current_week, previous_week)

m1, m2, m3 = st.columns(3)
m1.metric(
    label=f"{SUPPORTED_KPIS[kpi_key]} ({current_week})",
    value=f"{fact_pack['current_total']:,.0f}",
    delta=f"{fact_pack['absolute_delta']:+,.0f} ({fact_pack['pct_change']:+.2f}%)",
)
m2.metric(label=f"Previous ({previous_week})", value=f"{fact_pack['previous_total']:,.0f}")
m3.metric(label="Dimensions Analyzed", value="Region · Tier · Channel")

st.divider()

col_left, col_right = st.columns([1, 1])

with col_left:
    st.subheader("📝 Executive Brief (Gemini API)")
    if generate_btn:
        with st.spinner("Synthesizing brief from verified fact pack..."):
            try:
                brief = generate_executive_brief(fact_pack)
                st.markdown(f"### {brief['headline']}")
                st.markdown("**Key Drivers**")
                for item in brief.get("key_drivers", []):
                    st.markdown(f"- {item}")
                st.markdown("**Risks / Watchouts**")
                for item in brief.get("risks_or_watchouts", []):
                    st.markdown(f"- {item}")
                st.markdown("**Recommended Next Checks**")
                for item in brief.get("recommended_next_checks", []):
                    st.markdown(f"- {item}")
            except Exception as exc:
                st.error(f"Error generating brief: {exc}")
    else:
        st.info("Click **Generate Executive Brief** in the sidebar to narrate the verified variance.")

with col_right:
    st.subheader("📊 Deterministic Segment Drivers (DuckDB)")
    dim_choice = st.selectbox("Slice by Dimension", options=["region", "plan_tier", "channel"])
    dim_df = drivers_df[drivers_df["dimension"] == dim_choice].drop(columns=["dimension"])
    st.bar_chart(dim_df.set_index("segment")["delta"])
    st.dataframe(dim_df, use_container_width=True)

with st.expander("🔍 Audit Trail: Verified JSON Fact Pack Sent to LLM", expanded=False):
    st.json(fact_pack)
