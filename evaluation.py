"""Describes the user's buying tendencies from their purchase history."""
import pandas as pd

MINIMUM = 5  # fewer purchases than this is too little to judge
TRIGGERS = {"promosi": "promotions", "media sosial": "social media",
            "emosi": "emotions"}


def evaluate(df):
    """Return a list of sentences about the user's tendencies."""
    if len(df) < MINIMUM:
        return [f"Record at least {MINIMUM} purchases to get an evaluation."]
    notes = []

    known = df.dropna(subset=["status"])
    spontaneous = known[known["status"] == "spontan"]
    planned = known[known["status"] == "direncanakan"]
    if len(known) >= 3:
        share = len(spontaneous) / len(known)
        word = "often" if share >= 0.5 else "sometimes" if share >= 0.25 \
            else "rarely"
        notes.append(f"You {word} buy spontaneously ({len(spontaneous)} of "
                     f"{len(known)} purchases).")
    if len(spontaneous) and len(planned) and \
            spontaneous["price"].mean() > planned["price"].mean():
        notes.append("Your spontaneous purchases cost more on average "
                     "than your planned ones.")

    triggers = df[df["reason"].isin(list(TRIGGERS))]["reason"].value_counts()
    if len(triggers) and triggers.iloc[0] >= 2:
        notes.append(f"Your most common outside trigger is "
                     f"{TRIGGERS[triggers.index[0]]} "
                     f"({triggers.iloc[0]} purchases).")

    totals = df.groupby("category")["price"].sum()
    notes.append(f"Most of your money goes to {totals.idxmax()} "
                 f"({totals.max() / totals.sum():.0%} of spending).")

    weekend = pd.to_datetime(df["date"]).dt.dayofweek >= 5
    if weekend.mean() >= 0.5:
        notes.append(f"You tend to shop on weekends ({weekend.sum()} of "
                     f"{len(df)} purchases).")
    return notes