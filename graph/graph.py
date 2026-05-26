"""
RetailSense LangGraph Orchestrator
===================================
StateGraph topology:

  START → memory_node → supervisor_node
              │
              ├──► customer_node   ─┐
              ├──► product_node    ─┤──► synthesis_node → END
              └──► campaign_node  ─┘

Supervisor decides which sub-agents to invoke based on query keywords.
All outputs merge at synthesis_node into a RetailInsightSynthesis report.

Key concepts:
  - TypedDict AgentState shared across all nodes
  - Conditional routing (supervisor pattern)
  - MemorySaver for cross-run persistence
  - Structured output at synthesis
"""

from typing import TypedDict, Optional
from langgraph.graph import StateGraph, START, END
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate

from retailsense.utils.schemas import (
    CustomerInsightReport, ProductPerformanceReport,
    CampaignRecommendation, RetailInsightSynthesis
)
from retailsense.agents.sub_agents import (
    run_customer_agent, run_product_agent, run_campaign_agent
)
from retailsense.agents.memory_agent import (
    build_session_context, save_run_metrics, save_alerts,
    get_memory_prompt_injection, create_memory_saver
)


# ── Shared state ──────────────────────────────────────────────────────────────

class AgentState(TypedDict):
    # Inputs
    query:      str
    session_id: str

    # Memory
    session_context:  Optional[dict]
    memory_injection: Optional[str]

    # Routing
    route_to: Optional[list[str]]

    # Sub-agent outputs
    customer_report:  Optional[CustomerInsightReport]
    product_report:   Optional[ProductPerformanceReport]
    campaign_list:    Optional[list[CampaignRecommendation]]

    # Final
    final_report: Optional[RetailInsightSynthesis]
    error:        Optional[str]


# ── Node: Memory ──────────────────────────────────────────────────────────────

def memory_node(state: AgentState) -> AgentState:
    print("\n[Graph] ▶ memory_node")
    ctx       = build_session_context(state["session_id"], state["query"])
    injection = get_memory_prompt_injection(state["session_id"])
    return {**state, "session_context": ctx, "memory_injection": injection}


# ── Node: Supervisor ──────────────────────────────────────────────────────────

def supervisor_node(state: AgentState) -> AgentState:
    """
    Routes query to relevant sub-agents using keyword heuristics.
    Routing rules:
      - 'customer', 'churn', 'segment', 'loyalty'  → customer agent
      - 'product', 'inventory', 'stock', 'category' → product agent
      - 'campaign', 'offer', 'marketing', 'promotion' → campaign agent
      - No match → run all three
    """
    print("\n[Graph] ▶ supervisor_node")
    q = state["query"].lower()

    customer_kw  = ["customer", "churn", "segment", "loyalty", "user", "buyer"]
    product_kw   = ["product", "inventory", "stock", "category", "sku", "revenue", "sales"]
    campaign_kw  = ["campaign", "offer", "marketing", "promotion", "discount", "email"]

    route_to = []
    if any(kw in q for kw in customer_kw):  route_to.append("customer")
    if any(kw in q for kw in product_kw):   route_to.append("product")
    if any(kw in q for kw in campaign_kw):  route_to.append("campaign")
    if not route_to:
        route_to = ["customer", "product", "campaign"]

    print(f"[Graph] Routing to: {route_to}")
    return {**state, "route_to": route_to}


# ── Node: Customer Agent ──────────────────────────────────────────────────────

def customer_node(state: AgentState) -> AgentState:
    print("\n[Graph] ▶ customer_node")
    if "customer" not in (state.get("route_to") or []):
        return state
    llm    = ChatOpenAI(model="gpt-4o-mini", temperature=0)
    report = run_customer_agent(state["query"], llm)
    return {**state, "customer_report": report}


# ── Node: Product Agent ───────────────────────────────────────────────────────

def product_node(state: AgentState) -> AgentState:
    print("\n[Graph] ▶ product_node")
    if "product" not in (state.get("route_to") or []):
        return state
    llm    = ChatOpenAI(model="gpt-4o-mini", temperature=0)
    report = run_product_agent(state["query"], llm)
    return {**state, "product_report": report}


# ── Node: Campaign Agent ──────────────────────────────────────────────────────

