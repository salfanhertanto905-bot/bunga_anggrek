import streamlit as st
import pandas as pd
from database import reload_all_data


def fmt_rp(val):
    if val is None:
        return "Rp 0"
    return f"Rp {abs(val):,.0f}".replace(",", ".")


# ─────────────────────────────────────────────
# BUKU BESAR
# ─────────────────────────────────────────────
def show_buku_besar():
    st.title("📖 Buku Besar")

    accounts = st.session_state.get('accounts', [])
    journals = st.session_state.get('journals', [])

    if not accounts:
        st.info("Tidak ada data akun.")
        return

    akun_names = [a['nama'] for a in accounts]
    selected_akun = st.selectbox("Pilih Akun", ["Semua Akun"] + akun_names)

    if selected_akun == "Semua Akun":
        display_accounts = accounts
    else:
        display_accounts = [a for a in accounts if a['nama'] == selected_akun]

    for akun in display_accounts:
        nama = akun['nama']
        saldo_normal = akun['saldo_normal']

        # Kumpulkan semua entries untuk akun ini
        entries_akun = []
        for j in journals:
            for e in j['entries']:
                if e['akun'] == nama:
                    entries_akun.append({
                        'Tanggal': j['tanggal'],
                        'Keterangan': j['keterangan'][:50],
                        'Ref': j.get('ref', ''),
                        'Debit': e['debit'],
                        'Kredit': e['kredit'],
                    })

        if not entries_akun:
            continue

        with st.expander(f"📊 {akun['kode']} - {nama} (Saldo: {fmt_rp(akun['saldo'])})"):
            df = pd.DataFrame(entries_akun)
            # Hitung saldo berjalan
            saldo_berjalan = 0
            saldo_list = []
            for _, row in df.iterrows():
                if saldo_normal == 'Debit':
                    saldo_berjalan += row['Debit'] - row['Kredit']
                else:
                    saldo_berjalan += row['Kredit'] - row['Debit']
                saldo_list.append(fmt_rp(saldo_berjalan))
            df['Saldo'] = saldo_list
            df['Debit'] = df['Debit'].apply(lambda x: fmt_rp(x) if x > 0 else '')
            df['Kredit'] = df['Kredit'].apply(lambda x: fmt_rp(x) if x > 0 else '')
            st.dataframe(df, use_container_width=True, hide_index=True)


# ─────────────────────────────────────────────
# NERACA SALDO
# ─────────────────────────────────────────────
def show_semua_neraca_saldo():
    st.title("⚖️ Neraca Saldo")

    tabs = st.tabs(["Neraca Saldo Sebelum Penyesuaian", "Neraca Saldo Setelah Penyesuaian"])

    with tabs[0]:
        _show_neraca("sebelum")
    with tabs[1]:
        _show_neraca("setelah")


def _show_neraca(tipe):
    accounts = st.session_state.get('accounts', [])
    journals = st.session_state.get('journals', [])

    if tipe == "sebelum":
        exclude_tipe = ["Jurnal Penyesuaian", "Jurnal Penutup"]
        label = "Sebelum Penyesuaian"
    else:
        exclude_tipe = ["Jurnal Penutup"]
        label = "Setelah Penyesuaian"

    st.subheader(f"Neraca Saldo {label}")

    # Hitung saldo dari jurnal (exclud penyesuaian jika sebelum)
    saldo_dict = {}
    for akun in accounts:
        saldo_dict[akun['nama']] = {'saldo_normal': akun['saldo_normal'], 'total_debit': 0, 'total_kredit': 0}

    for j in journals:
        if j['tipe'] in exclude_tipe:
            continue
        for e in j['entries']:
            if e['akun'] in saldo_dict:
                saldo_dict[e['akun']]['total_debit'] += e['debit']
                saldo_dict[e['akun']]['total_kredit'] += e['kredit']

    rows = []
    total_d = 0
    total_k = 0
    for akun in accounts:
        nama = akun['nama']
        d = saldo_dict[nama]['total_debit']
        k = saldo_dict[nama]['total_kredit']
        if d == 0 and k == 0:
            continue
        if akun['saldo_normal'] == 'Debit':
            saldo = d - k
            rows.append({'Kode': akun['kode'], 'Nama Akun': nama, 'Debit': fmt_rp(max(saldo, 0)), 'Kredit': fmt_rp(max(-saldo, 0))})
            if saldo >= 0:
                total_d += saldo
            else:
                total_k += abs(saldo)
        else:
            saldo = k - d
            rows.append({'Kode': akun['kode'], 'Nama Akun': nama, 'Debit': fmt_rp(max(-saldo, 0)), 'Kredit': fmt_rp(max(saldo, 0))})
            if saldo >= 0:
                total_k += saldo
            else:
                total_d += abs(saldo)

    if rows:
        df = pd.DataFrame(rows)
        st.dataframe(df, use_container_width=True, hide_index=True)
        st.markdown(f"**Total Debit: {fmt_rp(total_d)} | Total Kredit: {fmt_rp(total_k)}**")
        if abs(total_d - total_k) < 1:
            st.success("✅ Neraca Saldo BALANCE")
        else:
            st.warning(f"⚠️ Selisih: {fmt_rp(abs(total_d - total_k))}")
    else:
        st.info("Belum ada transaksi.")


