"""
RetailSense Bootcamp — Main Runner
===================================
Run this after completing Exercise 0 (data generation).

Usage:
    python main.py
"""

import os
from retailsense.data.schema_spec import (
    generate_all_data, _reference_generate_all_data,
    DataValidator, ALL_SCHEMAS
)
from retailsense.tools.retail_tools import init_tools
from retailsense.graph.graph import run_retailsense
from retailsense.utils.schemas import RetailInsightSynthesis


def print_report(report: RetailInsightSynthesis):
    print("\n" + "═" * 60)
    print("  RetailSense — Executive Insight Report")
    print("═" * 60)
    print(f"\n📋 {report.executive_summary}")
    print(f"\n💰 Total Revenue:    ₹{report.total_revenue:,.0f}")
    print(f"📦 Total Orders:     {report.total_orders:,}")
    print(f"🏆 Top Segment:      {report.most_valuable_segment}")
    print(f"🎯 Biggest Opportunity: {report.biggest_opportunity}")

    print("\n⚠️  Risk Flags:")
    for flag in report.risk_flags:
        print(f"   • {flag}")

    print("\n📅 Next 30-Day Priorities:")
    for i, p in enumerate(report.next_30_day_priorities, 1):
        print(f"   {i}. {p}")

    print("\n📣 Campaign Recommendations:")
    for c in report.top_campaigns:
        print(f"   [{c.priority.upper()}] {c.campaign_name}")
        print(f"      → {c.target_segment} | {c.offer_type}: {c.offer_value} | "
              f"Channel: {c.recommended_channel} | "
              f"Est. uplift: {c.expected_uplift_pct:.1f}%")
    print("═" * 60 + "\n")


if __name__ == "__main__":
    if not os.getenv("OPENAI_API_KEY"):
        print("⚠️  Set OPENAI_API_KEY before running LLM calls.")

    print("=" * 60)
    print("  RetailSense Bootcamp")
    print("=" * 60)

    # ── STEP 1: Generate data (candidates implement generate_all_data) ────────
    print("\n[Step 1] Generating synthetic data...")
    print("  NOTE: Using reference implementation until you complete Exercise 0.")
    print("  Replace _reference_generate_all_data with generate_all_data once done.\n")

    customers, products, orders = _reference_generate_all_data(
        n_customers=200, n_products=50, n_orders=800, seed=42
    )

    # ── STEP 2: Validate ──────────────────────────────────────────────────────
    print("\n[Step 2] Validating generated data...")
    validator = DataValidator(customers, products, orders)
    validator.run_all()

    # ── STEP 3: Wire tools ────────────────────────────────────────────────────
    print("\n[Step 3] Initialising tools...")
    init_tools(customers, products, orders)

    # ── STEP 4: Run the multi-agent graph ─────────────────────────────────────
    print("\n[Step 4] Running RetailSense multi-agent system...")

    report = run_retailsense(
        query=(
            "Give me a full business health check: analyse our customer segments, "
            "identify churn risk, highlight top and underperforming products, "
            "flag inventory issues, and design 3 campaigns to drive growth "
            "in the next 30 days."
        ),
        session_id="bootcamp_session_01",
        thread_id="demo_thread_001",
    )

    print_report(report)

    # ── STEP 5: Memory continuity test ────────────────────────────────────────
    print("\n[Step 5] Testing memory continuity (second query)...")
    report2 = run_retailsense(
        query=(
            "Focus on our Platinum customers. Are they at risk of churning? "
            "What campaigns worked for them previously?"
        ),
        session_id="bootcamp_session_01",   # same session → picks up memory
        thread_id="demo_thread_001",
    )
    print_report(report2)
