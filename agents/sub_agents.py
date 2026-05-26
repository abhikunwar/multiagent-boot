"""
RetailSense Sub-Agents
======================
Three specialist agents, each with a focused tool set and
a structured Pydantic output schema.

Agent 1 — Customer Insight Agent
Agent 2 — Product Performance Agent
Agent 3 — Campaign Strategy Agent
"""

from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate

from retailsense.tools.retail_tools import (
    CUSTOMER_TOOLS, PRODUCT_TOOLS, CAMPAIGN_TOOLS,
    get_segment_summary, get_customer_order_stats,
    get_churn_risk_customers, get_product_revenue,
    get_category_performance, get_inventory_alerts,
    get_underperforming_products, get_payment_preferences,
    get_seasonal_trends,
)
from retailsense.utils.schemas import (
    CustomerInsightReport, ProductPerformanceReport, CampaignRecommendation
)


# ── Shared helper ─────────────────────────────────────────────────────────────

def _call_tools_directly(tool_calls: list) -> dict:
    """Execute a list of (tool_fn, kwargs) and return combined results."""
    results = {}
    for fn, kwargs in tool_calls:
        key = fn.name
        results[key] = fn.invoke(kwargs)
    return results


# ══════════════════════════════════════════════════════════════════════════════
# AGENT 1 — Customer Insight Agent
# ══════════════════════════════════════════════════════════════════════════════

CUSTOMER_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """You are a senior customer analytics specialist for an e-commerce platform.
Your job is to analyse the customer base and surface actionable insights about
customer behaviour, segmentation, and churn risk.

Use the provided tool outputs to populate every field in CustomerInsightReport.
Be specific — use actual numbers from the data, not generic observations.
For recommended_actions, suggest concrete next steps tied to the data."""),

    ("human", """Analyse the customer base for this query: {query}

Tool results:
Segment Summary (All): {segment_all}
Segment Summary (Platinum): {segment_platinum}
Segment Summary (Bronze): {segment_bronze}
Order Stats (All): {order_stats_all}
Order Stats (Gold): {order_stats_gold}
Churn Risk (90 days): {churn_risk}

Produce a complete CustomerInsightReport.""")
])


def run_customer_agent(query: str, llm: ChatOpenAI | None = None) -> CustomerInsightReport:
    """
    Customer Insight Agent.
    Calls tools to gather segment stats, order patterns, and churn risk,
    then synthesises into a structured CustomerInsightReport.
    """
    if llm is None:
        llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)

    print("\n[CustomerAgent] Gathering customer data...")

    # Call tools directly (avoids ReAct loop overhead for deterministic tool calls)
    seg_all      = get_segment_summary.invoke({"loyalty_segment": "All"})
    seg_platinum = get_segment_summary.invoke({"loyalty_segment": "Platinum"})
    seg_bronze   = get_segment_summary.invoke({"loyalty_segment": "Bronze"})
    stats_all    = get_customer_order_stats.invoke({"loyalty_segment": "All"})
    stats_gold   = get_customer_order_stats.invoke({"loyalty_segment": "Gold"})
    churn        = get_churn_risk_customers.invoke({"days_inactive": 90})

    chain  = CUSTOMER_PROMPT | llm.with_structured_output(CustomerInsightReport)
    report = chain.invoke({
        "query":            query,
        "segment_all":      seg_all,
        "segment_platinum": seg_platinum,
        "segment_bronze":   seg_bronze,
        "order_stats_all":  stats_all,
        "order_stats_gold": stats_gold,
        "churn_risk":       churn,
    })

    print(f"[CustomerAgent] Done. Churn risk={report.churn_risk_count}, "
          f"AOV=₹{report.avg_order_value:.0f}")
    return report


# ══════════════════════════════════════════════════════════════════════════════
# AGENT 2 — Product Performance Agent
# ══════════════════════════════════════════════════════════════════════════════

PRODUCT_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """You are a merchandise and inventory analyst for an e-commerce platform.
Your job is to identify which products are driving revenue, which categories
are underperforming, and which inventory situations need immediate attention.

Use actual figures from the tool outputs. Be specific about product IDs and numbers.
restock_alerts should list product IDs that need urgent restocking.
underperforming_products should list product IDs that are candidates for clearance."""),

    ("human", """Analyse product performance for this query: {query}

Tool results:
Top Products by Revenue: {top_revenue}
Category Performance: {category_perf}
Inventory Alerts: {inventory}
Underperforming Products: {underperforming}

Produce a complete ProductPerformanceReport.""")
])


