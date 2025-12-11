import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import datetime
import os

# ---------- Config ----------
st.set_page_config(page_title="Smart Expense Dashboard", layout="wide")
DATA_FILE = "expenses.csv"

# ---------- Load & Save ----------
def load_data():
    if os.path.exists(DATA_FILE):
        df = pd.read_csv(DATA_FILE)
        if "Date" in df.columns:
            df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
        if "Student" not in df.columns:
            df["Student"] = ""
        return df
    else:
        return pd.DataFrame(columns=["Student", "Category", "Amount", "Date", "Note"])

def save_data(df):
    df_to_save = df.copy()
    if "Date" in df_to_save.columns and not df_to_save["Date"].empty:
        df_to_save["Date"] = pd.to_datetime(df_to_save["Date"], errors="coerce")
        df_to_save["Date"] = df_to_save["Date"].dt.strftime("%Y-%m-%d")
    df_to_save.to_csv(DATA_FILE, index=False)

# ---------- Student Login ----------
st.sidebar.header("Login")
student_name = st.sidebar.text_input("Enter your name or ID")
if not student_name:
    st.warning("Enter your name/ID to continue.")
    st.stop()

# ---------- Load Data ----------
expenses = load_data()
if student_name.lower() != "teacher":
    student_expenses = expenses[expenses["Student"] == student_name].copy()
else:
    student_expenses = expenses.copy()

# ---------- Custom CSS ----------
st.markdown("""
<style>
body {background: linear-gradient(135deg, #1b1b1f, #2a2a36); color: #e0e0e0; font-family: 'Segoe UI', sans-serif;}
h1 {text-align:center; color:#58a6ff; font-weight:700;}
.stButton>button {background: linear-gradient(135deg, #1f6feb, #58a6ff); color:white; font-weight:bold; border-radius:8px; padding:6px 16px; transition: all 0.3s ease;}
.stButton>button:hover {transform: scale(1.05); background: linear-gradient(135deg, #58a6ff, #1f6feb);}
.stTextInput>div>input, .stNumberInput>div>input, .stDateInput>div>input {background-color:#161b22; color:#e0e0e0; border: 1px solid #30363d; border-radius:5px;}
.stTextInput>div>input:focus, .stNumberInput>div>input:focus, .stDateInput>div>input:focus {border-color:#58a6ff; box-shadow:0 0 10px #58a6ff33;}
.stDataFrame {border-radius:8px; overflow:hidden; box-shadow:0 0 20px #00000088;}
</style>
""", unsafe_allow_html=True)

# ---------- Header ----------
st.markdown("<h1>Smart Expense Dashboard</h1>", unsafe_allow_html=True)
st.write("---")

# ---------- Sidebar Navigation ----------
page = st.sidebar.radio("Navigate", ["Add Expense","Dashboard","Visualize","View & Export"])

# ---------- Add Expense ----------
if page == "Add Expense":
    st.header("Add Expense")
    with st.form("expense_form", clear_on_submit=True):
        category = st.selectbox("Category", ["Food","Travel","Shopping","Bills","Health","Entertainment","Other"])
        amount = st.number_input("Amount", min_value=0.5, step=0.5)
        date = st.date_input("Date", value=datetime.today())
        note = st.text_input("Note (optional)")
        submitted = st.form_submit_button("Save Expense")

        if submitted:
            new = {"Student": student_name, "Category": category, "Amount": amount,
                   "Date": pd.to_datetime(date), "Note": note}
            expenses = pd.concat([expenses, pd.DataFrame([new])], ignore_index=True)
            save_data(expenses)
            st.success("Expense saved!")

            # Refresh filtered data immediately
            if student_name.lower() != "teacher":
                student_expenses = expenses[expenses["Student"] == student_name].copy()
            else:
                student_expenses = expenses.copy()

