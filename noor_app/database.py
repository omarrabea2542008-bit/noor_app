import sqlite3
from datetime import datetime

conn = sqlite3.connect("noor.db")
c = conn.cursor()

# جدول آخر قراءة
c.execute("""
CREATE TABLE IF NOT EXISTS last_read (
    surah TEXT,
    ayah INTEGER,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
)
""")

# جدول التسبيح اليومي
c.execute("""
CREATE TABLE IF NOT EXISTS tasbih (
    date DATE,
    count INTEGER,
    PRIMARY KEY(date)
)
""")

# جدول الأذكار المقروءة
c.execute("""
CREATE TABLE IF NOT EXISTS adhkar_read (
    adhkar_id INTEGER,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
)
""")

# جدول الأدعية المحفوظة
c.execute("""
CREATE TABLE IF NOT EXISTS saved_dua (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    dua_text TEXT,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
)
""")

# جدول الإحصائيات
c.execute("""
CREATE TABLE IF NOT EXISTS statistics (
    date DATE,
    ayahs_read INTEGER,
    adhkar_count INTEGER,
    khatma_count INTEGER,
    PRIMARY KEY(date)
)
""")

# جدول الإعدادات
c.execute("""
CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT
)
""")

conn.commit()

def save_last_read(surah, ayah):
    c.execute("DELETE FROM last_read")
    c.execute("INSERT INTO last_read (surah, ayah) VALUES (?, ?)", (surah, ayah))
    conn.commit()

def get_last_read():
    c.execute("SELECT surah, ayah FROM last_read LIMIT 1")
    result = c.fetchone()
    return result if result else ("الفاتحة", 1)

def add_tasbih(count=1):
    today = datetime.now().strftime("%Y-%m-%d")
    c.execute("SELECT count FROM tasbih WHERE date = ?", (today,))
    row = c.fetchone()
    
    if row:
        new_count = row[0] + count
        c.execute("UPDATE tasbih SET count = ? WHERE date = ?", (new_count, today))
    else:
        c.execute("INSERT INTO tasbih (date, count) VALUES (?, ?)", (today, count))
    conn.commit()
    return get_tasbih_count()

def get_tasbih_count():
    today = datetime.now().strftime("%Y-%m-%d")
    c.execute("SELECT count FROM tasbih WHERE date = ?", (today,))
    row = c.fetchone()
    return row[0] if row else 0

def update_settings(key, value):
    c.execute("SELECT value FROM settings WHERE key = ?", (key,))
    if c.fetchone():
        c.execute("UPDATE settings SET value = ? WHERE key = ?", (value, key))
    else:
        c.execute("INSERT INTO settings (key, value) VALUES (?, ?)", (key, value))
    conn.commit()

def get_setting(key, default=""):
    c.execute("SELECT value FROM settings WHERE key = ?", (key,))
    row = c.fetchone()
    return row[0] if row else default

def get_statistics():
    today = datetime.now().strftime("%Y-%m-%d")
    c.execute("SELECT * FROM statistics WHERE date = ?", (today,))
    return c.fetchone()