import sqlite3
import pandas as pd
import streamlit as st
import hashlib
import json

# ─────────────────────────────────────────────
# 1. INISIALISASI DATABASE
# ─────────────────────────────────────────────
def init_database():
    conn = sqlite3.connect('anggrek_accounting.db', check_same_thread=False)
    conn.execute("PRAGMA journal_mode=WAL")
    cursor = conn.cursor()

    # Tabel users
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT DEFAULT 'kasir'
        )
    ''')

    # Tabel accounts (rekening akuntansi)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS accounts (
            kode TEXT PRIMARY KEY,
            nama TEXT NOT NULL,
            tipe TEXT NOT NULL,
            saldo_normal TEXT NOT NULL,
            saldo REAL DEFAULT 0
        )
    ''')

    # Tabel inventory (stok produk/bahan)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS inventory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nama TEXT UNIQUE NOT NULL,
            stok_awal REAL DEFAULT 0,
            stok_sekarang REAL DEFAULT 0,
            harga_beli REAL DEFAULT 0,
            harga_jual REAL DEFAULT 0,
            satuan TEXT DEFAULT 'pot'
        )
    ''')

    # Tabel menu_items (produk yang dijual)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS menu_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nama TEXT UNIQUE NOT NULL,
            harga_jual REAL NOT NULL,
            bahan TEXT
        )
    ''')

    # Tabel journals (transaksi utama)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS journals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tipe TEXT NOT NULL,
            tanggal TEXT NOT NULL,
            keterangan TEXT NOT NULL,
            ref_text TEXT,
            status TEXT DEFAULT 'Belum Diposting'
        )
    ''')

    # Tabel journal_entries (rincian debit/kredit)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS journal_entries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            journal_id INTEGER NOT NULL,
            akun_nama TEXT NOT NULL,
            debit REAL DEFAULT 0,
            kredit REAL DEFAULT 0,
            FOREIGN KEY (journal_id) REFERENCES journals(id)
        )
    ''')

    # Tabel initial_balances (saldo awal)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS initial_balances (
            akun TEXT PRIMARY KEY,
            saldo_awal REAL NOT NULL
        )
    ''')

    conn.commit()
    return conn


# ─────────────────────────────────────────────
# 2. ISI DATA AWAL
# ─────────────────────────────────────────────
def init_default_data(conn):
    cursor = conn.cursor()

    # Admin default
    try:
        hashed = hash_password('anggrek123')
        cursor.execute(
            "INSERT OR IGNORE INTO users (username, password, role) VALUES (?, ?, ?)",
            ('admin', hashed, 'admin')
        )
    except Exception as e:
        print(f"Error insert user: {e}")

    # Daftar rekening standar
    default_accounts = [
        # ASET
        ('101', 'Kas',                      'Aset',       'Debit',  0),
        ('102', 'Bank',                     'Aset',       'Debit',  0),
        ('103', 'Piutang Usaha',            'Aset',       'Debit',  0),
        ('104', 'Persediaan',               'Aset',       'Debit',  0),
        ('105', 'Perlengkapan',             'Aset',       'Debit',  0),
        ('106', 'Beban Dibayar Dimuka',     'Aset',       'Debit',  0),
        ('111', 'Peralatan',                'Aset Tetap', 'Debit',  0),
        ('112', 'Akm. Penyusutan Peralatan','Aset Tetap', 'Kredit', 0),
        # KEWAJIBAN
        ('201', 'Utang Usaha',              'Kewajiban',  'Kredit', 0),
        ('202', 'Utang Bank',               'Kewajiban',  'Kredit', 0),
        # EKUITAS
        ('301', 'Modal Pemilik',            'Ekuitas',    'Kredit', 0),
        ('302', 'Prive Pemilik',            'Ekuitas',    'Debit',  0),
        # PENDAPATAN
        ('401', 'Penjualan',                'Pendapatan', 'Kredit', 0),
        # BEBAN / HPP
        ('501', 'Harga Pokok Penjualan',    'Beban',      'Debit',  0),
        ('502', 'Beban Gaji',               'Beban',      'Debit',  0),
        ('503', 'Beban Utilitas',           'Beban',      'Debit',  0),
        ('504', 'Beban Administrasi Bank',  'Beban',      'Debit',  0),
        ('505', 'Beban Penyusutan',         'Beban',      'Debit',  0),
        ('506', 'Beban Lain-lain',          'Beban',      'Debit',  0),
        ('507', 'Beban Pupuk',              'Beban',      'Debit',  0),
        ('508', 'Beban Pot',                'Beban',      'Debit',  0),
    ]

    try:
        cursor.executemany(
            "INSERT OR IGNORE INTO accounts (kode, nama, tipe, saldo_normal, saldo) VALUES (?,?,?,?,?)",
            default_accounts
        )
    except Exception as e:
        print(f"Error insert accounts: {e}")

    # Saldo awal Kas dan Modal = 0 (pengguna isi sendiri)
    try:
        cursor.execute("INSERT OR IGNORE INTO initial_balances (akun, saldo_awal) VALUES (?,?)", ('Kas', 0))
        cursor.execute("INSERT OR IGNORE INTO initial_balances (akun, saldo_awal) VALUES (?,?)", ('Modal Pemilik', 0))
    except Exception as e:
        print(f"Error insert initial balances: {e}")

    # ─── PRODUK / PERSEDIAAN BUNGA ANGGREK ───
    # Harga jual sesuai ketentuan pengguna
    default_inventory = [
        # (nama, stok_awal, stok_sekarang, harga_beli, harga_jual, satuan)
        ('Anggrek Bulan (Phalaenopsis)', 10, 10, 80000,  120000, 'pot'),
        ('Anggrek Dendrobium',           10, 10, 55000,   85000, 'pot'),
        ('Anggrek Vanda',                10, 10, 65000,  100000, 'pot'),
        ('Anggrek Grammatophyllum',      10, 10, 75000,  110000, 'pot'),
        ('Pupuk',                         5,  5, 120000, 120000, 'karung'),
        ('Pot',                          50, 50,   3000,   5000, 'buah'),
    ]

    try:
        cursor.executemany(
            "INSERT OR IGNORE INTO inventory (nama, stok_awal, stok_sekarang, harga_beli, harga_jual, satuan) VALUES (?,?,?,?,?,?)",
            default_inventory
        )
    except Exception as e:
        print(f"Error insert inventory: {e}")

    # ─── MENU / PRODUK DIJUAL ───
    default_menu = [
        ('Anggrek Bulan (Phalaenopsis)', 120000, 'Anggrek Bulan (Phalaenopsis)'),
        ('Anggrek Dendrobium',            85000, 'Anggrek Dendrobium'),
        ('Anggrek Vanda',                100000, 'Anggrek Vanda'),
        ('Anggrek Grammatophyllum',      110000, 'Anggrek Grammatophyllum'),
        ('Pupuk',                        120000, 'Pupuk'),
        ('Pot',                            5000, 'Pot'),
    ]

    try:
        cursor.executemany(
            "INSERT OR IGNORE INTO menu_items (nama, harga_jual, bahan) VALUES (?,?,?)",
            default_menu
        )
    except Exception as e:
        print(f"Error insert menu: {e}")

    conn.commit()


# ─────────────────────────────────────────────
# 3. UTILITAS
# ─────────────────────────────────────────────
def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


def get_db_connection():
    if 'db_conn' not in st.session_state or st.session_state.db_conn is None:
        try:
            conn = init_database()
            init_default_data(conn)
            st.session_state.db_conn = conn
        except Exception as e:
            print(f"DB connection error: {e}")
            try:
                if 'db_conn' in st.session_state and st.session_state.db_conn:
                    st.session_state.db_conn.close()
            except:
                pass
            conn = init_database()
            init_default_data(conn)
            st.session_state.db_conn = conn
    return st.session_state.db_conn


def reload_all_data():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        # Users
        if 'users' not in st.session_state:
            st.session_state.users = {}
        try:
            cursor.execute("SELECT * FROM users")
            users_data = cursor.fetchall()
            st.session_state.users = {
                row[1]: {'password': row[2], 'role': row[3]} for row in users_data
            }
        except:
            st.session_state.users = {}

        # Accounts
        if 'accounts' not in st.session_state:
            st.session_state.accounts = []
        try:
            cursor.execute("SELECT * FROM accounts ORDER BY kode")
            acc_data = cursor.fetchall()
            st.session_state.accounts = [
                {'kode': r[0], 'nama': r[1], 'tipe': r[2], 'saldo_normal': r[3], 'saldo': r[4]}
                for r in acc_data
            ]
        except:
            st.session_state.accounts = []

        # Inventory
        if 'inventory' not in st.session_state:
            st.session_state.inventory = []
        try:
            cursor.execute("SELECT * FROM inventory")
            inv_data = cursor.fetchall()
            st.session_state.inventory = [
                {'id': r[0], 'nama': r[1], 'stok_awal': r[2],
                 'stok_sekarang': r[3], 'harga_beli': r[4], 'harga_jual': r[5], 'satuan': r[6]}
                for r in inv_data
            ]
        except:
            st.session_state.inventory = []

        # Menu items
        if 'menu_items' not in st.session_state:
            st.session_state.menu_items = []
        try:
            cursor.execute("SELECT * FROM menu_items")
            menu_data = cursor.fetchall()
            st.session_state.menu_items = [
                {'id': r[0], 'nama': r[1], 'harga_jual': r[2], 'bahan': r[3]}
                for r in menu_data
            ]
        except:
            st.session_state.menu_items = []

        # Journals
        if 'journals' not in st.session_state:
            st.session_state.journals = []
        try:
            cursor.execute("SELECT * FROM journals ORDER BY tanggal, id")
            journals_data = cursor.fetchall()
            journals_list = []
            for j in journals_data:
                cursor.execute(
                    "SELECT akun_nama, debit, kredit FROM journal_entries WHERE journal_id=?", (j[0],)
                )
                entries_raw = cursor.fetchall()
                entries = [{'akun': e[0], 'debit': e[1], 'kredit': e[2]} for e in entries_raw]
                journals_list.append({
                    'id': j[0], 'tipe': j[1], 'tanggal': j[2],
                    'keterangan': j[3], 'ref': j[4], 'status': j[5],
                    'entries': entries
                })
            st.session_state.journals = journals_list
        except:
            st.session_state.journals = []

        # Initial balances
        if 'initial_balances' not in st.session_state:
            st.session_state.initial_balances = {}
        try:
            cursor.execute("SELECT * FROM initial_balances")
            ib_data = cursor.fetchall()
            st.session_state.initial_balances = {r[0]: r[1] for r in ib_data}
        except:
            st.session_state.initial_balances = {}

        # Adjustments placeholder
        if 'adjustments' not in st.session_state:
            st.session_state.adjustments = []

    except Exception as e:
        print(f"reload_all_data error: {e}")


def init_session_state():
    if 'user' not in st.session_state:
        st.session_state.user = None
    if 'page' not in st.session_state:
        st.session_state.page = 'Dashboard'
    if 'show_register' not in st.session_state:
        st.session_state.show_register = False
    get_db_connection()
    reload_all_data()


# ─────────────────────────────────────────────
# 4. SIMPAN TRANSAKSI
# ─────────────────────────────────────────────
def save_journal(tipe, tanggal, keterangan, entries, ref=None):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        if not ref:
            ref = f"{tipe[:3].upper()}-{str(tanggal).replace('-','')}"

        cursor.execute(
            "INSERT INTO journals (tipe, tanggal, keterangan, ref_text, status) VALUES (?,?,?,?,?)",
            (tipe, str(tanggal), keterangan, ref, 'Belum Diposting')
        )
        journal_id = cursor.lastrowid

        for entry in entries:
            cursor.execute(
                "INSERT INTO journal_entries (journal_id, akun_nama, debit, kredit) VALUES (?,?,?,?)",
                (journal_id, entry['akun'], entry.get('debit', 0), entry.get('kredit', 0))
            )
            update_account_balance(entry['akun'], entry.get('debit', 0), entry.get('kredit', 0))

        conn.commit()
        reload_all_data()
        return True
    except Exception as e:
        try:
            conn.rollback()
        except:
            pass
        print(f"save_journal error: {e}")
        return False


def update_account_balance(akun_nama, debit, kredit):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT saldo, saldo_normal FROM accounts WHERE nama=?", (akun_nama,))
        row = cursor.fetchone()
        if not row:
            return
        saldo_lama, saldo_normal = row
        if saldo_normal == 'Debit':
            new_balance = saldo_lama + debit - kredit
        else:
            new_balance = saldo_lama - debit + kredit
        cursor.execute("UPDATE accounts SET saldo=? WHERE nama=?", (new_balance, akun_nama))
        conn.commit()
    except Exception as e:
        print(f"update_account_balance error: {e}")


def update_inventory_sale(item_name, qty):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT stok_sekarang FROM inventory WHERE nama=?", (item_name,))
        row = cursor.fetchone()
        if row:
            new_stok = max(0, row[0] - qty)
            cursor.execute("UPDATE inventory SET stok_sekarang=? WHERE nama=?", (new_stok, item_name))
            conn.commit()
            reload_all_data()
    except Exception as e:
        print(f"update_inventory_sale error: {e}")


def update_inventory_purchase(item_name, qty):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT stok_sekarang FROM inventory WHERE nama=?", (item_name,))
        row = cursor.fetchone()
        if row:
            new_stok = row[0] + qty
            cursor.execute("UPDATE inventory SET stok_sekarang=? WHERE nama=?", (new_stok, item_name))
            conn.commit()
            reload_all_data()
    except Exception as e:
        print(f"update_inventory_purchase error: {e}")


def get_item_hpp(item_name):
    """Ambil harga beli (HPP) untuk satu unit item."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT harga_beli FROM inventory WHERE nama=?", (item_name,))
        row = cursor.fetchone()
        return row[0] if row else 0
    except:
        return 0


def delete_journal(journal_id):
    """Hapus jurnal dan kembalikan saldo."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT akun_nama, debit, kredit FROM journal_entries WHERE journal_id=?", (journal_id,))
        entries = cursor.fetchall()
        for entry in entries:
            # Balikkan efek saldo
            update_account_balance(entry[0], entry[2], entry[1])  # swap debit<->kredit
        cursor.execute("DELETE FROM journal_entries WHERE journal_id=?", (journal_id,))
        cursor.execute("DELETE FROM journals WHERE id=?", (journal_id,))
        conn.commit()
        reload_all_data()
        return True
    except Exception as e:
        print(f"delete_journal error: {e}")
        return False
