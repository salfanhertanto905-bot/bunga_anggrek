import streamlit as st
import pandas as pd
from datetime import date
from database import (save_journal, update_inventory_sale, update_inventory_purchase,
                      get_item_hpp, reload_all_data, get_db_connection, delete_journal)


# ─────────────────────────────────────────────
# HELPER
# ─────────────────────────────────────────────
def get_account_names():
    return [a['nama'] for a in st.session_state.get('accounts', [])]


def get_product_names():
    return [m['nama'] for m in st.session_state.get('menu_items', [])]


def get_product_price(nama):
    for m in st.session_state.get('menu_items', []):
        if m['nama'] == nama:
            return m['harga_jual']
    return 0


def fmt_rp(val):
    return f"Rp {val:,.0f}".replace(",", ".")


# ─────────────────────────────────────────────
# 1. JURNAL UMUM
# ─────────────────────────────────────────────
def show_input_jurnal():
    st.title("📝 Input Jurnal")
    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
        "📋 Jurnal Umum",
        "🌸 Jurnal Penjualan Kredit",
        "🛒 Jurnal Pembelian Kredit",
        "💵 Jurnal Penerimaan Kas",
        "💸 Jurnal Pengeluaran Kas",
        "🔄 Jurnal Penyesuaian",
    ])
    with tab1:
        input_jurnal_umum()
    with tab2:
        input_jurnal_penjualan_kredit()
    with tab3:
        input_jurnal_pembelian_kredit()
    with tab4:
        input_jurnal_penerimaan_kas()
    with tab5:
        input_jurnal_pengeluaran_kas()
    with tab6:
        input_jurnal_penyesuaian()


def input_jurnal_umum():
    st.subheader("📋 Jurnal Umum")
    st.info("Gunakan jurnal umum untuk transaksi yang tidak tersedia di jurnal khusus.")

    akun_list = get_account_names()

    with st.form("jurnal_umum_form"):
        c1, c2 = st.columns(2)
        with c1:
            tgl = st.date_input("Tanggal", value=date.today())
        with c2:
            ref = st.text_input("No. Referensi (opsional)")
        keterangan = st.text_input("Keterangan Transaksi", placeholder="Deskripsi transaksi...")

        st.markdown("**Rincian Akun (min. 2 akun)**")
        entries = []
        for i in range(5):
            c1, c2, c3 = st.columns([3, 2, 2])
            with c1:
                akun = st.selectbox(f"Akun {i+1}", ["-- Pilih --"] + akun_list, key=f"akun_umum_{i}")
            with c2:
                debit = st.number_input(f"Debit {i+1}", min_value=0.0, step=1000.0, key=f"debit_umum_{i}")
            with c3:
                kredit = st.number_input(f"Kredit {i+1}", min_value=0.0, step=1000.0, key=f"kredit_umum_{i}")
            if akun != "-- Pilih --":
                entries.append({'akun': akun, 'debit': debit, 'kredit': kredit})

        submit = st.form_submit_button("💾 Simpan Jurnal Umum", use_container_width=True)
        if submit:
            valid_entries = [e for e in entries if e['debit'] > 0 or e['kredit'] > 0]
            if len(valid_entries) < 2:
                st.error("Minimal 2 akun harus diisi!")
            elif not keterangan:
                st.error("Keterangan harus diisi!")
            else:
                total_debit = sum(e['debit'] for e in valid_entries)
                total_kredit = sum(e['kredit'] for e in valid_entries)
                if abs(total_debit - total_kredit) > 0.01:
                    st.error(f"Jurnal tidak balance! Debit: {fmt_rp(total_debit)} | Kredit: {fmt_rp(total_kredit)}")
                else:
                    if save_journal("Jurnal Umum", tgl, keterangan, valid_entries, ref):
                        st.success("✅ Jurnal umum berhasil disimpan!")
                    else:
                        st.error("Gagal menyimpan jurnal.")


