# ============================================================
# app.py — Streamlit Railway Booking System (FINAL WORKING VERSION)
# ============================================================

import streamlit as st
from db import fetch_all, execute_query, get_conn
import pandas as pd
from datetime import date
import bcrypt
import re
import hashlib
import time

# -----------------------------------------------------------
# Page Setup
# -----------------------------------------------------------
st.set_page_config(page_title="Railway Ticket Booking", layout="wide")
st.title("🚆 Railway Ticket Booking System")

# -----------------------------------------------------------
# Helper Functions
# -----------------------------------------------------------
def load_trains_df():
    rows = fetch_all("""
        SELECT train_id, train_name, train_type,
               source, destination,
               departure_time, arrival_time, base_price, available_seats
        FROM trains
        ORDER BY train_id;
    """)
    return pd.DataFrame(rows, columns=[
        "ID", "Train Name", "Type", "Source", "Destination",
        "Departure", "Arrival", "Base Price", "Seats Left"
    ])

def calc_final_price(base_amount, train_id):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT FN_CalculateFinalPrice(%s, %s)", (base_amount, train_id))
    val = cur.fetchone()[0]
    cur.close()
    conn.close()
    return float(val)

def call_book_procedure(user_id, train_id, seats, journey_date, amount, method):
    conn = get_conn()
    cur = conn.cursor()
    args = [user_id, train_id, seats, journey_date, amount, method, 0]
    result = cur.callproc("SP_BookTicket", args)
    conn.commit()
    cur.close()
    conn.close()
    return result[-1]

# -----------------------------------------------------------
# Validation Helpers
# -----------------------------------------------------------
def is_valid_name(name):
    return bool(re.match(r'^[A-Za-z ]+$', name))

def is_valid_email(email):
    return bool(re.match(r'^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$', email))

def is_valid_phone(phone):
    return bool(re.match(r'^[0-9]{10}$', phone))

# -----------------------------------------------------------
# Authentication Functions
# -----------------------------------------------------------
def register_user(name, email, phone, password):
    if not is_valid_name(name):
        st.sidebar.error("❌ Invalid name. Only alphabets and spaces allowed.")
        return False
    if not is_valid_email(email):
        st.sidebar.error("❌ Invalid email format.")
        return False
    if not is_valid_phone(phone):
        st.sidebar.error("❌ Phone must be exactly 10 digits.")
        return False

    hashed_pw = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
    try:
        execute_query(
            "INSERT INTO users (name, email, phone, password) VALUES (%s, %s, %s, %s)",
            (name, email, phone, hashed_pw.decode('utf-8'))
        )
        return True
    except Exception as e:
        st.sidebar.error(f"⚠️ Registration failed: {e}")
        return False

def login_user(email, password):
    rows = fetch_all("SELECT user_id, name, password FROM users WHERE email=%s", (email,))
    if not rows:
        return None, None

    user_id, name, stored_hash = rows[0]
    if not stored_hash:
        return None, None

    try:
        # Try bcrypt check
        if bcrypt.checkpw(password.encode('utf-8'), stored_hash.encode('utf-8')):
            return user_id, name
    except ValueError:
        # Fall back to SHA256 (for older users/admin)
        hashed_input = hashlib.sha256(password.encode('utf-8')).hexdigest()
        if hashed_input == stored_hash:
            return user_id, name

    return None, None

def admin_login(email, password):
    hashed_pw = hashlib.sha256(password.encode('utf-8')).hexdigest()
    rows = fetch_all(
        "SELECT user_id, name FROM users WHERE email=%s AND password=%s AND is_admin=1",
        (email, hashed_pw)
    )
    if rows:
        admin_id, name = rows[0]
        return admin_id
    return None

# -----------------------------------------------------------
# Session State Setup
# -----------------------------------------------------------
for key in ["logged_in", "user_id", "user_name", "admin_logged_in", "admin_id"]:
    if key not in st.session_state:
        st.session_state[key] = None if "id" in key else False

# -----------------------------------------------------------
# Sidebar Login
# -----------------------------------------------------------
st.sidebar.title("🔐 Choose Login Mode")
mode = st.sidebar.radio("Login As:", ["User", "Admin"])

