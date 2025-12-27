import sqlite3
import datetime
import os
import json

# --- SỬA ĐƯỜNG DẪN TUYỆT ĐỐI ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_FILE = os.path.join(BASE_DIR, "judge_data.db")
# -------------------------------

def init_db():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    # Bảng bài tập
    c.execute("""CREATE TABLE IF NOT EXISTS problems (
        id TEXT PRIMARY KEY,
        time_limit REAL,
        mode TEXT,
        checker_path TEXT,
        memory_limit REAL DEFAULT 256.0
    )""")
    # Bảng bài nộp
    c.execute("""CREATE TABLE IF NOT EXISTS submissions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        prob_id TEXT,
        file_path TEXT,
        status TEXT,
        score REAL,
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
        feedback TEXT
    )""")
    # Bảng chi tiết test
    c.execute("""CREATE TABLE IF NOT EXISTS submission_details (
        submission_id INTEGER,
        test_name TEXT,
        status TEXT,
        time_used REAL,
        feedback TEXT,
        memory_used REAL,
        score_fraction REAL DEFAULT 0.0,
        weight REAL DEFAULT 1.0,
        FOREIGN KEY(submission_id) REFERENCES submissions(id)
    )""")
    conn.commit()
    conn.close()

# --- CÁC HÀM CÒN LẠI GIỮ NGUYÊN ---
# (Chỉ cần đảm bảo tất cả các hàm connect đều dùng biến DB_FILE đã sửa ở trên)

def add_submission(prob_id, file_path, status="Queued"):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("""
        INSERT INTO submissions (prob_id, file_path, status, score, feedback, timestamp)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (prob_id, file_path, status, 0.0, "", datetime.datetime.now()))
    new_id = c.lastrowid
    conn.commit()
    conn.close()
    return new_id

def update_submission_status(sub_id, status, score=0.0):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("UPDATE submissions SET status=?, score=? WHERE id=?", (status, score, sub_id))
    conn.commit()
    conn.close()

def add_problem(pid, tl, mode, checker, ml):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT id FROM problems WHERE id=?", (pid,))
    if c.fetchone():
        c.execute("UPDATE problems SET time_limit=?, mode=?, checker_path=?, memory_limit=? WHERE id=?", (tl, mode, checker, ml, pid))
    else:
        c.execute("INSERT INTO problems VALUES (?, ?, ?, ?, ?)", (pid, tl, mode, checker, ml))
    conn.commit()
    conn.close()

def get_all_problems():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT id FROM problems")
    rows = [r[0] for r in c.fetchall()]
    conn.close()
    return rows

def get_all_problems_full():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT * FROM problems")
    rows = c.fetchall()
    conn.close()
    return rows

def get_problem_info(pid):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT * FROM problems WHERE id=?", (pid,))
    row = c.fetchone()
    conn.close()
    return row

def delete_problem(pid):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("DELETE FROM problems WHERE id=?", (pid,))
    c.execute("DELETE FROM submissions WHERE prob_id=?", (pid,))
    c.execute("DELETE FROM submission_details WHERE submission_id IN (SELECT id FROM submissions WHERE prob_id=?)", (pid,))
    conn.commit()
    conn.close()

def update_submission(sub_id, status, score, feedback):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("UPDATE submissions SET status=?, score=?, feedback=? WHERE id=?", (status, score, feedback, sub_id))
    conn.commit()
    conn.close()

def save_test_details(sub_id, details_list):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("DELETE FROM submission_details WHERE submission_id=?", (sub_id,))
    for d in details_list:
        c.execute("""
            INSERT INTO submission_details 
            (submission_id, test_name, status, time_used, feedback, memory_used, score_fraction, weight)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (sub_id, d['name'], d['status'], d['time'], d['feedback'], d.get('memory', 0.0), d.get('score_fraction', 0.0), d.get('weight', 1.0)))
    conn.commit()
    conn.close()

def get_history(limit=50):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT id, timestamp, prob_id, status, score, file_path FROM submissions ORDER BY id DESC LIMIT ?", (limit,))
    rows = c.fetchall()
    conn.close()
    return rows

def get_submission_by_id(sub_id):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT * FROM submissions WHERE id=?", (sub_id,))
    row = c.fetchone()
    conn.close()
    return row

def get_submission_details(sub_id):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT test_name, status, time_used, feedback, memory_used FROM submission_details WHERE submission_id=? ORDER BY test_name", (sub_id,))
    rows = c.fetchall()
    conn.close()
    return rows

def get_submissions_by_prob_id(prob_id):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT id, file_path, status, score FROM submissions WHERE prob_id=?", (prob_id,))
    rows = c.fetchall()
    conn.close()
    return rows

def get_problem_config(prob_id):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT * FROM problems WHERE id=?", (prob_id,))
    row = c.fetchone()
    conn.close()
    if not row: return None
    return {
        "id": row[0],
        "time_limit": row[1],
        "mode": row[2],
        "checker_path": row[3],
        "memory_limit": row[4] if len(row) > 4 else 256.0
    }

def upsert_problem(config):
    add_problem(
        config['id'], 
        config['time_limit'], 
        config['mode'], 
        config['checker_path'], 
        config['memory_limit']
    )

def get_all_languages():
    return [
        ("C++", ".cpp", "g++ -O2 -std=c++17 {src} -o {exe}", "{exe}"),
        ("Python", ".py", "", "python {src}"),
        ("Pascal", ".pas", "fpc {src}", "{exe}")
    ]

def get_language_config(name):
    langs = get_all_languages()
    for l in langs:
        if l[0] == name: return (l[1], l[2], l[3])
    return None

init_db()