# ─────────────────────────────────────────────
# 2. JURNAL PENJUALAN KREDIT
# ─────────────────────────────────────────────
def input_jurnal_penjualan_kredit():
    st.subheader("🌸 Jurnal Penjualan Kredit")
    st.info("Khusus penjualan yang BELUM dibayar tunai (kredit/piutang). Untuk tunai gunakan Penerimaan Kas.")

    produk_list = get_product_names()

    with st.form("penjualan_kredit_form"):
        c1, c2 = st.columns(2)
        with c1:
            tgl = st.date_input("Tanggal Penjualan", value=date.today())
        with c2:
            jatuh_tempo = st.date_input("Jatuh Tempo")
        nama_pelanggan = st.text_input("Nama Pelanggan", placeholder="Nama pembeli...")
        produk = st.selectbox("Pilih Produk", produk_list if produk_list else ["-- Tidak ada produk --"])
        qty = st.number_input("Jumlah (unit/pot/karung/buah)", min_value=1, step=1, value=1)

        harga = get_product_price(produk) if produk_list else 0
        hpp = get_item_hpp(produk) if produk_list else 0
        total = harga * qty
        total_hpp = hpp * qty

        st.markdown(f"""
        | Keterangan | Nilai |
        |---|---|
        | Harga Jual / unit | {fmt_rp(harga)} |
        | HPP / unit | {fmt_rp(hpp)} |
        | Qty | {qty} |
        | **Total Penjualan** | **{fmt_rp(total)}** |
        | **Estimasi HPP** | **{fmt_rp(total_hpp)}** |
        """)

        submit = st.form_submit_button("💾 Simpan Jurnal Penjualan Kredit", use_container_width=True)
        if submit:
            if not nama_pelanggan:
                st.error("Nama pelanggan harus diisi!")
            elif total == 0:
                st.error("Total penjualan tidak boleh 0!")
            else:
                ket = f"Penjualan kredit {produk} x{qty} - {nama_pelanggan} (jatuh tempo: {jatuh_tempo})"
                entries = [
                    {'akun': 'Piutang Usaha',        'debit': total,    'kredit': 0},
                    {'akun': 'Penjualan',             'debit': 0,        'kredit': total},
                    {'akun': 'Harga Pokok Penjualan', 'debit': total_hpp,'kredit': 0},
                    {'akun': 'Persediaan',            'debit': 0,        'kredit': total_hpp},
                ]
                if save_journal("Jurnal Penjualan", tgl, ket, entries):
                    update_inventory_sale(produk, qty)
                    st.success("✅ Jurnal penjualan kredit berhasil disimpan!")
                else:
                    st.error("Gagal menyimpan.")


# ─────────────────────────────────────────────
# 3. JURNAL PEMBELIAN KREDIT
# ─────────────────────────────────────────────
def input_jurnal_pembelian_kredit():
    st.subheader("🛒 Jurnal Pembelian Kredit")
    st.info("Untuk pembelian barang/stok yang belum dibayar tunai.")

    inv_list = [i['nama'] for i in st.session_state.get('inventory', [])]

    with st.form("pembelian_kredit_form"):
        c1, c2 = st.columns(2)
        with c1:
            tgl = st.date_input("Tanggal Pembelian", value=date.today())
        with c2:
            supplier = st.text_input("Nama Supplier", placeholder="Nama pemasok...")
        bahan = st.selectbox("Pilih Barang", inv_list if inv_list else ["-- Tidak ada --"])
        qty = st.number_input("Jumlah", min_value=1, step=1, value=1)
        harga_beli = st.number_input("Harga Beli / unit (Rp)", min_value=0.0, step=1000.0)
        total = harga_beli * qty
        st.markdown(f"**Total Pembelian: {fmt_rp(total)}**")

        submit = st.form_submit_button("💾 Simpan Jurnal Pembelian Kredit", use_container_width=True)
        if submit:
            if total == 0:
                st.error("Total pembelian tidak boleh 0!")
            else:
                ket = f"Pembelian kredit {bahan} x{qty} dari {supplier}"
                entries = [
                    {'akun': 'Persediaan',   'debit': total, 'kredit': 0},
                    {'akun': 'Utang Usaha',  'debit': 0,     'kredit': total},
                ]
                if save_journal("Jurnal Pembelian", tgl, ket, entries):
                    update_inventory_purchase(bahan, qty)
                    st.success("✅ Jurnal pembelian kredit berhasil disimpan!")
                else:
                    st.error("Gagal menyimpan.")