# ---------- Dashboard ----------
elif page == "Dashboard":
    st.header("Overview & Budget Suggestions")
    if student_expenses.empty:
        st.info("No data yet.")
    else:
        budget = st.number_input("Set your monthly budget (₹)", min_value=0.0, step=100.0)
        df = student_expenses.copy()
        df["Month"] = df["Date"].dt.to_period("M").astype(str)
        month_totals = df.groupby("Month", as_index=False)["Amount"].sum().sort_values("Month")
        total_spent = df["Amount"].sum()
        top_category = df.groupby("Category")["Amount"].sum().idxmax()

        current_month = datetime.today().strftime("%Y-%m")
        spent_this_month = month_totals.loc[month_totals["Month"]==current_month, "Amount"].sum() \
            if current_month in month_totals["Month"].values else 0
        if budget > 0:
            if spent_this_month > budget:
                st.warning(f"You have exceeded your budget this month! Spent: ₹{spent_this_month:.2f}, Budget: ₹{budget:.2f}")
            else:
                st.info(f"You are within your budget. Spent: ₹{spent_this_month:.2f}, Budget: ₹{budget:.2f}")

        # KPI Overview
        c1,c2,c3 = st.columns(3)
        c1.metric("Total Spent", f"₹{total_spent:.2f}")
        c2.metric("Current Month", f"₹{spent_this_month:.2f}")
        c3.metric("Top Category", top_category)

        # Graphs
        st.subheader("Category Distribution (Donut Chart)")
        df_cat = df.groupby("Category", as_index=False)["Amount"].sum()
        fig1 = px.pie(df_cat, names="Category", values="Amount", hole=0.4, template="plotly_dark")
        st.plotly_chart(fig1, use_container_width=True)

        st.subheader("Monthly Spending (Stacked Bar)")
        df_stack = df.groupby(["Month","Category"], as_index=False)["Amount"].sum()
        fig2 = px.bar(df_stack, x="Month", y="Amount", color="Category", text="Amount",
                      title="Monthly Category Stacked", template="plotly_dark")
        fig2.update_traces(texttemplate="₹%{text:.2f}", textposition="inside")
        st.plotly_chart(fig2, use_container_width=True)

        st.subheader("Cumulative Spending Over Time")
        df_cum = df.groupby("Date", as_index=False)["Amount"].sum()
        df_cum["Cumulative"] = df_cum["Amount"].cumsum()
        fig3 = px.line(df_cum, x="Date", y="Cumulative", title="Cumulative Spending", template="plotly_dark", markers=True)
        st.plotly_chart(fig3, use_container_width=True)

# ---------- Visualize ----------
elif page == "Visualize":
    st.header("Interactive Charts")
    if student_expenses.empty:
        st.info("No data to show.")
    else:
        chart_type = st.selectbox("Chart Type", ["Pie","Bar","Line (Animated)"])
        df = student_expenses.copy()
        df["Month"] = df["Date"].dt.to_period("M").astype(str)
        placeholder = st.empty()
        if chart_type == "Pie":
            df_grouped = df.groupby("Category", as_index=False)["Amount"].sum()
            fig = px.pie(df_grouped, names="Category", values="Amount", template="plotly_dark")
        elif chart_type == "Bar":
            df_grouped = df.groupby("Category", as_index=False)["Amount"].sum()
            fig = px.bar(df_grouped, x="Category", y="Amount", color="Category", text="Amount", template="plotly_dark")
            fig.update_traces(texttemplate="₹%{text:.2f}", textposition="outside")
        elif chart_type == "Line (Animated)":
            df_monthly = df.groupby(["Month","Category"], as_index=False)["Amount"].sum()
            fig = px.line(df_monthly, x="Month", y="Amount", color="Category", markers=True,
                          template="plotly_dark", animation_frame="Month")
        placeholder.plotly_chart(fig, use_container_width=True)

# ---------- View & Export ----------
elif page == "View & Export":
    st.header("View & Export Data")
    if student_expenses.empty:
        st.info("No data available.")
    else:
        placeholder = st.empty()
        placeholder.dataframe(student_expenses)
        tmp = student_expenses.copy()
        tmp["Date"] = tmp["Date"].dt.strftime("%Y-%m-%d")
        st.download_button("Download CSV", tmp.to_csv(index=False), file_name="expenses.csv")
        if st.button("Clear My Data"):
            expenses = expenses[expenses["Student"] != student_name]
            save_data(expenses)
            st.success("Your data cleared!")
            if student_name.lower() != "teacher":
                student_expenses = expenses[expenses["Student"] == student_name].copy()
            else:
                student_expenses = expenses.copy()

