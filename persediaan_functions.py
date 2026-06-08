import streamlit as st
import pandas as pd
from database import get_db_connection, reload_all_data


def fmt_rp(val):
    return f"Rp {val:,.0f}".replace(",", ".")


# ─────────────────────────────────────────────
# MANAJEMEN PERSEDIAAN
# ─────────────────────────────────────────────
def show_persediaan():
    st.title("🌺 Manajemen Persediaan Bunga Anggrek")

    tabs = st.tabs(["📦 Daftar Stok", "➕ Tambah/Edit Produk", "📊 Menu & Harga"])

    with tabs[0]:
        _show_stok()
    with tabs[1]:
        _edit_produk()
    with tabs[2]:
        _show_menu_hpp()


def _show_stok():
    st.subheader("📦 Daftar Stok Produk")

    inventory = st.session_state.get('inventory', [])
    if not inventory:
        st.info("Belum ada data produk.")
        return

    data = []
    for item in inventory:
        stok = item['stok_sekarang']
        status = "✅ Aman" if stok >= 5 else ("⚠️ Rendah" if stok > 0 else "❌ Habis")
        data.append({
            'Nama Produk': item['nama'],
            'Stok': stok,
            'Satuan': item['satuan'],
            'Harga Beli': fmt_rp(item['harga_beli']),
            'Harga Jual': fmt_rp(item['harga_jual']),
            'Margin': fmt_rp(item['harga_jual'] - item['harga_beli']),
            'Status': status,
        })

    df = pd.DataFrame(data)
    st.dataframe(df, use_container_width=True, hide_index=True)

    # Ringkasan nilai persediaan
    total_nilai = sum(i['stok_sekarang'] * i['harga_beli'] for i in inventory)
    total_jual = sum(i['stok_sekarang'] * i['harga_jual'] for i in inventory)
    c1, c2 = st.columns(2)
    c1.metric("Nilai Persediaan (HPP)", fmt_rp(total_nilai))
    c2.metric("Potensi Penjualan", fmt_rp(total_jual))


def _edit_produk():
    st.subheader("➕ Tambah / Update Stok Produk")

    inventory = st.session_state.get('inventory', [])
    nama_list = [i['nama'] for i in inventory]

    with st.form("edit_produk_form"):
        aksi = st.radio("Aksi", ["Tambah Stok Produk Baru", "Update Stok Produk Ada"])

        if aksi == "Tambah Stok Produk Baru":
            nama = st.text_input("Nama Produk Baru")
            satuan = st.selectbox("Satuan", ["pot", "buah", "karung", "kg", "bungkus", "unit"])
            stok_awal = st.number_input("Stok Awal", min_value=0.0, step=1.0)
            harga_beli = st.number_input("Harga Beli / unit (Rp)", min_value=0.0, step=1000.0)
            harga_jual = st.number_input("Harga Jual / unit (Rp)", min_value=0.0, step=1000.0)
            submit = st.form_submit_button("💾 Tambah Produk", use_container_width=True)
            if submit:
                if not nama:
                    st.error("Nama produk harus diisi!")
                else:
                    conn = get_db_connection()
                    cursor = conn.cursor()
                    try:
                        cursor.execute(
                            "INSERT OR IGNORE INTO inventory (nama, stok_awal, stok_sekarang, harga_beli, harga_jual, satuan) VALUES (?,?,?,?,?,?)",
                            (nama, stok_awal, stok_awal, harga_beli, harga_jual, satuan)
                        )
                        cursor.execute(
                            "INSERT OR IGNORE INTO menu_items (nama, harga_jual, bahan) VALUES (?,?,?)",
                            (nama, harga_jual, nama)
                        )
                        conn.commit()
                        reload_all_data()
                        st.success(f"✅ Produk '{nama}' berhasil ditambahkan!")
                    except Exception as e:
                        st.error(f"Gagal: {e}")
        else:
            produk_sel = st.selectbox("Pilih Produk", nama_list if nama_list else ["--"])
            tambah_stok = st.number_input("Tambah / Kurangi Stok", step=1.0)
            harga_jual_baru = st.number_input("Update Harga Jual (0 = tidak diubah)", min_value=0.0, step=1000.0)
            submit = st.form_submit_button("💾 Update", use_container_width=True)
            if submit:
                conn = get_db_connection()
                cursor = conn.cursor()
                try:
                    cursor.execute(
                        "UPDATE inventory SET stok_sekarang = stok_sekarang + ? WHERE nama=?",
                        (tambah_stok, produk_sel)
                    )
                    if harga_jual_baru > 0:
                        cursor.execute(
                            "UPDATE inventory SET harga_jual=? WHERE nama=?",
                            (harga_jual_baru, produk_sel)
                        )
                        cursor.execute(
                            "UPDATE menu_items SET harga_jual=? WHERE nama=?",
                            (harga_jual_baru, produk_sel)
                        )
                    conn.commit()
                    reload_all_data()
                    st.success(f"✅ Stok '{produk_sel}' berhasil diperbarui!")
                except Exception as e:
                    st.error(f"Gagal: {e}")