# ─────────────────────────────────────────────
# 4. JURNAL PENERIMAAN KAS
# ─────────────────────────────────────────────
def input_jurnal_penerimaan_kas():
    st.subheader("💵 Jurnal Penerimaan Kas")

    produk_list = get_product_names()
    sumber_list = ["Penjualan Tunai", "Penerimaan Piutang", "Setoran Modal", "Pinjaman Bank", "Lainnya"]

    with st.form("penerimaan_kas_form"):
        c1, c2 = st.columns(2)
        with c1:
            tgl = st.date_input("Tanggal", value=date.today())
        with c2:
            sumber = st.selectbox("Sumber Penerimaan", sumber_list)

        calculated_total = 0.0
        produk_sel = None
        qty_sel = 1

        if sumber == "Penjualan Tunai":
            produk_sel = st.selectbox("Pilih Produk", produk_list if produk_list else ["--"])
            qty_sel = st.number_input("Jumlah", min_value=1, step=1, value=1)
            harga = get_product_price(produk_sel) if produk_list else 0
            calculated_total = harga * qty_sel
            st.info(f"Total harga jual: **{fmt_rp(calculated_total)}**")

        elif sumber == "Penerimaan Piutang":
            nama_pelanggan = st.text_input("Nama Pelanggan (yang melunasi)")

        keterangan = st.text_input("Keterangan", placeholder="Keterangan penerimaan kas...")
        jumlah = st.number_input(
            "Jumlah Diterima (Rp)",
            min_value=float(calculated_total) if calculated_total > 0 else 0.0,
            step=1000.0,
            value=float(calculated_total) if calculated_total > 0 else 0.0
        )

        submit = st.form_submit_button("💾 Simpan Jurnal Penerimaan Kas", use_container_width=True)
        if submit:
            if jumlah <= 0:
                st.error("Jumlah penerimaan harus lebih dari 0!")
            else:
                entries = [{'akun': 'Kas', 'debit': jumlah, 'kredit': 0}]

                if sumber == "Penjualan Tunai":
                    hpp = get_item_hpp(produk_sel) * qty_sel if produk_sel else 0
                    entries.append({'akun': 'Penjualan', 'debit': 0, 'kredit': jumlah})
                    if hpp > 0:
                        entries.append({'akun': 'Harga Pokok Penjualan', 'debit': hpp, 'kredit': 0})
                        entries.append({'akun': 'Persediaan', 'debit': 0, 'kredit': hpp})
                    ket = keterangan or f"Penjualan tunai {produk_sel} x{qty_sel}"
                elif sumber == "Penerimaan Piutang":
                    entries.append({'akun': 'Piutang Usaha', 'debit': 0, 'kredit': jumlah})
                    ket = keterangan or "Penerimaan piutang"
                elif sumber == "Setoran Modal":
                    entries.append({'akun': 'Modal Pemilik', 'debit': 0, 'kredit': jumlah})
                    ket = keterangan or "Setoran modal pemilik"
                elif sumber == "Pinjaman Bank":
                    entries.append({'akun': 'Utang Bank', 'debit': 0, 'kredit': jumlah})
                    ket = keterangan or "Pinjaman bank"
                else:
                    entries.append({'akun': 'Penjualan', 'debit': 0, 'kredit': jumlah})
                    ket = keterangan or "Penerimaan kas lainnya"

                total_d = sum(e['debit'] for e in entries)
                total_k = sum(e['kredit'] for e in entries)
                if abs(total_d - total_k) > 0.01:
                    st.error(f"Jurnal tidak balance! D:{fmt_rp(total_d)} K:{fmt_rp(total_k)}")
                else:
                    if save_journal("Jurnal Penerimaan Kas", tgl, ket, entries):
                        if sumber == "Penjualan Tunai" and produk_sel:
                            update_inventory_sale(produk_sel, qty_sel)
                        st.success("✅ Jurnal penerimaan kas berhasil disimpan!")
                    else:
                        st.error("Gagal menyimpan.")