# ─────────────────────────────────────────────
# LAPORAN KEUANGAN
# ─────────────────────────────────────────────
def show_laporan_keuangan():
    st.title("📊 Laporan Keuangan")

    tabs = st.tabs([
        "💰 Laporan Laba Rugi",
        "📋 Laporan Perubahan Ekuitas",
        "🏦 Laporan Posisi Keuangan (Neraca)",
        "💵 Laporan Arus Kas",
    ])

    accounts = st.session_state.get('accounts', [])
    journals = st.session_state.get('journals', [])

    # Hitung saldo tiap akun dari jurnal
    saldo = {}
    for akun in accounts:
        saldo[akun['nama']] = {'saldo_normal': akun['saldo_normal'], 'd': 0, 'k': 0}

    for j in journals:
        for e in j['entries']:
            if e['akun'] in saldo:
                saldo[e['akun']]['d'] += e['debit']
                saldo[e['akun']]['k'] += e['kredit']

    def get_saldo(nama):
        if nama not in saldo:
            return 0
        s = saldo[nama]
        if s['saldo_normal'] == 'Debit':
            return s['d'] - s['k']
        else:
            return s['k'] - s['d']

    # ── LABA RUGI ──
    with tabs[0]:
        st.subheader("Laporan Laba Rugi")
        st.markdown("**Toko Bunga Anggrek**")

        pendapatan = get_saldo('Penjualan')
        hpp = get_saldo('Harga Pokok Penjualan')
        laba_kotor = pendapatan - hpp

        beban_list = [
            ('Beban Gaji',                get_saldo('Beban Gaji')),
            ('Beban Utilitas',            get_saldo('Beban Utilitas')),
            ('Beban Administrasi Bank',   get_saldo('Beban Administrasi Bank')),
            ('Beban Penyusutan',          get_saldo('Beban Penyusutan')),
            ('Beban Pupuk',               get_saldo('Beban Pupuk')),
            ('Beban Pot',                 get_saldo('Beban Pot')),
            ('Beban Lain-lain',           get_saldo('Beban Lain-lain')),
        ]
        total_beban = sum(v for _, v in beban_list)
        laba_bersih = laba_kotor - total_beban

        st.markdown(f"""
| Keterangan | Jumlah |
|---|---|
| **Pendapatan** | |
| Penjualan | {fmt_rp(pendapatan)} |
| **Harga Pokok Penjualan** | ({fmt_rp(hpp)}) |
| **Laba Kotor** | **{fmt_rp(laba_kotor)}** |
| | |
| **Beban Operasional** | |
""")
        for nama, val in beban_list:
            if val > 0:
                st.markdown(f"| {nama} | ({fmt_rp(val)}) |")
        st.markdown(f"""
| **Total Beban** | **({fmt_rp(total_beban)})** |
| **Laba Bersih** | **{fmt_rp(laba_bersih)}** |
""")
        if laba_bersih >= 0:
            st.success(f"✅ Laba Bersih: {fmt_rp(laba_bersih)}")
        else:
            st.error(f"❌ Rugi Bersih: {fmt_rp(abs(laba_bersih))}")

    # ── PERUBAHAN EKUITAS ──
    with tabs[1]:
        st.subheader("Laporan Perubahan Ekuitas")
        modal_awal = get_saldo('Modal Pemilik')
        prive = get_saldo('Prive Pemilik')
        laba_bersih_val = get_saldo('Penjualan') - get_saldo('Harga Pokok Penjualan') - sum(
            get_saldo(n) for n in ['Beban Gaji','Beban Utilitas','Beban Administrasi Bank',
                                   'Beban Penyusutan','Beban Lain-lain','Beban Pupuk','Beban Pot']
        )
        modal_akhir = modal_awal + laba_bersih_val - prive

        st.markdown(f"""
| Keterangan | Jumlah |
|---|---|
| Modal Awal | {fmt_rp(modal_awal)} |
| + Laba Bersih | {fmt_rp(laba_bersih_val)} |
| - Prive Pemilik | ({fmt_rp(prive)}) |
| **Modal Akhir** | **{fmt_rp(modal_akhir)}** |
""")

    # ── NERACA / POSISI KEUANGAN ──
    with tabs[2]:
        st.subheader("Laporan Posisi Keuangan (Neraca)")

        # ASET
        kas = get_saldo('Kas')
        bank = get_saldo('Bank')
        piutang = get_saldo('Piutang Usaha')
        persediaan = get_saldo('Persediaan')
        perlengkapan = get_saldo('Perlengkapan')
        bdd = get_saldo('Beban Dibayar Dimuka')
        peralatan = get_saldo('Peralatan')
        akm_peny = get_saldo('Akm. Penyusutan Peralatan')
        total_aset_lancar = kas + bank + piutang + persediaan + perlengkapan + bdd
        total_aset_tetap = peralatan - akm_peny
        total_aset = total_aset_lancar + total_aset_tetap

        # KEWAJIBAN & EKUITAS
        utang_usaha = get_saldo('Utang Usaha')
        utang_bank = get_saldo('Utang Bank')
        total_kewajiban = utang_usaha + utang_bank

        modal_akhir_val = get_saldo('Modal Pemilik') + laba_bersih_val - get_saldo('Prive Pemilik')
        total_ke = total_kewajiban + modal_akhir_val

        c1, c2 = st.columns(2)
        with c1:
            st.markdown("**ASET**")
            st.markdown(f"""
| Aset Lancar | |
|---|---|
| Kas | {fmt_rp(kas)} |
| Bank | {fmt_rp(bank)} |
| Piutang Usaha | {fmt_rp(piutang)} |
| Persediaan | {fmt_rp(persediaan)} |
| Perlengkapan | {fmt_rp(perlengkapan)} |
| **Total Aset Lancar** | **{fmt_rp(total_aset_lancar)}** |

| Aset Tetap | |
|---|---|
| Peralatan | {fmt_rp(peralatan)} |
| Akm. Penyusutan | ({fmt_rp(akm_peny)}) |
| **Total Aset Tetap** | **{fmt_rp(total_aset_tetap)}** |

**Total Aset: {fmt_rp(total_aset)}**
""")
        with c2:
            st.markdown("**KEWAJIBAN & EKUITAS**")
            st.markdown(f"""
| Kewajiban | |
|---|---|
| Utang Usaha | {fmt_rp(utang_usaha)} |
| Utang Bank | {fmt_rp(utang_bank)} |
| **Total Kewajiban** | **{fmt_rp(total_kewajiban)}** |

| Ekuitas | |
|---|---|
| Modal Pemilik | {fmt_rp(modal_akhir_val)} |
| **Total Ekuitas** | **{fmt_rp(modal_akhir_val)}** |

**Total Kewajiban + Ekuitas: {fmt_rp(total_ke)}**
""")
        if abs(total_aset - total_ke) < 1:
            st.success("✅ Neraca BALANCE")
        else:
            st.warning(f"⚠️ Selisih: {fmt_rp(abs(total_aset - total_ke))}")

    # ── ARUS KAS ──
    with tabs[3]:
        st.subheader("Laporan Arus Kas")

        kas_masuk = 0
        kas_keluar = 0
        for j in journals:
            if 'Penerimaan Kas' in j['tipe']:
                for e in j['entries']:
                    if e['akun'] == 'Kas':
                        kas_masuk += e['debit']
            elif 'Pengeluaran Kas' in j['tipe']:
                for e in j['entries']:
                    if e['akun'] == 'Kas':
                        kas_keluar += e['kredit']

        net_kas = kas_masuk - kas_keluar
        st.markdown(f"""
| Keterangan | Jumlah |
|---|---|
| **Arus Kas Masuk** | {fmt_rp(kas_masuk)} |
| **Arus Kas Keluar** | ({fmt_rp(kas_keluar)}) |
| **Arus Kas Bersih** | **{fmt_rp(net_kas)}** |
""")
        if net_kas >= 0:
            st.success(f"✅ Arus Kas Bersih Positif: {fmt_rp(net_kas)}")
        else:
            st.error(f"❌ Arus Kas Bersih Negatif: ({fmt_rp(abs(net_kas))})")
