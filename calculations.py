"""Totals, averages and patterns from BuyWise transactions."""


def by_category(df):
    """Total, count and average per category, biggest total first."""
    table = df.groupby("category")["price"].agg(
        total="sum", count="count", average="mean")
    return table.sort_values("total", ascending=False)


def monthly_totals(df):
    """Total spent in each month, oldest first."""
    return df.groupby(df["date"].str[:7])["price"].sum().sort_index()


def summarize(df):
    """Overall numbers for the report. Pass one month for a monthly report."""
    count = len(df)
    total = int(df["price"].sum())
    # status is optional, so the ratio only uses purchases that have one
    status = df["status"].dropna()
    share = float((status == "spontan").mean()) if len(status) else None
    return {
        "total": total,
        "count": count,
        "average": round(total / count) if count else 0,
        "spontaneous_share": share,
        "status_answered": len(status),
        "reasons": {k: int(v) for k, v in df["reason"].value_counts().items()},
    }


def potential_savings(actual, alternative_budget):
    """Actual spending minus the alternative budget, never below 0."""
    return max(actual - alternative_budget, 0)


def budget_status(df, budget, new_price=0):
    """Money left in a monthly budget, including a planned purchase."""
    remaining = budget - int(df["price"].sum()) - new_price
    return {"remaining": remaining, "over_budget": remaining < 0}
