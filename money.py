"""Money left, next income date and the one-third rule."""
import calendar
import json
from datetime import date
from pathlib import Path

PATH = Path(__file__).with_name("money.json")


def payday_in(year, month, payday):
    # a payday of 31 becomes the last day in shorter months
    return date(year, month, min(payday, calendar.monthrange(year, month)[1]))


def next_payday(today, payday):
    this_month = payday_in(today.year, today.month, payday)
    if this_month > today:
        return this_month
    year, month = divmod(today.year * 12 + today.month, 12)
    return payday_in(year, month + 1, payday)


def last_payday(today, payday):
    this_month = payday_in(today.year, today.month, payday)
    if this_month <= today:
        return this_month
    year, month = divmod(today.year * 12 + today.month - 2, 12)
    return payday_in(year, month + 1, payday)


def save(balance, payday, last_id, today=None, path=PATH):
    data = {"balance": int(balance), "payday": int(payday),
            "last_id": int(last_id),
            "updated": (today or date.today()).isoformat()}
    Path(path).write_text(json.dumps(data))


def load(path=PATH):
    path = Path(path)
    return json.loads(path.read_text()) if path.exists() else None


def remaining(info, df):
    """Saved balance minus purchases recorded after it was saved."""
    return info["balance"] - int(df[df["id"] > info["last_id"]]["price"].sum())


def check(price, left, payday, today=None):
    today = today or date.today()
    days = (next_payday(today, payday) - today).days
    # fourth week = day 22 onwards, counting payday as day 1
    fourth_week = (today - last_payday(today, payday)).days >= 21
    if price > left:
        warning = "You don't have enough money for this."
    elif price * 3 > left and not fourth_week:
        warning = ("Strongly advised: don't buy this. It takes more than "
                   "a third of your remaining money.")
    else:
        warning = None
    return {"days": days, "fourth_week": fourth_week, "warning": warning,
            "per_day_after": max(left - price, 0) // days}