if mode == "User":
    st.sidebar.subheader("User Login / Register")
    choice = st.sidebar.radio("Action", ["Login", "Register"])

    if choice == "Register":
        name = st.sidebar.text_input("Full Name")
        email = st.sidebar.text_input("Email")
        phone = st.sidebar.text_input("Phone (10 digits)")
        pw = st.sidebar.text_input("Password", type="password")
        if st.sidebar.button("Register"):
            if name and email and pw and phone:
                if register_user(name, email, phone, pw):
                    st.sidebar.success("✅ Registration successful! Please log in.")
            else:
                st.sidebar.warning("Please fill all fields.")
    else:
        email = st.sidebar.text_input("Email")
        pw = st.sidebar.text_input("Password", type="password")
        if st.sidebar.button("Login"):
            user_id, user_name = login_user(email, pw)
            if user_id:
                st.session_state["logged_in"] = True
                st.session_state["user_id"] = user_id
                st.session_state["user_name"] = user_name
                st.session_state["admin_logged_in"] = False
                st.sidebar.success(f"Welcome, {user_name} 👋")
            else:
                st.sidebar.error("Invalid email or password")

    if st.session_state["logged_in"]:
        if st.sidebar.button("Logout User"):
            for k in ["logged_in", "user_id", "user_name"]:
                st.session_state[k] = None if "id" in k else False
            st.sidebar.info("Logged out successfully.")

elif mode == "Admin":
    st.sidebar.subheader("Admin Login")
    email = st.sidebar.text_input("Admin Email")
    pw = st.sidebar.text_input("Password", type="password")
    if st.sidebar.button("Login as Admin"):
        admin_id = admin_login(email, pw)
        if admin_id:
            st.session_state["admin_logged_in"] = True
            st.session_state["admin_id"] = admin_id
            st.session_state["logged_in"] = False
            st.sidebar.success("✅ Logged in as Admin")
        else:
            st.sidebar.error("❌ Invalid credentials")

    if st.session_state["admin_logged_in"]:
        if st.sidebar.button("Logout Admin"):
            st.session_state["admin_logged_in"] = False
            st.session_state["admin_id"] = None
            st.sidebar.info("Admin logged out successfully.")

# -----------------------------------------------------------
# MAIN INTERFACE
# -----------------------------------------------------------
if not st.session_state["logged_in"] and not st.session_state["admin_logged_in"]:
    st.warning("🔒 Please log in as User or Admin to access the system.")