def _show_menu_hpp():
    st.subheader("📊 Daftar Produk & Harga")

    inventory = st.session_state.get('inventory', [])
    if not inventory:
        st.info("Belum ada data produk.")
        return

    st.markdown("### 🌸 Daftar Harga Bunga Anggrek")
    data = []
    for item in inventory:
        margin = item['harga_jual'] - item['harga_beli']
        margin_pct = (margin / item['harga_beli'] * 100) if item['harga_beli'] > 0 else 0
        data.append({
            'Nama Produk': item['nama'],
            'Satuan': item['satuan'],
            'Harga Beli (HPP)': fmt_rp(item['harga_beli']),
            'Harga Jual': fmt_rp(item['harga_jual']),
            'Margin': fmt_rp(margin),
            'Margin %': f"{margin_pct:.1f}%",
        })

    df = pd.DataFrame(data)
    st.dataframe(df, use_container_width=True, hide_index=True)

    # Highlight produk bunga
    st.markdown("""
    ---
    #### 🌺 Ketentuan Harga Produk Utama

    | Produk | Harga Jual |
    |---|---|
    | Anggrek Bulan (Phalaenopsis) | **Rp 120.000 / pot** |
    | Anggrek Dendrobium | **Rp 85.000 / pot** |
    | Anggrek Vanda | **Rp 100.000 / pot** |
    | Anggrek Grammatophyllum | **Rp 110.000 / pot** |
    | Pupuk | **Rp 120.000 / karung** |
    | Pot | **Rp 5.000 / buah** |
    """)


# ─────────────────────────────────────────────
# BUKU PEMBANTU
# ─────────────────────────────────────────────
def show_buku_pembantu():
    st.title("📋 Buku Pembantu")

    tabs = st.tabs(["💳 Buku Piutang", "📄 Buku Utang", "📦 Buku Persediaan"])

    journals = st.session_state.get('journals', [])

    with tabs[0]:
        st.subheader("💳 Buku Pembantu Piutang")
        piutang_data = []
        for j in journals:
            for e in j['entries']:
                if e['akun'] == 'Piutang Usaha' and e['debit'] > 0:
                    piutang_data.append({
                        'Tanggal': j['tanggal'],
                        'Keterangan': j['keterangan'][:60],
                        'Debit (Rp)': fmt_rp(e['debit']),
                        'Kredit (Rp)': '',
                    })
                elif e['akun'] == 'Piutang Usaha' and e['kredit'] > 0:
                    piutang_data.append({
                        'Tanggal': j['tanggal'],
                        'Keterangan': j['keterangan'][:60],
                        'Debit (Rp)': '',
                        'Kredit (Rp)': fmt_rp(e['kredit']),
                    })
        if piutang_data:
            st.dataframe(pd.DataFrame(piutang_data), use_container_width=True, hide_index=True)
        else:
            st.info("Belum ada transaksi piutang.")

    with tabs[1]:
        st.subheader("📄 Buku Pembantu Utang")
        utang_data = []
        for j in journals:
            for e in j['entries']:
                if e['akun'] == 'Utang Usaha' and e['kredit'] > 0:
                    utang_data.append({
                        'Tanggal': j['tanggal'],
                        'Keterangan': j['keterangan'][:60],
                        'Debit (Rp)': '',
                        'Kredit (Rp)': fmt_rp(e['kredit']),
                    })
                elif e['akun'] == 'Utang Usaha' and e['debit'] > 0:
                    utang_data.append({
                        'Tanggal': j['tanggal'],
                        'Keterangan': j['keterangan'][:60],
                        'Debit (Rp)': fmt_rp(e['debit']),
                        'Kredit (Rp)': '',
                    })
        if utang_data:
            st.dataframe(pd.DataFrame(utang_data), use_container_width=True, hide_index=True)
        else:
            st.info("Belum ada transaksi utang.")

    with tabs[2]:
        st.subheader("📦 Buku Pembantu Persediaan")
        _show_stok()
