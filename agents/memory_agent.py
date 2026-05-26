"""
RetailSense Memory Agent
=========================
Manages two tiers of memory:
  1. Session memory  — what happened in this graph run (via AgentState)
  2. Persistent memory — cross-run history via MemorySaver + in-process store

Key concepts practiced:
  - Injecting business context into agent prompts via memory
  - Summarising past analyses to avoid context bloat
  - Storing key metrics across sessions for trend tracking
"""

from langgraph.checkpoint.memory import MemorySaver
from datetime import date

# ── In-process persistent store ───────────────────────────────────────────────
# In production: replace with Redis
_STORE: dict[str, dict] = {}


def save(session_id: str, key: str, value) -> None:
    if session_id not in _STORE:
        _STORE[session_id] = {}
    _STORE[session_id][key] = value


def load(session_id: str, key: str, default=None):
    return _STORE.get(session_id, {}).get(key, default)


# ── Context builder ────────────────────────────────────────────────────────────

def build_session_context(session_id: str, query: str) -> dict:
    """
    Load everything known about this session and inject it into the state.
    Called at the START of every graph run.
    """
    past_queries   = load(session_id, "past_queries") or []
    past_metrics   = load(session_id, "snapshot_metrics") or {}
    alert_history  = load(session_id, "alert_history") or []

    context = {
        "session_id":      session_id,
        "run_date":        str(date.today()),
        "query_number":    len(past_queries) + 1,
        "past_queries":    past_queries[-3:],        # last 3 only (avoid bloat)
        "known_metrics":   past_metrics,
        "past_alerts":     alert_history[-5:],
    }

    # Save this query
    past_queries.append({"query": query, "date": str(date.today())})
    save(session_id, "past_queries", past_queries)

    return context


def save_run_metrics(session_id: str, total_revenue: float,
                     total_orders: int, churn_count: int) -> None:
    """Persist key metrics after a run for trend comparison next time."""
    metrics = load(session_id, "snapshot_metrics") or {}
    metrics[str(date.today())] = {
        "total_revenue": total_revenue,
        "total_orders":  total_orders,
        "churn_count":   churn_count,
    }
    save(session_id, "snapshot_metrics", metrics)


def save_alerts(session_id: str, alerts: list[str]) -> None:
    history = load(session_id, "alert_history") or []
    history.extend([{"alert": a, "date": str(date.today())} for a in alerts])
    save(session_id, "alert_history", history[-20:])  # keep last 20


def get_memory_prompt_injection(session_id: str) -> str:
    """
    Returns a string snippet to inject into the supervisor's prompt
    so it's aware of prior session context.
    """
    past = load(session_id, "past_queries") or []
    metrics = load(session_id, "snapshot_metrics") or {}

    if not past:
        return "This is the first analysis run for this session."

    lines = [f"Prior queries this session ({len(past)} total):"]
    for q in past[-3:]:
        lines.append(f"  - [{q['date']}] {q['query']}")

    if metrics:
        last_date = sorted(metrics.keys())[-1]
        m = metrics[last_date]
        lines.append(f"Last known metrics ({last_date}): "
                     f"Revenue=₹{m['total_revenue']:,.0f}, "
                     f"Orders={m['total_orders']}, "
                     f"Churn risk={m['churn_count']}")

    return "\n".join(lines)


def create_memory_saver() -> MemorySaver:
    """
    Returns a LangGraph MemorySaver.
    Swap for RedisSaver in production:
        from langgraph.checkpoint.redis import RedisSaver
        return RedisSaver.from_conn_string("redis://localhost:6379")
    """
    return MemorySaver()
