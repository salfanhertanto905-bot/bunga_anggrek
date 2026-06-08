# 🌸 sipANGGREK – Sistem Informasi Akuntansi Toko Bunga Anggrek

Sistem akuntansi digital berbasis Python + Streamlit + SQLite, 
mengikuti panduan sipAblak (Buku Panduan Kelompok 13), diadaptasi untuk 
**Toko Bunga Anggrek**.

---

## 📦 Produk & Harga

| Produk | Harga Jual | Satuan |
|---|---|---|
| Anggrek Bulan (Phalaenopsis) | Rp 120.000 | pot |
| Anggrek Dendrobium | Rp 85.000 | pot |
| Anggrek Vanda | Rp 100.000 | pot |
| Anggrek Grammatophyllum | Rp 110.000 | pot |
| Pupuk | Rp 120.000 | karung |
| Pot | Rp 5.000 | buah |

---

## 🚀 LANGKAH-LANGKAH MENJALANKAN SISTEM

### Prasyarat
- Python 3.11+ sudah terinstal
- VS Code sudah terinstal

---

### Langkah 1 – Buka Folder di VS Code
1. Buka **VS Code**
2. Klik **File → Open Folder**
3. Pilih folder `bunga_anggrek` ini
4. Klik **Select Folder**

---

### Langkah 2 – Buka Terminal di VS Code
Tekan `` Ctrl + ` `` (backtick) atau klik **Terminal → New Terminal**

---

### Langkah 3 – Install Library yang Dibutuhkan
Ketik perintah berikut di terminal VS Code:

```bash
pip install streamlit pandas
```

Tunggu sampai selesai (butuh koneksi internet).

---

### Langkah 4 – Jalankan Aplikasi
Ketik perintah berikut di terminal:

```bash
streamlit run app.py
```

Atau jika streamlit tidak dikenali:

```bash
python -m streamlit run app.py
```

---

### Langkah 5 – Buka di Browser
Setelah perintah dijalankan, browser akan otomatis terbuka, atau buka manual:

```
http://localhost:8501
```

---

### Langkah 6 – Login
- **Username:** `admin`
- **Password:** `anggrek123`

---

## 📋 Alur Penggunaan Sistem

1. **Login** dengan akun admin
2. **Input Neraca Saldo Awal** – isi saldo awal rekening
3. **Input Jurnal** – pilih jenis jurnal yang sesuai:
   - Jurnal Penjualan Kredit (piutang)
   - Jurnal Pembelian Kredit (utang)
   - Jurnal Penerimaan Kas (uang masuk)
   - Jurnal Pengeluaran Kas (uang keluar)
   - Jurnal Penyesuaian (akhir periode)
   - Jurnal Umum (transaksi lainnya)
4. **Buku Besar** – lihat mutasi per akun
5. **Neraca Saldo** – cek keseimbangan debit-kredit
6. **Laporan Keuangan** – lihat Laba Rugi, Neraca, Arus Kas
7. **Persediaan & HPP** – kelola stok bunga anggrek
8. **Buku Pembantu** – rincian piutang, utang, dan stok

---

## 🗂️ Struktur File

```
bunga_anggrek/
├── app.py                  ← File utama (jalankan ini)
├── database.py             ← Database SQLite & fungsi inti
├── auth.py                 ← Login, logout, proteksi halaman
├── jurnal_functions.py     ← 6 jenis jurnal akuntansi
├── laporan_functions.py    ← Buku besar, neraca saldo, laporan keuangan
├── persediaan_functions.py ← Manajemen stok & HPP
├── requirements.txt        ← Daftar library
├── README.md               ← Panduan ini
└── anggrek_accounting.db   ← Database SQLite (dibuat otomatis)
```

---

## ⚠️ Catatan Penting
- File `anggrek_accounting.db` akan dibuat otomatis saat pertama kali dijalankan
- Jangan hapus file `.db` agar data tidak hilang
- Untuk reset data: hapus file `anggrek_accounting.db` lalu jalankan ulang
