"""Rule-based advice for BuyWise. It suggests, the user decides."""


def advise(level, budget=None, urgent=False, owns_similar=False):
    """Return a list of suggestions.

    level        : "low", "medium" or "high" from model.predict_risk
    budget       : result of calculations.budget_status, or None
    urgent       : the user says they need the item now
    owns_similar : the user already has something that does the job
    """
    tips = []
    if budget and budget["over_budget"]:
        short = f"{-budget['remaining']:,}".replace(",", ".")
        tips.append(f"This would put you Rp{short} over your monthly budget.")
    if owns_similar:
        tips.append("Try using what you already have first.")
    if not urgent:
        if level == "high":
            tips.append("Wait 24 hours, then check whether you still want it.")
        elif level == "medium":
            tips.append("Take a short pause and compare prices before deciding.")

    if not tips:
        tips.append("No specific action to suggest for this purchase.")
    elif not urgent:
        tips.append("If you skip it, you could move the money to savings.")
    tips.append("This is only a suggestion. The decision is yours.")
    return tips