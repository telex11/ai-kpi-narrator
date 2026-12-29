"""Deterministic DuckDB KPI variance & driver decomposition."""

import duckdb
import pandas as pd

SUPPORTED_KPIS = {
    "net_revenue_usd": "Net Revenue (USD)",
    "active_mrr_usd": "Active MRR (USD)",
    "churned_mrr_usd": "Churned MRR (USD)",
    "new_signups": "New Signups",
}

DIMENSIONS = ["region", "plan_tier", "channel"]


def get_connection() -> duckdb.DuckDBPyConnection:
    """Create an in-memory DuckDB connection seeded with weekly SaaS KPI data."""
    conn = duckdb.connect(database=":memory:")
    _seed_data(conn)
    return conn


def _seed_data(conn: duckdb.DuckDBPyConnection) -> None:
    """Populate weekly_metrics across 4 weeks, regions, tiers, and channels."""
    conn.execute(
        """
        CREATE TABLE weekly_metrics (
            week_label VARCHAR,
            region VARCHAR,
            plan_tier VARCHAR,
            channel VARCHAR,
            net_revenue_usd DOUBLE,
            active_mrr_usd DOUBLE,
            churned_mrr_usd DOUBLE,
            new_signups INTEGER
        );

        INSERT INTO weekly_metrics VALUES
            -- 2025-W10 (Baseline)
            ('2025-W10', 'North America', 'Enterprise', 'Direct Sales', 84000, 140000, 2200, 6),
            ('2025-W10', 'North America', 'Pro', 'Inbound', 31000, 62000, 1800, 28),
            ('2025-W10', 'EMEA', 'Enterprise', 'Partner', 52000, 95000, 1500, 4),
            ('2025-W10', 'EMEA', 'Pro', 'Inbound', 24000, 48000, 1100, 21),
            ('2025-W10', 'APAC', 'Pro', 'Product-Led', 19000, 38000, 900, 34),
            ('2025-W10', 'APAC', 'Starter', 'Product-Led', 9500, 18000, 700, 52),

            -- 2025-W11 (Strong Enterprise expansion)
            ('2025-W11', 'North America', 'Enterprise', 'Direct Sales', 96000, 152000, 1900, 8),
            ('2025-W11', 'North America', 'Pro', 'Inbound', 33000, 64000, 1700, 31),
            ('2025-W11', 'EMEA', 'Enterprise', 'Partner', 55000, 98000, 1400, 5),
            ('2025-W11', 'EMEA', 'Pro', 'Inbound', 25000, 49500, 1200, 22),
            ('2025-W11', 'APAC', 'Pro', 'Product-Led', 21000, 40500, 850, 39),
            ('2025-W11', 'APAC', 'Starter', 'Product-Led', 10500, 19000, 650, 58),

            -- 2025-W12 (EMEA Partner slowdown + NA Pro churn spike)
            ('2025-W12', 'North America', 'Enterprise', 'Direct Sales', 98000, 154500, 2100, 8),
            ('2025-W12', 'North America', 'Pro', 'Inbound', 26500, 58500, 5400, 24),
            ('2025-W12', 'EMEA', 'Enterprise', 'Partner', 34000, 86000, 4800, 2),
            ('2025-W12', 'EMEA', 'Pro', 'Inbound', 23500, 48000, 1400, 19),
            ('2025-W12', 'APAC', 'Pro', 'Product-Led', 24500, 44000, 800, 45),
            ('2025-W12', 'APAC', 'Starter', 'Product-Led', 11200, 20200, 600, 64);
        """
    )


def get_available_weeks(conn: duckdb.DuckDBPyConnection) -> list[str]:
    """Return sorted week labels present in the dataset."""
    rows = conn.execute("SELECT DISTINCT week_label FROM weekly_metrics ORDER BY week_label").fetchall()
    return [r[0] for r in rows]


def compute_kpi_fact_pack(
    conn: duckdb.DuckDBPyConnection,
    kpi: str,
    current_week: str,
    previous_week: str,
) -> tuple[dict, pd.DataFrame]:
    """Compute deterministic period-over-period totals and segment drivers."""
    if kpi not in SUPPORTED_KPIS:
        raise ValueError(f"Unsupported KPI: {kpi}")

    totals_sql = f"""
        SELECT
            SUM(CASE WHEN week_label = ? THEN {kpi} ELSE 0 END) AS current_total,
            SUM(CASE WHEN week_label = ? THEN {kpi} ELSE 0 END) AS previous_total
        FROM weekly_metrics
    """
    curr_total, prev_total = conn.execute(totals_sql, [current_week, previous_week]).fetchone()
    delta = curr_total - prev_total
    pct_change = round((delta / prev_total) * 100, 2) if prev_total else 0.0

    driver_frames = []
    drivers_by_dim = {}

    for dim in DIMENSIONS:
        dim_sql = f"""
            SELECT
                '{dim}' AS dimension,
                {dim} AS segment,
                SUM(CASE WHEN week_label = ? THEN {kpi} ELSE 0 END) AS current_value,
                SUM(CASE WHEN week_label = ? THEN {kpi} ELSE 0 END) AS previous_value,
                SUM(CASE WHEN week_label = ? THEN {kpi} ELSE 0 END)
                  - SUM(CASE WHEN week_label = ? THEN {kpi} ELSE 0 END) AS delta
            FROM weekly_metrics
            GROUP BY {dim}
            ORDER BY ABS(delta) DESC
        """
        df_dim = conn.execute(dim_sql, [current_week, previous_week, current_week, previous_week]).df()
        df_dim["pct_change"] = df_dim.apply(
            lambda r: round((r["delta"] / r["previous_value"]) * 100, 2) if r["previous_value"] else 0.0,
            axis=1,
        )
        driver_frames.append(df_dim)
        drivers_by_dim[dim] = df_dim.drop(columns=["dimension"]).to_dict(orient="records")

    all_drivers_df = pd.concat(driver_frames, ignore_index=True)

    fact_pack = {
        "kpi": kpi,
        "kpi_label": SUPPORTED_KPIS[kpi],
        "current_week": current_week,
        "previous_week": previous_week,
        "current_total": round(float(curr_total), 2),
        "previous_total": round(float(prev_total), 2),
        "absolute_delta": round(float(delta), 2),
        "pct_change": pct_change,
        "drivers_by_dimension": drivers_by_dim,
    }
    return fact_pack, all_drivers_df