# ============================= USER DASHBOARD =============================
elif st.session_state["logged_in"]:
    st.success(f"Welcome {st.session_state['user_name']}! You can now book your tickets.")
    tab1, tab2, tab3, tab4 = st.tabs([
        "🔍 Search Trains",
        "🎫 Book Ticket",
        "💳 Make Payment / Cancel Booking",
        "📄 View Bookings & Tickets"
    ])

    # SEARCH TRAINS
    with tab1:
        st.subheader("Available Trains")
        st.dataframe(load_trains_df(), use_container_width=True)

    # BOOK TICKET
    with tab2:
        st.subheader("Book a Ticket")
        st.dataframe(load_trains_df(), use_container_width=True)
        col1, col2, col3 = st.columns(3)
        with col1:
            train_id = st.number_input("Train ID", min_value=1)
            seats = st.number_input("Seats", min_value=1, value=1)
        with col2:
            journey = st.date_input("Journey Date", date.today())
            base_price = st.number_input("Base Price (leave 0 for auto)", min_value=0.0, value=0.0)
        with col3:
            method = st.selectbox("Payment Method", ["UPI", "CARD", "NETBANKING"])

        if st.button("Calculate Final Price"):
            if base_price <= 0:
                r = fetch_all("SELECT base_price FROM trains WHERE train_id=%s", (train_id,))
                base_price = float(r[0][0]) if r else 0
            final = calc_final_price(base_price, train_id)
            st.info(f"Final Ticket Price: ₹{final:.2f}")
            st.session_state['calc_price'] = final

        if st.button("Book Ticket"):
            if "calc_price" not in st.session_state:
                st.warning("Calculate price first.")
            else:
                amount = st.session_state['calc_price']
                booking_id = call_book_procedure(
                    st.session_state["user_id"], int(train_id), int(seats), journey, amount, method
                )
                if booking_id > 0:
                    st.success(f"✅ Booking Successful! ID = {booking_id}")
                    st.session_state['last_booking_id'] = booking_id
                elif booking_id == -2:
                    st.error("❌ Not enough seats available.")
                else:
                    st.error("❌ Database error.")

    # PAYMENT / CANCEL
    with tab3:
        st.subheader("Make Payment / Cancel Booking")
        b_id = st.number_input("Booking ID", min_value=1, value=st.session_state.get('last_booking_id', 1))
        if st.button("Mark Payment as SUCCESS"):
            execute_query("""
                UPDATE payments SET status='SUCCESS', payment_date=NOW()
                WHERE booking_id=%s
            """, (b_id,))
            st.success("✅ Payment confirmed and ticket issued.")
            time.sleep(1)
            st.rerun()

        if st.button("Cancel Booking"):
            details = fetch_all("""
                SELECT train_id, seats_booked FROM bookings
                WHERE booking_id=%s AND status!='CANCELLED'
            """, (b_id,))
            if details:
                train_id, seats_booked = details[0]
                execute_query("UPDATE bookings SET status='CANCELLED' WHERE booking_id=%s", (b_id,))
                execute_query("UPDATE tickets SET status='CANCELLED' WHERE booking_id=%s", (b_id,))
                execute_query("""
                    UPDATE trains SET available_seats=available_seats+%s WHERE train_id=%s
                """, (seats_booked, train_id))
                st.success(f"🚫 Cancelled. {seats_booked} seats restored to train {train_id}.")
            else:
                st.warning("Booking invalid or already cancelled.")

    # VIEW BOOKINGS & TICKETS
    with tab4:
        st.subheader("Your Bookings")
        bookings = fetch_all("""
            SELECT b.booking_id, t.train_name, t.source, t.destination,
                   b.journey_date, b.seats_booked, b.status
            FROM bookings b
            JOIN trains t ON b.train_id=t.train_id
            WHERE b.user_id=%s
            ORDER BY b.booking_date DESC;
        """, (st.session_state["user_id"],))
        if bookings:
            df_b = pd.DataFrame(bookings, columns=[
                "Booking ID", "Train", "Source", "Destination", "Journey Date", "Seats", "Status"
            ])
            st.dataframe(df_b, use_container_width=True)
        else:
            st.info("No bookings found.")

        st.divider()
        st.subheader("Your Tickets")
        tickets = fetch_all("""
            SELECT tk.ticket_id, tk.pnr, t.train_name, t.source, t.destination,
                   b.journey_date, tk.issue_date, tk.status
            FROM tickets tk
            JOIN bookings b ON tk.booking_id=b.booking_id
            JOIN trains t ON b.train_id=t.train_id
            WHERE b.user_id=%s
            ORDER BY tk.issue_date DESC;
        """, (st.session_state["user_id"],))
        if tickets:
            df_t = pd.DataFrame(tickets, columns=[
                "Ticket ID", "PNR", "Train", "Source", "Destination",
                "Journey Date", "Issue Date", "Ticket Status"
            ])
            st.dataframe(df_t, use_container_width=True)
        else:
            st.info("No tickets found for your account yet.")

# ============================= ADMIN DASHBOARD =============================
elif st.session_state["admin_logged_in"]:
    st.success("👨‍💼 Welcome Admin! Manage trains below.")
    st.header("🚉 Admin Panel")

    st.markdown("### ➕ Add New Train")
    t_name = st.text_input("Train Name")
    t_type = st.selectbox("Type", ["Normal", "Superfast"])
    src = st.text_input("Source")
    dst = st.text_input("Destination")
    depart = st.time_input("Departure Time")
    arrive = st.time_input("Arrival Time")
    price = st.number_input("Base Price", min_value=100.0, step=50.0)
    seats = st.number_input("Total Seats", min_value=10, step=10)
    if st.button("Add Train"):
        if src == dst:
            st.error("Source and destination cannot be the same.")
        else:
            execute_query("""
                INSERT INTO trains (train_name, train_type, source, destination,
                                    departure_time, arrival_time, base_price,
                                    total_seats, available_seats)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (t_name, t_type, src, dst, depart, arrive, price, seats, seats))
            st.success(f"✅ Train '{t_name}' added successfully!")

    st.markdown("### 📋 Current Trains List")
    st.dataframe(load_trains_df(), use_container_width=True)
