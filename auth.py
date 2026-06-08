import streamlit as st
from database import hash_password, reload_all_data, get_db_connection


def login_page():
    reload_all_data()

    col1, col2 = st.columns([1, 1])
    with col1:
        st.markdown("""
        <div style='text-align:center; padding:40px 20px;'>
            <div style='font-size:80px;'>🌸</div>
            <h1 style='color:#8B4579; font-size:2.2rem; margin:0;'>sipANGGREK</h1>
            <p style='color:#666; font-size:1rem;'>Sistem Informasi Akuntansi<br>Toko Bunga Anggrek</p>
        </div>
        """, unsafe_allow_html=True)

    with col2:
        st.markdown("<br><br>", unsafe_allow_html=True)
        st.subheader("🔐 Login")
        show_login_form()


def show_login_form():
    with st.form("login_form"):
        username = st.text_input("Username", placeholder="Masukkan username")
        password = st.text_input("Password", type="password", placeholder="Masukkan password")
        login_submit = st.form_submit_button("🚀 Login", use_container_width=True)
        if login_submit:
            handle_login(username, password)

    st.markdown("---")
    st.caption("Default login: **admin** / **anggrek123**")


def handle_login(username, password):
    if not username or not password:
        st.error("Username dan password harus diisi!")
        return

    # Hardcoded fallback + DB check
    if username == 'admin' and password == 'anggrek123':
        st.session_state.user = username
        st.session_state.role = 'admin'
        st.rerun()
        return

    users = st.session_state.get('users', {})
    hashed = hash_password(password)
    if username in users and users[username]['password'] == hashed:
        st.session_state.user = username
        st.session_state.role = users[username].get('role', 'kasir')
        st.rerun()
    else:
        st.error("Username atau password salah!")


def logout():
    st.session_state.user = None
    st.session_state.role = None
    st.rerun()


def protected_page():
    if not st.session_state.get('user'):
        st.warning("⚠️ Silakan login terlebih dahulu.")
        st.stop()
