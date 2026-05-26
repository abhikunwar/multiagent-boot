# RetailSense — Multi-Agent E-Commerce Analytics System
### Advanced Bootcamp Project

A multi-agent system where **you generate the data** that the agents analyse.
Built with LangChain + LangGraph. One Supervisor, three Sub-agents, Memory.

---

## What Makes This Different

In most bootcamp projects, synthetic data is pre-built for you.
Here, **generating the data is Exercise 0** — the first and most important task.
The quality of every agent output depends directly on how well you satisfy
the schema constraints. Bad data → bad insights. Good data → meaningful reports.

---

## Architecture

```
User Query
    │
    ▼
[Memory Node]         ← Session context + cross-run history
    │
    ▼
[Supervisor Node]     ← Keyword-based routing
    │
    ├──► [Customer Agent]   @tool: segment stats, churn risk, order patterns
    ├──► [Product Agent]    @tool: revenue, inventory alerts, underperformers
    └──► [Campaign Agent]   @tool: seasonal trends, payment preferences
              │
              ▼
         [Synthesis Node]   ← GPT-4o consolidates → RetailInsightSynthesis
```

---

## Project Structure

```
retailsense/
├── data/
│   └── schema_spec.py      ← SCHEMA + CONSTRAINTS + DataValidator + Exercise 0
├── tools/
│   └── retail_tools.py     ← 8 @tool functions, all operate on your data
├── agents/
│   ├── sub_agents.py       ← 3 sub-agents with structured LLM output
│   └── memory_agent.py     ← Session + persistent memory
├── graph/
│   └── graph.py            ← LangGraph StateGraph orchestrator
├── utils/
│   └── schemas.py          ← 5 Pydantic output schemas
└── main.py                 ← Runner with validation + demo queries
```

---

## Setup

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
export OPENAI_API_KEY=sk-...
python main.py
```

---

## Exercises

---

### Exercise 0 — Generate the Synthetic Data ⭐ (Start Here)
**File:** `data/schema_spec.py` → implement `generate_all_data()`

You are given:
- Three complete schema definitions (`CUSTOMER_SCHEMA`, `PRODUCT_SCHEMA`, `ORDER_SCHEMA`)
- Business constraints each dataset must satisfy
- 3 seed rows per dataset as examples
- A `DataValidator` class that checks all constraints

Your task: implement `generate_all_data(n_customers=200, n_products=50, n_orders=800)`
so that **all DataValidator checks pass**.

```python
from data.schema_spec import generate_all_data, DataValidator

