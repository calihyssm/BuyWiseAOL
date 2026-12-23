from datetime import date
from pathlib import Path

import streamlit as st

import accounts
import calculations
import database
import evaluation
import model
import money
import recommender

CATEGORIES = ["Makeup", "Clothing", "Entertainment", "Food", "Other"]
DATA = Path(__file__).with_name(model.DATA)


@st.cache_resource
def get_model():
    return model.train(DATA)


def rupiah(n):
    return "Rp" + f"{int(n):,}".replace(",", ".")


st.title("BuyWise")

if "user" not in st.session_state:
    with st.form("login"):
        name = st.text_input("Username")
        password = st.text_input("Password", type="password")
        log_in = st.form_submit_button("Log in")
        sign_up = st.form_submit_button("Create account")
    if log_in or sign_up:
        try:
            user = (accounts.register if sign_up else accounts.login)(
                name, password)
            if user is None:
                st.error("Wrong username or password.")
            else:
                st.session_state.user = user
                st.rerun()
        except ValueError as error:
            st.error(str(error))
    st.stop()

# every read and write below uses this user's own files
DB, MONEY = accounts.files(st.session_state.user)
if st.button("Log out"):
    st.session_state.clear()
    st.rerun()
check, record, report, wallet = st.tabs(
    ["Check before buying", "Record purchase", "Monthly report", "My money"])

# filled in first, so a newly saved balance is used straight away
with wallet:
    saved = money.load(MONEY)
    balance = st.number_input("Money you have now (Rp)", min_value=0,
                              step=50000,
                              value=saved["balance"] if saved else 0)
    payday = st.number_input("Day of the month you get income", 1, 31,
                             saved["payday"] if saved else 1)
    if st.button("Save my money"):
        ids = database.load_transactions(db_path=DB)["id"]
        money.save(balance, payday, 0 if ids.empty else ids.max(),
                   path=MONEY)
        st.rerun()
    if saved:
        left = money.remaining(saved, database.load_transactions(db_path=DB))
        st.metric("Money left", ("-" if left < 0 else "") + rupiah(abs(left)))
        if date.fromisoformat(saved["updated"]) < money.last_payday(
                date.today(), saved["payday"]):
            st.warning("A payday has passed. Update your money.")

with check:
    if not DATA.exists():
        st.error(f"Put '{model.DATA}' in the same folder as app.py.")
    else:
        price = st.number_input("Price (Rp)", min_value=0, step=1000)
        urgent = st.checkbox("I need it right now")
        similar = st.checkbox("I already own something similar")
        st.caption("1 = strongly disagree, 5 = strongly agree")
        answers = {code: st.slider(text, 1, 5, 3, key=code)
                   for code, text in model.QUESTIONS.items()}
        info = money.load(MONEY)
        if info is None:
            st.info("Save your money and payday in the My money tab first.")
        if st.button("Check", disabled=info is None):
            score, level = model.predict_risk(get_model(), answers)
            left = money.remaining(info, database.load_transactions(db_path=DB))
            result = money.check(price, left, info["payday"])
            if result["warning"]:
                st.error(result["warning"])
            st.write(f"Money left: {rupiah(left)}. Next income in "
                     f"{result['days']} days. If you buy this, you have "
                     f"{rupiah(result['per_day_after'])} per day.")
            st.metric("Impulse risk (estimate)", level.title(),
                      f"score {score} of 5", delta_color="off")
            for tip in recommender.advise(level, None, urgent, similar):
                st.write("- " + tip)

with record:
    if st.session_state.pop("saved", False):
        st.success("Saved.")
    with st.form("record", clear_on_submit=False):
        item = st.text_input("Item")
        category = st.selectbox("Category", CATEGORIES)
        paid = st.number_input("Amount paid (Rp)", min_value=0, step=1000)
        day = st.date_input("Date", date.today())
        status = st.selectbox("Status (optional)", database.STATUSES,
                              index=None)
        reason = st.selectbox("Reason (optional)", database.REASONS,
                              index=None)
        if st.form_submit_button("Save"):
            try:
                database.add_transaction(item, category, paid, day,
                                         status, reason, db_path=DB)
                st.session_state.saved = True
                st.rerun()
            except ValueError as error:
                st.error(str(error))

with report:
    everything = database.load_transactions(db_path=DB)
    if everything.empty:
        st.info("No purchases yet.")
    else:
        months = sorted(everything["date"].str[:7].unique(), reverse=True)
        chosen = st.selectbox("Month", months)
        df = database.load_transactions(chosen, db_path=DB)
        s = calculations.summarize(df)

        a, b, c = st.columns(3)
        a.metric("Total", rupiah(s["total"]))
        b.metric("Purchases", s["count"])
        c.metric("Average", rupiah(s["average"]))
        if s["spontaneous_share"] is not None:
            st.write(f"Spontaneous: {s['spontaneous_share']:.0%} of "
                     f"{s['status_answered']} purchases with a status.")

        st.subheader("Spending by category")
        table = calculations.by_category(df)
        st.bar_chart(table["total"])
        st.dataframe(table)
        if s["reasons"]:
            st.subheader("Reasons")
            st.bar_chart(s["reasons"])
        st.subheader("Trend by month")
        st.bar_chart(calculations.monthly_totals(everything))

        alternative = st.number_input("Alternative budget (Rp)", min_value=0,
                                      step=50000, value=s["total"])
        st.metric("Potential savings", rupiah(
            calculations.potential_savings(s["total"], alternative)))

        st.subheader("Your buying tendencies")
        st.caption("Based on all recorded purchases, not only this month.")
        for note in evaluation.evaluate(everything):
            st.write("- " + note)

        st.subheader("Purchases")
        st.dataframe(df, hide_index=True)
        remove = st.selectbox("Delete purchase (id)", df["id"], index=None)
        if st.button("Delete") and remove is not None:
            database.delete_transaction(remove, db_path=DB)
            st.rerun()
