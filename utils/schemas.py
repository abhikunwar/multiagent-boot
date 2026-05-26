"""
RetailSense — Pydantic output schemas for all agents.
"""
from pydantic import BaseModel, Field
from typing import Literal, Optional


class CustomerInsightReport(BaseModel):
    """Output of the Customer Insight Agent."""
    segment_focus: str = Field(..., description="Which segment was analysed")
    total_customers: int
    avg_order_value: float
    avg_orders_per_customer: float
    top_preferred_category: str
    city_tier_breakdown: dict[str, float] = Field(
        ..., description="Percentage of customers per city tier"
    )
    churn_risk_count: int = Field(
        ..., description="Customers with no orders in last 90 days"
    )
    key_insights: list[str] = Field(..., description="3-5 actionable insights")
    recommended_actions: list[str]


class ProductPerformanceReport(BaseModel):
    """Output of the Product Performance Agent."""
    total_products_analysed: int
    top_revenue_products: list[dict] = Field(
        ..., description="Top 5 products by revenue with id, name, revenue"
    )
    underperforming_products: list[str] = Field(
        ..., description="Product IDs with low sales and high stock"
    )
    category_revenue_share: dict[str, float]
    avg_return_rate_by_category: dict[str, float]
    pricing_observations: list[str]
    restock_alerts: list[str] = Field(
        ..., description="Products with stock < 20 units but high demand"
    )


class CampaignRecommendation(BaseModel):
    """Output of the Campaign Strategy Agent."""
    campaign_name: str
    target_segment: str
    recommended_channel: Literal["email", "push", "sms", "all"]
    offer_type: Literal["discount", "cashback", "free_shipping", "bundle", "loyalty_points"]
    offer_value: str = Field(..., description="e.g. '20% off', '₹200 cashback'")
    target_products: list[str] = Field(..., description="Product IDs or categories to promote")
    expected_uplift_pct: float = Field(
        ..., description="Estimated revenue uplift % from this campaign"
    )
    priority: Literal["high", "medium", "low"]
    rationale: str


class RetailInsightSynthesis(BaseModel):
    """Final report from the Supervisor synthesis."""
    executive_summary: str
    total_revenue: float
    total_orders: int
    most_valuable_segment: str
    biggest_opportunity: str
    customer_report: CustomerInsightReport
    product_report: ProductPerformanceReport
    top_campaigns: list[CampaignRecommendation]
    risk_flags: list[str] = Field(
        ..., description="Issues needing immediate attention"
    )
    next_30_day_priorities: list[str]
