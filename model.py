"""Impulse-buying model for BuyWise, trained on the Kaggle TikTok Shop survey."""
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.model_selection import cross_val_score, KFold

DATA = "Raw data_Impulse buying behavior.xlsx"

# One survey item per factor. Each is answered 1 (strongly disagree) to 5.
QUESTIONS = {
    "SC4": "I am worried this item will go out of stock.",
    "SI1": "I happened to come across something I had wanted before.",
    "TR4": "I trust that this shop sells the product honestly.",
    "HM2": "A discount or promo makes me more motivated to buy this.",
    "SL3": "A famous brand makes it easier for me to buy this.",
    "PP2": "The product pictures make me want to buy it quickly.",
}
TARGET = ["OIB1", "OIB2", "OIB3"]  # self-reported impulse buying


def load_data(path=DATA):
    df = pd.read_excel(path)
    return df[list(QUESTIONS)], df[TARGET].mean(axis=1)


def train(path=DATA):
    X, y = load_data(path)
    return Ridge(alpha=1.0).fit(X, y)


def predict_risk(model, answers):
    """answers: {"SC4": 4, ...}. Returns (score 1-5, level)."""
    row = pd.DataFrame([answers])[list(QUESTIONS)]
    score = float(min(5, max(1, model.predict(row)[0])))
    level = "high" if score > 4 else "medium" if score >= 3.5 else "low"
    return round(score, 2), level


if __name__ == "__main__":
    X, y = load_data()
    cv = KFold(5, shuffle=True, random_state=1)
    r2 = cross_val_score(Ridge(alpha=1.0), X, y, cv=cv, scoring="r2").mean()
    mae = -cross_val_score(Ridge(alpha=1.0), X, y, cv=cv,
                           scoring="neg_mean_absolute_error").mean()
    print(f"Cross-validated R2: {r2:.2f}, average error: {mae:.2f} points")
    for v in (1, 3, 5):
        print(v, predict_risk(train(), dict.fromkeys(QUESTIONS, v)))