# ─────────────────────────────────────────────
# 5. JURNAL PENGELUARAN KAS
# ─────────────────────────────────────────────
def input_jurnal_pengeluaran_kas():
    st.subheader("💸 Jurnal Pengeluaran Kas")

    inv_list = [i['nama'] for i in st.session_state.get('inventory', [])]
    jenis_list = [
        "Pembelian Bahan/Stok Tunai",
        "Pembayaran Utang",
        "Beban Gaji",
        "Beban Utilitas (Listrik/Air)",
        "Beban Administrasi Bank",
        "Prive Pemilik",
        "Beban Lain-lain",
    ]

    with st.form("pengeluaran_kas_form"):
        c1, c2 = st.columns(2)
        with c1:
            tgl = st.date_input("Tanggal", value=date.today())
        with c2:
            jenis = st.selectbox("Jenis Pengeluaran", jenis_list)

        bahan_beli = None
        qty_beli = 1

        if jenis == "Pembelian Bahan/Stok Tunai":
            bahan_beli = st.selectbox("Pilih Barang", inv_list if inv_list else ["--"])
            qty_beli = st.number_input("Jumlah", min_value=1, step=1, value=1)

        keterangan = st.text_input("Keterangan", placeholder="Keterangan pengeluaran...")
        penerima = st.text_input("Penerima / Tujuan", placeholder="Opsional...")
        jumlah = st.number_input("Jumlah Pengeluaran (Rp)", min_value=0.0, step=1000.0)

        submit = st.form_submit_button("💾 Simpan Jurnal Pengeluaran Kas", use_container_width=True)
        if submit:
            if jumlah <= 0:
                st.error("Jumlah pengeluaran harus lebih dari 0!")
            else:
                entries = [{'akun': 'Kas', 'debit': 0, 'kredit': jumlah}]
                if jenis == "Pembelian Bahan/Stok Tunai":
                    entries.append({'akun': 'Persediaan', 'debit': jumlah, 'kredit': 0})
                    ket = keterangan or f"Pembelian tunai {bahan_beli} x{qty_beli}"
                elif jenis == "Pembayaran Utang":
                    entries.append({'akun': 'Utang Usaha', 'debit': jumlah, 'kredit': 0})
                    ket = keterangan or f"Pembayaran utang kepada {penerima}"
                elif jenis == "Beban Gaji":
                    entries.append({'akun': 'Beban Gaji', 'debit': jumlah, 'kredit': 0})
                    ket = keterangan or f"Pembayaran gaji {penerima}"
                elif jenis == "Beban Utilitas (Listrik/Air)":
                    entries.append({'akun': 'Beban Utilitas', 'debit': jumlah, 'kredit': 0})
                    ket = keterangan or "Beban utilitas"
                elif jenis == "Beban Administrasi Bank":
                    entries.append({'akun': 'Beban Administrasi Bank', 'debit': jumlah, 'kredit': 0})
                    ket = keterangan or "Beban administrasi bank"
                elif jenis == "Prive Pemilik":
                    entries.append({'akun': 'Prive Pemilik', 'debit': jumlah, 'kredit': 0})
                    ket = keterangan or f"Prive pemilik - {penerima}"
                else:
                    entries.append({'akun': 'Beban Lain-lain', 'debit': jumlah, 'kredit': 0})
                    ket = keterangan or "Pengeluaran kas lain-lain"

                total_d = sum(e['debit'] for e in entries)
                total_k = sum(e['kredit'] for e in entries)
                if abs(total_d - total_k) > 0.01:
                    st.error(f"Jurnal tidak balance! D:{fmt_rp(total_d)} K:{fmt_rp(total_k)}")
                else:
                    if save_journal("Jurnal Pengeluaran Kas", tgl, ket, entries):
                        if jenis == "Pembelian Bahan/Stok Tunai" and bahan_beli:
                            update_inventory_purchase(bahan_beli, qty_beli)
                        st.success("✅ Jurnal pengeluaran kas berhasil disimpan!")
                    else:
                        st.error("Gagal menyimpan.")