customers, products, orders = generate_all_data()
v = DataValidator(customers, products, orders)
v.run_all()
# All checks should show ✅ PASS
```

Key constraints to satisfy:
- Platinum customers must have `account_age_days >= 365`
- Gold + Platinum = ~20% of customer base
- `final_price = base_price × (1 - discount_pct/100) × quantity` (exact)
- Oct/Nov orders must be ~1.5x monthly average (festive season)
- Return rate must be 5-15%
- All `order.customer_id` and `order.product_id` must be valid references

**What you'll learn:** building realistic distributions with `random.choices(weights=...)`,
enforcing referential integrity, designing correlated data (e.g. Platinum customers order more).

---

### Exercise 1 — Extend the Tool Set
**File:** `tools/retail_tools.py`

Add two new tools:

**Tool A: `get_review_sentiment_distribution`**
- Compute avg review score per category
- Flag categories where avg score < 3.5 as "at risk"
- Return: `{"category": {"avg_score": float, "review_count": int, "at_risk": bool}}`

**Tool B: `get_delivery_performance`**
- Compute avg delivery_days per city_tier
- Compare against SLA (Tier1: 3 days, Tier2: 5 days, Tier3: 8 days)
- Return: `{"city_tier": {"avg_days": float, "sla_days": int, "sla_met_pct": float}}`

Then wire Tool B into the Product Agent so it surfaces delivery issues in `ProductPerformanceReport`.

**What you'll learn:** extending tool sets, modifying agent prompts to use new data,
and how tool design choices affect the quality of the final synthesis.

---

### Exercise 2 — Improve the Supervisor Routing
**File:** `graph/graph.py` → `supervisor_node()`

The current supervisor uses simple keyword matching. Upgrade it:

**Part A:** Replace keyword routing with an LLM-based classifier:
```python
ROUTING_PROMPT = ChatPromptTemplate.from_template("""
Given this business query, decide which agents to invoke.
Agents available: customer, product, campaign
Query: {query}
Return JSON: {{"agents": ["customer", "product"]}}
""")
```

**Part B:** Add a `fallback_node` that runs if the synthesis LLM call fails,
returning a simple text summary instead of a structured Pydantic object.

**Part C:** Add a conditional edge: if `customer_report.churn_risk_count > 30`,
force the campaign agent to run even if it wasn't in the original routing.

**What you'll learn:** LLM-based routing vs heuristic routing trade-offs,
conditional edges in LangGraph, graceful degradation.

---

### Exercise 3 — Memory Depth
**File:** `agents/memory_agent.py`

**Part A:** Implement `summarise_past_queries(queries: list[dict]) -> str`
that uses an LLM to compress older queries into a 2-sentence summary:
```python
def summarise_past_queries(queries: list[dict]) -> str:
    # If len(queries) > 5, summarise oldest 3 with LLM
    # Return: summary string + recent 2 queries verbatim
```

**Part B:** Add `get_trend_commentary(session_id: str) -> str` that compares
the current run's metrics to the last stored snapshot:
```python
# If last run had revenue=₹500k and this run has ₹520k,
# return: "Revenue up 4% vs last analysis on 2024-05-20"
```

**Part C:** Inject the trend commentary into the Synthesis prompt
so the final report includes "vs last run" comparisons.

**What you'll learn:** selective memory, LLM-based summarisation, trend tracking,
preventing context window bloat in long-running sessions.

---

### Exercise 4 — Add a New Sub-Agent
**File:** `agents/sub_agents.py` + `graph/graph.py`

Add a **fourth sub-agent: Pricing Optimisation Agent**.

Schema to produce:
```python
class PricingReport(BaseModel):
    overpriced_products: list[str]   # high price, low sales, competitors cheaper
    underpriced_products: list[str]  # selling fast, low discount, could price higher
    discount_fatigue_products: list[str]  # high discount + low sales = not working
    pricing_recommendations: list[dict]   # {product_id, current_price, suggested_price, reason}
    estimated_margin_impact: str
```

Tools to build (or reuse):
- `get_discount_effectiveness()` — for each product: is higher discount correlated with higher sales?
- `get_price_elasticity_estimate()` — segment products by price sensitivity

Wire it into the graph:
- Add `pricing` to routing keywords
- Add `pricing_node` that runs it
- Include `pricing_report` in `AgentState` and synthesis prompt

**What you'll learn:** designing agent output schemas from business requirements,
extending an existing LangGraph graph, multi-tool agent design.

---

## Synthetic Data Specs at a Glance

| Dataset | Rows | Key Constraints |
|---------|------|-----------------|
| Customers | 200 | Platinum ≥ 365 days, loyalty dist. 45/35/14/6 |
| Products | 50 | Premium ≥ ₹2000, Budget discount ≥ 10%, OOS → inactive |
| Orders | 800 | final_price formula exact, festive spike Oct/Nov, 5-15% returns |

## Agent → Tool Mapping

| Agent | Tools Used |
|-------|-----------|
| Customer | `get_segment_summary`, `get_customer_order_stats`, `get_churn_risk_customers` |
| Product | `get_product_revenue`, `get_category_performance`, `get_inventory_alerts`, `get_underperforming_products` |
| Campaign | `get_payment_preferences`, `get_seasonal_trends`, `get_segment_summary`, `get_customer_order_stats` |
