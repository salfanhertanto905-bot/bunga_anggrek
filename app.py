import streamlit as st
import sqlite3
from database import init_session_state, reload_all_data, get_db_connection
from auth import login_page, logout, protected_page
from jurnal_functions import show_input_jurnal, show_all_journals
from laporan_functions import show_buku_besar, show_semua_neraca_saldo, show_laporan_keuangan
from persediaan_functions import show_persediaan, show_buku_pembantu

# ─────────────────────────────────────────────
# KONFIGURASI HALAMAN
# ─────────────────────────────────────────────
st.set_page_config(
    page_title="sipANGGREK - Sistem Akuntansi Toko Bunga",
    page_icon="🌸",
    layout="wide",
    initial_sidebar_state="expanded",
)

# CSS kustom tema bunga anggrek
st.markdown("""
<style>
    .main-header {
        background: linear-gradient(135deg, #8B4579, #C76BA8);
        color: white;
        padding: 1rem 1.5rem;
        border-radius: 10px;
        margin-bottom: 1rem;
    }
    .metric-card {
        background: #fdf4fb;
        border-left: 4px solid #8B4579;
        padding: 0.5rem;
        border-radius: 5px;
    }
    .stMetric label { color: #8B4579 !important; }
    [data-testid="stSidebar"] { background-color: #2d1b2e; }
    [data-testid="stSidebar"] * { color: #f0d8ec !important; }
    [data-testid="stSidebar"] .stSelectbox label { color: #f0d8ec !important; }
</style>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────
# INISIALISASI
# ─────────────────────────────────────────────
try:
    init_session_state()
except Exception as e:
    st.error(f"Gagal inisialisasi: {e}")
    st.info("Coba refresh halaman.")

reload_all_data()

# ─────────────────────────────────────────────
# DASHBOARD
# ─────────────────────────────────────────────
def show_dashboard():
    st.markdown("""
    <div class="main-header">
        <h1>🌸 sipANGGREK – Sistem Akuntansi Toko Bunga Anggrek</h1>
        <p style="margin:0; opacity:0.9;">Sistem Informasi Akuntansi Digital</p>
    </div>
    """, unsafe_allow_html=True)

    user = st.session_state.get('user', 'Admin')
    st.info(f"🌺 Selamat datang, **{user}**! Kelola keuangan toko bunga anggrek Anda dengan mudah.")

    # Ambil data ringkasan
    accounts = st.session_state.get('accounts', [])
    journals = st.session_state.get('journals', [])
    inventory = st.session_state.get('inventory', [])

    def get_saldo_akun(nama):
        for a in accounts:
            if a['nama'] == nama:
                return a['saldo']
        return 0

    kas = get_saldo_akun('Kas')
    penjualan = get_saldo_akun('Penjualan')
    piutang = get_saldo_akun('Piutang Usaha')
    utang = get_saldo_akun('Utang Usaha')
    persediaan_val = sum(i['stok_sekarang'] * i['harga_beli'] for i in inventory)

    # Metrics
    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric("💵 Kas", f"Rp {kas:,.0f}".replace(",","."))
    col2.metric("🌸 Total Penjualan", f"Rp {penjualan:,.0f}".replace(",","."))
    col3.metric("📋 Piutang", f"Rp {piutang:,.0f}".replace(",","."))
    col4.metric("📄 Utang", f"Rp {utang:,.0f}".replace(",","."))
    col5.metric("📦 Nilai Stok", f"Rp {persediaan_val:,.0f}".replace(",","."))

    st.markdown("---")

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("📌 Jurnal Terbaru")
        if journals:
            recent = list(reversed(journals[-5:]))
            data = []
            for j in recent:
                total = sum(e['debit'] for e in j['entries'])
                data.append({
                    'Tanggal': j['tanggal'],
                    'Tipe': j['tipe'],
                    'Keterangan': j['keterangan'][:45] + '...' if len(j['keterangan']) > 45 else j['keterangan'],
                    'Jumlah': f"Rp {total:,.0f}".replace(",", "."),
                })
            import pandas as pd
            st.dataframe(pd.DataFrame(data), use_container_width=True, hide_index=True)
        else:
            st.info("Belum ada transaksi jurnal.")

    with col2:
        st.subheader("🌺 Stok Bunga Anggrek")
        stok_data = []
        for item in inventory:
            stok = item['stok_sekarang']
            status = "✅" if stok >= 5 else ("⚠️" if stok > 0 else "❌")
            stok_data.append({
                'Produk': item['nama'],
                'Stok': stok,
                'Satuan': item['satuan'],
                'Harga Jual': f"Rp {item['harga_jual']:,.0f}".replace(",", "."),
                '': status,
            })
        if stok_data:
            import pandas as pd
            st.dataframe(pd.DataFrame(stok_data), use_container_width=True, hide_index=True)

    st.markdown("---")
    st.subheader("ℹ️ Informasi Sistem")
    c1, c2 = st.columns(2)
    with c1:
        st.write("**Fitur yang Tersedia:**")
        st.write("* 🔐 Login & Manajemen User")
        st.write("* 📝 6 Jenis Jurnal Akuntansi")
        st.write("* 📖 Buku Besar Otomatis")
        st.write("* ⚖️ Neraca Saldo")
        st.write("* 📊 4 Laporan Keuangan")
        st.write("* 📦 Manajemen Persediaan")
        st.write("* 📋 Buku Pembantu")
    with c2:
        st.write("**Statistik Data:**")
        st.write(f"* {len(accounts)} Akun Rekening")
        st.write(f"* {len(journals)} Transaksi Jurnal")
        st.write(f"* {len(inventory)} Jenis Produk")
        st.write("**Produk Utama:**")
        st.write("* 🌸 Anggrek Bulan – Rp 120.000")
        st.write("* 🌿 Anggrek Dendrobium – Rp 85.000")
        st.write("* 🌺 Anggrek Vanda – Rp 100.000")
        st.write("* 🌼 Anggrek Grammatophyllum – Rp 110.000")


# ─────────────────────────────────────────────
# HALAMAN NERACA SALDO AWAL
# ─────────────────────────────────────────────
def show_saldo_awal():
    st.title("📊 Input Neraca Saldo Awal")
    st.info("Isi saldo awal untuk setiap rekening saat memulai pembukuan.")

    accounts = st.session_state.get('accounts', [])
    conn = get_db_connection()
    cursor = conn.cursor()

    with st.form("saldo_awal_form"):
        st.markdown("**Masukkan Saldo Awal Rekening:**")
        saldo_inputs = {}

        for akun in accounts:
            val = st.number_input(
                f"{akun['kode']} - {akun['nama']} ({akun['saldo_normal']})",
                min_value=0.0, step=1000.0, key=f"sa_{akun['kode']}",
                value=float(akun['saldo'])
            )
            saldo_inputs[akun['nama']] = val

        submit = st.form_submit_button("💾 Simpan Saldo Awal", use_container_width=True)
        if submit:
            try:
                for nama, saldo in saldo_inputs.items():
                    cursor.execute(
                        "UPDATE accounts SET saldo=? WHERE nama=?",
                        (saldo, nama)
                    )
                    cursor.execute(
                        "INSERT OR REPLACE INTO initial_balances (akun, saldo_awal) VALUES (?,?)",
                        (nama, saldo)
                    )
                conn.commit()
                reload_all_data()
                st.success("✅ Saldo awal berhasil disimpan!")
            except Exception as e:
                st.error(f"Gagal: {e}")


# ─────────────────────────────────────────────
# SIDEBAR & ROUTING
# ─────────────────────────────────────────────
if st.session_state.get('user'):
    with st.sidebar:
        st.markdown("""
        <div style='text-align:center; padding: 10px 0;'>
            <div style='font-size:3rem;'>🌸</div>
            <h2 style='color:#f0d8ec; margin:0;'>sipANGGREK</h2>
            <p style='color:#d4a0c8; font-size:0.8rem;'>Akuntansi Toko Bunga</p>
        </div>
        """, unsafe_allow_html=True)
        st.markdown("---")
        st.write(f"👤 **User:** {st.session_state.get('user')}")
        if st.button("🚪 Logout", use_container_width=True):
            logout()
        st.markdown("---")

        st.title("🗂️ Navigasi")
        page = st.selectbox("Pilih Halaman", [
            "Dashboard",
            "Input Neraca Saldo Awal",
            "Input Jurnal",
            "Daftar Semua Jurnal",
            "Buku Besar",
            "Neraca Saldo",
            "Laporan Keuangan",
            "Persediaan & HPP",
            "Buku Pembantu",
        ])

    # Routing
    if page == "Dashboard":
        protected_page()
        show_dashboard()
    elif page == "Input Neraca Saldo Awal":
        protected_page()
        show_saldo_awal()
    elif page == "Input Jurnal":
        protected_page()
        show_input_jurnal()
    elif page == "Daftar Semua Jurnal":
        protected_page()
        show_all_journals()
    elif page == "Buku Besar":
        protected_page()
        show_buku_besar()
    elif page == "Neraca Saldo":
        protected_page()
        show_semua_neraca_saldo()
    elif page == "Laporan Keuangan":
        protected_page()
        show_laporan_keuangan()
    elif page == "Persediaan & HPP":
        protected_page()
        show_persediaan()
    elif page == "Buku Pembantu":
        protected_page()
        show_buku_pembantu()
else:
    login_page()
