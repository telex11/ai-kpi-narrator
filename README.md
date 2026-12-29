# AI KPI Narrator (AI & Analytics)

A lightweight, enterprise-minded reference implementation showing how to turn **dashboard metric shifts** into **verified executive briefs** using **deterministic DuckDB variance math** + **Gemini API narration** + **Streamlit**.

<!-- > 📺 **Watch the Walkthrough:** [YouTube Channel](https://www.youtube.com/@telexhere)  -->
> 📝 **Portal:** [telex.here]([https://telex.here](https://telex.here/articles/ai-kpi-narrator-guide))

---

## Why "Ask an LLM to Summarize This Table" Fails in BI

Dashboards tell executives *what* happened (e.g., **Net Revenue dropped 13.8% WoW**), but analysts still spend hours slicing by region, tier, and channel to explain *why*.

Simply pasting raw tables into an LLM fails because:
1. **Freehand LLM Math:** LLMs frequently miscalculate percentages, weighted averages, and period-over-period deltas.
2. **Unverified Drivers:** Without deterministic decomposition, models guess which segment caused the shift.
3. **No Audit Trail:** Finance and leadership teams need to trace every sentence in an executive summary back to exact numbers.

**The Pattern:** Let **SQL/DuckDB** do 100% of the math and driver ranking, then pass only the **Verified Fact Pack** to **Gemini** to write the executive narrative.

---

## Architecture

```mermaid
flowchart LR
    D[(DuckDB<br/>Weekly KPI Data)] --> A[Deterministic Analyzer<br/>PoP Delta + Segment Drivers]
    A --> F[Verified JSON Fact Pack<br/>Zero LLM Math]
    F --> G[Gemini API<br/>Structured Executive Brief]
    G --> U[Streamlit UI<br/>Brief + Driver Chart + Fact Audit]
```

---

## When to Use This Pattern (and When Not To)

**Use this pattern when:**
* You want to automate weekly/monthly **executive business reviews (WBR/MBR)** from warehouse data.
* Stakeholders need **explainable variance** (not just a number, but *which region/tier/channel drove it*).
* Compliance or finance teams require **zero freehand LLM arithmetic**.

**Do NOT use this pattern when:**
* Your underlying KPI definitions are still disputed across teams (establish a semantic layer first—see [`governed-text-to-sql-starter`](https://github.com/telex11/governed-text-to-sql-starter)).

---

## Quickstart (Runs Locally in 3 Steps)

### 1. Clone & install dependencies
```bash
git clone https://github.com/telex11/ai-kpi-narrator.git
cd ai-kpi-narrator
pip install -r requirements.txt
```

### 2. Configure your Gemini API key
```bash
cp .env.example .env
# Edit .env and add your GEMINI_API_KEY
```

### 3. Run the Streamlit app
```bash
streamlit run app.py
```

---

## Project Structure

```text
├── app.py                # Streamlit UI: KPI selector, driver chart, executive brief & audit trail
├── src/
│   ├── analyzer.py       # DuckDB synthetic SaaS KPIs + deterministic PoP driver decomposition
│   └── narrator.py       # Gemini API structured JSON executive brief generator
├── requirements.txt
└── .env.example
```