def run_product_agent(query: str, llm: ChatOpenAI | None = None) -> ProductPerformanceReport:
    """
    Product Performance Agent.
    Analyses revenue by product and category, flags inventory issues,
    and identifies underperformers.
    """
    if llm is None:
        llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)

    print("\n[ProductAgent] Gathering product data...")

    top_rev      = get_product_revenue.invoke({"top_n": 5})
    cat_perf     = get_category_performance.invoke({})
    inv_alerts   = get_inventory_alerts.invoke({"low_stock_threshold": 20})
    underperform = get_underperforming_products.invoke({})

    chain  = PRODUCT_PROMPT | llm.with_structured_output(ProductPerformanceReport)
    report = chain.invoke({
        "query":         query,
        "top_revenue":   top_rev,
        "category_perf": cat_perf,
        "inventory":     inv_alerts,
        "underperforming": underperform,
    })

    print(f"[ProductAgent] Done. Restock alerts={len(report.restock_alerts)}, "
          f"Underperforming={len(report.underperforming_products)}")
    return report


# ══════════════════════════════════════════════════════════════════════════════
# AGENT 3 — Campaign Strategy Agent
# ══════════════════════════════════════════════════════════════════════════════

CAMPAIGN_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """You are a growth marketing strategist for an e-commerce platform.
Your job is to design 3-4 targeted campaigns based on customer segments,
product performance, seasonal patterns, and payment preferences.

Each campaign must:
- Target a specific customer segment with a clear rationale
- Choose the right channel based on email opt-in rates and segment behaviour
- Offer an incentive tied to observed payment preferences
- Estimate a realistic revenue uplift percentage (be conservative: 5-25%)

Base your campaigns on the actual data provided — not generic marketing advice."""),

    ("human", """Design campaigns to address this objective: {query}

Tool results:
Seasonal Trends: {seasonal}
Payment Preferences (All): {pay_all}
Payment Preferences (Platinum): {pay_platinum}
Payment Preferences (Bronze): {pay_bronze}
Segment Summary (Gold): {seg_gold}
Order Stats by Segment - All: {stats_all}
Churn Risk: {churn}

Design 3-4 CampaignRecommendation objects and return them as a JSON list.
Return ONLY the JSON array, no other text.
Format: [{{"campaign_name":..., "target_segment":..., ...}}, ...]""")
])


def run_campaign_agent(
    query: str, llm: ChatOpenAI | None = None
) -> list[CampaignRecommendation]:
    """
    Campaign Strategy Agent.
    Analyses seasonal trends, payment preferences, and segment behaviour
    to design 3-4 targeted marketing campaigns.
    """
    if llm is None:
        llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)

    print("\n[CampaignAgent] Designing campaigns...")

    seasonal   = get_seasonal_trends.invoke({})
    pay_all    = get_payment_preferences.invoke({"loyalty_segment": "All"})
    pay_plat   = get_payment_preferences.invoke({"loyalty_segment": "Platinum"})
    pay_bronze = get_payment_preferences.invoke({"loyalty_segment": "Bronze"})
    seg_gold   = get_segment_summary.invoke({"loyalty_segment": "Gold"})
    stats_all  = get_customer_order_stats.invoke({"loyalty_segment": "All"})
    churn      = get_churn_risk_customers.invoke({"days_inactive": 90})

    import json
    from langchain_core.output_parsers import JsonOutputParser

    chain    = CAMPAIGN_PROMPT | llm | JsonOutputParser()
    raw_list = chain.invoke({
        "query":         query,
        "seasonal":      seasonal,
        "pay_all":       pay_all,
        "pay_platinum":  pay_plat,
        "pay_bronze":    pay_bronze,
        "seg_gold":      seg_gold,
        "stats_all":     stats_all,
        "churn":         churn,
    })

    campaigns = [CampaignRecommendation(**c) for c in raw_list]
    print(f"[CampaignAgent] Done. {len(campaigns)} campaigns designed.")
    return campaigns
