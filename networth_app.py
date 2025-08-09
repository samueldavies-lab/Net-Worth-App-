import streamlit as st
import requests
import math
from datetime import date

# Mock HPI index data (monthly index per area) — in real use, replace with real dataset or API
# Format: {area_code: {year_month: index_value}}
HPI_SAMPLE = {
    "E02000001": {  # example MSOA code
        "2024-08": 110,
        "2023-08": 105,
    },
    # Add more area codes & monthly indices as needed
}

def lookup_area(postcode):
    try:
        r = requests.get(f"https://api.postcodes.io/postcodes/{postcode}")
        r.raise_for_status()
        data = r.json()
        return data['result']['msoa']  # Using MSOA for fine granularity
    except:
        return None

def get_annual_rate_for_area(area_code, year_month_now="2024-08"):
    # For demo, just use sample data
    if area_code in HPI_SAMPLE:
        idx_now = HPI_SAMPLE[area_code].get(year_month_now)
        year_month_last = f"{int(year_month_now[:4]) - 1}{year_month_now[4:]}"
        idx_last_year = HPI_SAMPLE[area_code].get(year_month_last)
        if idx_now and idx_last_year:
            return (idx_now / idx_last_year) - 1
    # Fallback default annual appreciation 3%
    return 0.03

def calculate_property_daily_updates(property_value, mortgage_balance, monthly_payment, mortgage_annual_rate, annual_appreciation):
    daily_rate = (1 + annual_appreciation) ** (1/365) - 1
    daily_appreciation_value = property_value * daily_rate

    monthly_interest_rate = mortgage_annual_rate / 12 / 100.0
    monthly_interest = mortgage_balance * monthly_interest_rate
    monthly_principal = max(monthly_payment - monthly_interest, 0)
    days_in_month = 30
    daily_principal_reduction = monthly_principal / days_in_month

    property_value += daily_appreciation_value
    mortgage_balance -= daily_principal_reduction
    property_equity = property_value - mortgage_balance

    return property_value, mortgage_balance, property_equity

def calculate_interest_accrued(balance, annual_rate):
    daily_rate = annual_rate / 365 / 100
    return balance * daily_rate

def main():
    st.title("Net Worth Daily Tracker Prototype")

    st.header("Properties")
    properties = []
    add_property = True
    while add_property:
        with st.expander("Add a property"):
            postcode = st.text_input("Property postcode (UK)", key=f"postcode_{len(properties)}")
            property_value = st.number_input("Current estimated property value (£)", min_value=0.0, format="%.2f", key=f"prop_val_{len(properties)}")
            mortgage_balance = st.number_input("Outstanding mortgage balance (£)", min_value=0.0, format="%.2f", key=f"mort_bal_{len(properties)}")
            monthly_payment = st.number_input("Monthly mortgage payment (£)", min_value=0.0, format="%.2f", key=f"mort_pay_{len(properties)}")
            mortgage_rate = st.number_input("Mortgage annual interest rate (%)", min_value=0.0, format="%.2f", key=f"mort_rate_{len(properties)}")

            if st.button(f"Add Property #{len(properties) + 1}"):
                if not postcode or property_value <= 0 or mortgage_rate < 0:
                    st.error("Please enter valid data")
                else:
                    properties.append({
                        "postcode": postcode.strip(),
                        "property_value": property_value,
                        "mortgage_balance": mortgage_balance,
                        "monthly_payment": monthly_payment,
                        "mortgage_rate": mortgage_rate,
                    })
                    st.success("Property added! Scroll down to continue or add another.")

        add_property = st.checkbox("Add another property", value=False, key=f"add_another_{len(properties)}")

    st.header("Stocks")
    stocks = []
    add_stock = True
    while add_stock:
        with st.expander("Add a stock holding"):
            ticker = st.text_input("Stock ticker (e.g., AAPL)", key=f"ticker_{len(stocks)}")
            shares = st.number_input("Number of shares", min_value=0.0, format="%.4f", key=f"shares_{len(stocks)}")
            price = st.number_input("Current share price (£)", min_value=0.0, format="%.2f", key=f"price_{len(stocks)}")
            if st.button(f"Add Stock #{len(stocks) + 1}"):
                if not ticker or shares <= 0 or price < 0:
                    st.error("Please enter valid stock data")
                else:
                    stocks.append({
                        "ticker": ticker.upper().strip(),
                        "shares": shares,
                        "price": price,
                    })
                    st.success("Stock added! Scroll down to continue or add another.")
        add_stock = st.checkbox("Add another stock", value=False, key=f"add_another_stock_{len(stocks)}")

    st.header("Savings")
    savings_balance = st.number_input("Total savings balance (£)", min_value=0.0, format="%.2f")
    savings_rate = st.number_input("Annual savings interest rate (%)", min_value=0.0, format="%.2f")

    st.header("Debts")
    debts_balance = st.number_input("Total debt balance (£)", min_value=0.0, format="%.2f")
    debts_rate = st.number_input("Annual debt interest rate (%)", min_value=0.0, format="%.2f")

    if st.button("Calculate Daily Net Worth"):
        # Process properties for equity
        total_property_equity = 0
        for p in properties:
            area_code = lookup_area(p['postcode'])
            annual_appreciation = get_annual_rate_for_area(area_code)
            prop_val, mort_bal, prop_equity = calculate_property_daily_updates(
                p['property_value'], p['mortgage_balance'], p['monthly_payment'], p['mortgage_rate'], annual_appreciation)
            total_property_equity += prop_equity

        # Stocks value
        total_stocks = sum([s['shares'] * s['price'] for s in stocks])

        # Savings interest (daily accrued)
        daily_savings_interest = calculate_interest_accrued(savings_balance, savings_rate)
        total_savings = savings_balance + daily_savings_interest

        # Debt interest (daily accrued)
        daily_debt_interest = calculate_interest_accrued(debts_balance, debts_rate)
        total_debt = debts_balance + daily_debt_interest

        # Net worth calculation
        net_worth = total_property_equity + total_stocks + total_savings - total_debt

        st.markdown(f"### Summary")
        st.write(f"**Property equity:** £{total_property_equity:,.2f}")
        st.write(f"**Stocks value:** £{total_stocks:,.2f}")
        st.write(f"**Savings balance + daily interest:** £{total_savings:,.2f} (+£{daily_savings_interest:,.2f} interest)")
        st.write(f"**Debt balance + daily interest:** £{total_debt:,.2f} (+£{daily_debt_interest:,.2f} interest)")
        st.write(f"### Estimated net worth today: £{net_worth:,.2f}")

if __name__ == "__main__":
    main()