# ─────────────────────────────────────────────
# 6. JURNAL PENYESUAIAN
# ─────────────────────────────────────────────
def input_jurnal_penyesuaian():
    st.subheader("🔄 Jurnal Penyesuaian")
    st.info("Digunakan di akhir periode untuk menyesuaikan saldo akun agar sesuai kondisi sebenarnya.")

    akun_list = get_account_names()
    jenis_list = [
        "Penyusutan Peralatan",
        "Pemakaian Perlengkapan",
        "Beban Dibayar Dimuka",
        "Akrual Beban",
        "Penyesuaian Persediaan",
        "Lainnya",
    ]

    with st.form("jurnal_penyesuaian_form"):
        c1, c2 = st.columns(2)
        with c1:
            tgl = st.date_input("Tanggal", value=date.today())
        with c2:
            jenis = st.selectbox("Jenis Penyesuaian", jenis_list)
        keterangan = st.text_input("Keterangan", placeholder="Deskripsi penyesuaian...")

        st.markdown("**Akun Debit dan Kredit**")
        c1, c2, c3 = st.columns(3)
        with c1:
            akun_debit = st.selectbox("Akun Debit", akun_list, key="adj_debit_akun")
        with c2:
            akun_kredit = st.selectbox("Akun Kredit", akun_list, key="adj_kredit_akun")
        with c3:
            jumlah = st.number_input("Jumlah (Rp)", min_value=0.0, step=1000.0)

        submit = st.form_submit_button("💾 Simpan Jurnal Penyesuaian", use_container_width=True)
        if submit:
            if jumlah <= 0:
                st.error("Jumlah harus lebih dari 0!")
            elif akun_debit == akun_kredit:
                st.error("Akun debit dan kredit tidak boleh sama!")
            else:
                ket = keterangan or f"Penyesuaian: {jenis}"
                entries = [
                    {'akun': akun_debit,  'debit': jumlah, 'kredit': 0},
                    {'akun': akun_kredit, 'debit': 0,       'kredit': jumlah},
                ]
                if save_journal("Jurnal Penyesuaian", tgl, ket, entries):
                    st.success("✅ Jurnal penyesuaian berhasil disimpan!")
                else:
                    st.error("Gagal menyimpan.")


# ─────────────────────────────────────────────
# 7. DAFTAR SEMUA JURNAL
# ─────────────────────────────────────────────
def show_all_journals():
    st.title("📚 Daftar Semua Jurnal")
    journals = st.session_state.get('journals', [])

    if not journals:
        st.info("Belum ada transaksi jurnal.")
        return

    # Filter
    c1, c2 = st.columns(2)
    with c1:
        tipe_filter = st.selectbox("Filter Tipe", ["Semua"] + list({j['tipe'] for j in journals}))
    with c2:
        search = st.text_input("Cari keterangan...", placeholder="Ketik untuk mencari...")

    filtered = journals
    if tipe_filter != "Semua":
        filtered = [j for j in filtered if j['tipe'] == tipe_filter]
    if search:
        filtered = [j for j in filtered if search.lower() in j['keterangan'].lower()]

    st.markdown(f"**Total: {len(filtered)} transaksi**")

    for j in reversed(filtered):
        total_d = sum(e['debit'] for e in j['entries'])
        total_k = sum(e['kredit'] for e in j['entries'])
        with st.expander(f"📌 [{j['tipe']}] {j['tanggal']} | {j['keterangan'][:60]} | {fmt_rp(total_d)}"):
            st.markdown(f"**Ref:** {j.get('ref', '-')} | **Status:** {j.get('status', '-')}")
            entry_df = pd.DataFrame([{
                'Akun': e['akun'],
                'Debit (Rp)': fmt_rp(e['debit']) if e['debit'] else '',
                'Kredit (Rp)': fmt_rp(e['kredit']) if e['kredit'] else '',
            } for e in j['entries']])
            st.dataframe(entry_df, use_container_width=True, hide_index=True)
            st.markdown(f"**Total D:** {fmt_rp(total_d)} | **Total K:** {fmt_rp(total_k)}")

            if st.button(f"🗑️ Hapus Jurnal #{j['id']}", key=f"del_{j['id']}"):
                if delete_journal(j['id']):
                    st.success("Jurnal berhasil dihapus.")
                    st.rerun()