def campaign_node(state: AgentState) -> AgentState:
    print("\n[Graph] ▶ campaign_node")
    if "campaign" not in (state.get("route_to") or []):
        return state
    llm       = ChatOpenAI(model="gpt-4o-mini", temperature=0)
    campaigns = run_campaign_agent(state["query"], llm)
    return {**state, "campaign_list": campaigns}


# ── Node: Synthesis ───────────────────────────────────────────────────────────

SYNTHESIS_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """You are the Chief Analytics Officer of an e-commerce platform.
Synthesise the outputs from three specialist analysts into a single executive report.
Be specific with numbers. Prioritise actionable findings over observations.
risk_flags should be real data-backed issues (e.g. low stock, high churn).
next_30_day_priorities should be concrete, numbered action items."""),

    ("human", """Business Query: {query}

Session Memory:
{memory_injection}

Customer Analysis:
{customer_data}

Product Analysis:
{product_data}

Campaign Recommendations:
{campaign_data}

Produce a complete RetailInsightSynthesis."""),
])


def synthesis_node(state: AgentState) -> AgentState:
    print("\n[Graph] ▶ synthesis_node")
    llm = ChatOpenAI(model="gpt-4o", temperature=0)

    # Format sub-agent outputs safely
    cust = state.get("customer_report")
    prod = state.get("product_report")
    camp = state.get("campaign_list") or []

    cust_str = cust.model_dump_json(indent=2) if cust else "Not analysed this run."
    prod_str = prod.model_dump_json(indent=2) if prod else "Not analysed this run."
    camp_str = "\n".join(c.model_dump_json() for c in camp) if camp else "Not analysed this run."

    chain  = SYNTHESIS_PROMPT | llm.with_structured_output(RetailInsightSynthesis)
    report = chain.invoke({
        "query":            state["query"],
        "memory_injection": state.get("memory_injection", "No prior context."),
        "customer_data":    cust_str,
        "product_data":     prod_str,
        "campaign_data":    camp_str,
    })

    # Persist key metrics to memory
    save_run_metrics(
        state["session_id"],
        total_revenue=report.total_revenue,
        total_orders=report.total_orders,
        churn_count=cust.churn_risk_count if cust else 0,
    )
    save_alerts(state["session_id"], report.risk_flags)

    print(f"\n[Graph] Synthesis complete — "
          f"Revenue=₹{report.total_revenue:,.0f}, "
          f"Orders={report.total_orders}")
    return {**state, "final_report": report}


# ── Graph assembly ─────────────────────────────────────────────────────────────

def build_graph(use_memory: bool = True):
    builder = StateGraph(AgentState)

    builder.add_node("memory",    memory_node)
    builder.add_node("supervisor",supervisor_node)
    builder.add_node("customer",  customer_node)
    builder.add_node("product",   product_node)
    builder.add_node("campaign",  campaign_node)
    builder.add_node("synthesis", synthesis_node)

    builder.add_edge(START,        "memory")
    builder.add_edge("memory",     "supervisor")
    builder.add_edge("supervisor", "customer")
    builder.add_edge("supervisor", "product")
    builder.add_edge("supervisor", "campaign")
    builder.add_edge("customer",   "synthesis")
    builder.add_edge("product",    "synthesis")
    builder.add_edge("campaign",   "synthesis")
    builder.add_edge("synthesis",  END)

    if use_memory:
        return builder.compile(checkpointer=create_memory_saver())
    return builder.compile()


# ── Public entry point ────────────────────────────────────────────────────────

def run_retailsense(
    query:      str,
    session_id: str = "default_session",
    thread_id:  str = "thread_001",
) -> RetailInsightSynthesis:
    """
    Main entry point for RetailSense.

    Args:
        query:      Business question or objective.
        session_id: Used for memory store keying.
        thread_id:  LangGraph MemorySaver thread key.

    Example:
        report = run_retailsense(
            "Analyse our customer segments and identify churn risk. "
            "Design campaigns to win back inactive customers.",
            session_id="bootcamp_team_01"
        )
    """
    graph = build_graph(use_memory=True)
    initial_state = AgentState(
        query=query,
        session_id=session_id,
        session_context=None,
        memory_injection=None,
        route_to=None,
        customer_report=None,
        product_report=None,
        campaign_list=None,
        final_report=None,
        error=None,
    )
    config = {"configurable": {"thread_id": thread_id}}
    result = graph.invoke(initial_state, config=config)
    return result["final_report"]
