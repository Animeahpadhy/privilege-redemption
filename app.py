import streamlit as st
import gspread
import pandas as pd
from datetime import datetime
from google.oauth2.service_account import Credentials
import json
import os

# -------------------------
# PAGE CONFIG
# -------------------------
st.set_page_config(page_title="Privilege Redemption", layout="centered")

# -------------------------
# GOOGLE CONNECTION
# -------------------------
scope = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive"
]

# Dual mode credentials
if "GOOGLE_CREDENTIALS" in os.environ:
    creds_dict = json.loads(os.environ["GOOGLE_CREDENTIALS"])
    creds = Credentials.from_service_account_info(creds_dict, scopes=scope)
else:
    creds = Credentials.from_service_account_file("credentials.json", scopes=scope)

client = gspread.authorize(creds)

sheet = client.open_by_url("https://docs.google.com/spreadsheets/d/1yUjDA0sKJqpPAERAy6ismSj7scv7cAdo62JDs4KNSAU/edit")

customer_sheet = sheet.worksheet("Customers")
login_sheet = sheet.worksheet("Store_Login")
audit_sheet = sheet.worksheet("Audit_Log")

# -------------------------
# CACHING (SPEED BOOST)
# -------------------------
@st.cache_data(ttl=60)
def load_customers():
    return customer_sheet.get_all_records()

@st.cache_data(ttl=60)
def load_logins():
    return login_sheet.get_all_records()

# -------------------------
# SESSION STATE
# -------------------------
if "login" not in st.session_state:
    st.session_state.login = False

if "role" not in st.session_state:
    st.session_state.role = ""

if "store" not in st.session_state:
    st.session_state.store = ""

# -------------------------
# LOGIN PAGE
# -------------------------
if not st.session_state.login:

    st.title("🔐 Login")

    user = st.text_input("User ID")
    password = st.text_input("Password", type="password")

    if st.button("Login"):

        data = load_logins()

        for row in data:
            if row['Store_Code'] == user and str(row['Password']) == password:
                st.session_state.login = True
                st.session_state.store = user
                st.session_state.role = str(row['Role']).strip().upper()
                st.success("Login Successful ✅")
                st.rerun()

        st.error("Invalid Credentials ❌")

# -------------------------
# MAIN APP
# -------------------------
else:

    if st.button("Logout"):
        st.session_state.login = False
        st.rerun()

    role = st.session_state.role
    st.success(f"Logged in as {st.session_state.store} ({role})")

    # =====================
    # STORE VIEW
    # =====================
    if role == "STORE":

        st.title("🎯 Privilege Redemption")

        mobile = st.text_input("Enter Mobile Number").strip()

        if mobile:

            data = load_customers()

            # ⚡ Fast lookup
            customer_dict = {str(r['Mobile']): r for r in data}
            details = customer_dict.get(mobile)

            if details:

                row_no = data.index(details) + 2

                st.write("👤 Name:", details['Name'])
                st.write("🎁 Offer:", details['Offer'])
                st.write("📌 Status:", details['Redeemed'])

                if details['Redeemed'] == "YES":
                    st.error("Already Redeemed ❌")
                    st.button("Already Redeemed", disabled=True)

                else:
                    if st.button("Redeem"):

                        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                        customer_sheet.update_cell(row_no, 5, "YES")
                        customer_sheet.update_cell(row_no, 6, now)
                        customer_sheet.update_cell(row_no, 7, st.session_state.store)

                        audit_sheet.append_row([
                            mobile,
                            st.session_state.store,
                            now,
                            "SUCCESS",
                            "Redeemed"
                        ])

                        st.success("Redeemed Successfully ✅")

                        # 🔄 Refresh cache
                        st.cache_data.clear()
                        st.rerun()

            else:
                st.error("Customer not found ❌")

    # =====================
    # MIS VIEW
    # =====================
    elif role == "MIS":

        st.title("📊 MIS Dashboard")

        data = load_customers()
        df = pd.DataFrame(data)

        st.dataframe(df)

        st.download_button(
            "Download Report",
            df.to_csv(index=False),
            file_name="privilege_report.csv"
        )

    # =====================
    # UNKNOWN ROLE
    # =====================
    else:
        st.error("Role not defined properly ❌")
