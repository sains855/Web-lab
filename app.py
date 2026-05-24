"""
====================================================================
  Aplikasi Manajemen Tugas Mahasiswa - Flask Prototype
  PERINGATAN: Aplikasi ini mengandung celah keamanan yang DISENGAJA
  untuk keperluan edukasi penetration testing.
  JANGAN gunakan di lingkungan produksi!
====================================================================
"""

from flask import (
    Flask, render_template, request, redirect,
    url_for, session, flash, send_from_directory, jsonify
)
import os
import sqlite3
from datetime import datetime
from functools import wraps

app = Flask(__name__)
app.secret_key = "supersecretkey123"  # [INTENTIONAL] Weak secret key

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads", "submissions")
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
# [VULN #2] TIDAK ada pembatasan ekstensi file
# app.config["ALLOWED_EXTENSIONS"] = {"pdf", "docx", "txt"}  # <-- Baris ini sengaja dinonaktifkan


# ─────────────────────────────────────────────
#  Database Setup
# ─────────────────────────────────────────────

DB_PATH = os.path.join(BASE_DIR, "database.db")

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    c = conn.cursor()

    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('dosen','mahasiswa')),
            full_name TEXT NOT NULL
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS assignments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            deadline TEXT NOT NULL,
            dosen_id INTEGER NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY(dosen_id) REFERENCES users(id)
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS submissions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            assignment_id INTEGER NOT NULL,
            mahasiswa_id INTEGER NOT NULL,
            filename TEXT NOT NULL,
            original_filename TEXT NOT NULL,
            submitted_at TEXT NOT NULL,
            grade TEXT DEFAULT NULL,
            feedback TEXT DEFAULT NULL,
            FOREIGN KEY(assignment_id) REFERENCES assignments(id),
            FOREIGN KEY(mahasiswa_id) REFERENCES users(id)
        )
    """)

    # Seed data awal
    c.execute("SELECT COUNT(*) FROM users")
    if c.fetchone()[0] == 0:
        seed_users = [
            ("dosen1",  "dosen123",    "dosen",     "Dr. Budi Santoso"),
            ("dosen2",  "dosen456",    "dosen",     "Prof. Sari Dewi"),
            ("mhs001",  "mahasiswa123","mahasiswa",  "Andi Pratama"),
            ("mhs002",  "mahasiswa456","mahasiswa",  "Bella Kurnia"),
            ("mhs003",  "mahasiswa789","mahasiswa",  "Candra Wijaya"),
        ]
        c.executemany(
            "INSERT INTO users (username, password, role, full_name) VALUES (?,?,?,?)",
            seed_users
        )

        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        seed_assignments = [
            ("Tugas 1: Analisis Algoritma",
             "Buatlah analisis kompleksitas waktu dan ruang dari algoritma Bubble Sort, Quick Sort, dan Merge Sort. Sertakan perbandingan dan grafik.",
             "2025-07-01", 1, now),
            ("Tugas 2: Pemrograman Web",
             "Buat halaman web sederhana menggunakan HTML, CSS, dan JavaScript yang menampilkan daftar mahasiswa dengan fitur pencarian.",
             "2025-07-15", 1, now),
            ("Tugas 3: Basis Data",
             "Rancang skema database untuk sistem perpustakaan. Sertakan ERD, DDL, dan minimal 5 query DML beserta penjelasannya.",
             "2025-07-20", 2, now),
        ]
        c.executemany(
            "INSERT INTO assignments (title, description, deadline, dosen_id, created_at) VALUES (?,?,?,?,?)",
            seed_assignments
        )

    conn.commit()
    conn.close()


# ─────────────────────────────────────────────
#  Auth Decorators
# ─────────────────────────────────────────────

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            flash("Silakan login terlebih dahulu.", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated

def dosen_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if session.get("role") != "dosen":
            flash("Akses ditolak. Halaman ini hanya untuk Dosen.", "danger")
            return redirect(url_for("dashboard"))
        return f(*args, **kwargs)
    return decorated

def mahasiswa_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if session.get("role") != "mahasiswa":
            flash("Akses ditolak. Halaman ini hanya untuk Mahasiswa.", "danger")
            return redirect(url_for("dashboard"))
        return f(*args, **kwargs)
    return decorated


# ─────────────────────────────────────────────
#  Routes: Auth
# ─────────────────────────────────────────────

@app.route("/")
def index():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()

        conn = get_db()
        user = conn.execute(
            "SELECT * FROM users WHERE username=? AND password=?",
            (username, password)
        ).fetchone()
        conn.close()

        if user:
            session["user_id"]   = user["id"]
            session["username"]  = user["username"]
            session["role"]      = user["role"]
            session["full_name"] = user["full_name"]
            flash(f"Selamat datang, {user['full_name']}!", "success")
            return redirect(url_for("dashboard"))
        else:
            flash("Username atau password salah.", "danger")

    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    flash("Anda telah logout.", "info")
    return redirect(url_for("login"))


# ─────────────────────────────────────────────
#  Routes: Dashboard
# ─────────────────────────────────────────────

@app.route("/dashboard")
@login_required
def dashboard():
    if session["role"] == "dosen":
        return redirect(url_for("dosen_dashboard"))
    return redirect(url_for("mahasiswa_dashboard"))


# ─────────────────────────────────────────────
#  Routes: Dosen
# ─────────────────────────────────────────────

@app.route("/dosen/dashboard")
@login_required
@dosen_required
def dosen_dashboard():
    conn = get_db()
    assignments = conn.execute(
        "SELECT * FROM assignments WHERE dosen_id=? ORDER BY created_at DESC",
        (session["user_id"],)
    ).fetchall()

    stats = conn.execute("""
        SELECT COUNT(*) as total FROM submissions s
        JOIN assignments a ON s.assignment_id = a.id
        WHERE a.dosen_id = ?
    """, (session["user_id"],)).fetchone()

    graded = conn.execute("""
        SELECT COUNT(*) as total FROM submissions s
        JOIN assignments a ON s.assignment_id = a.id
        WHERE a.dosen_id = ? AND s.grade IS NOT NULL
    """, (session["user_id"],)).fetchone()

    conn.close()
    return render_template("dosen_dashboard.html",
                           assignments=assignments,
                           total_submissions=stats["total"],
                           graded_submissions=graded["total"])

@app.route("/dosen/assignment/new", methods=["GET", "POST"])
@login_required
@dosen_required
def new_assignment():
    if request.method == "POST":
        title       = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        deadline    = request.form.get("deadline", "").strip()

        if not all([title, description, deadline]):
            flash("Semua field harus diisi.", "danger")
            return render_template("new_assignment.html")

        conn = get_db()
        conn.execute(
            "INSERT INTO assignments (title, description, deadline, dosen_id, created_at) VALUES (?,?,?,?,?)",
            (title, description, deadline, session["user_id"],
             datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        )
        conn.commit()
        conn.close()
        flash("Tugas berhasil dibuat!", "success")
        return redirect(url_for("dosen_dashboard"))

    return render_template("new_assignment.html")

@app.route("/dosen/submissions/<int:assignment_id>")
@login_required
@dosen_required
def view_submissions(assignment_id):
    conn = get_db()
    assignment = conn.execute(
        "SELECT * FROM assignments WHERE id=? AND dosen_id=?",
        (assignment_id, session["user_id"])
    ).fetchone()

    if not assignment:
        conn.close()
        flash("Tugas tidak ditemukan atau akses ditolak.", "danger")
        return redirect(url_for("dosen_dashboard"))

    submissions = conn.execute("""
        SELECT s.*, u.full_name, u.username
        FROM submissions s
        JOIN users u ON s.mahasiswa_id = u.id
        WHERE s.assignment_id = ?
        ORDER BY s.submitted_at DESC
    """, (assignment_id,)).fetchall()
    conn.close()
    return render_template("view_submissions.html",
                           assignment=assignment,
                           submissions=submissions)

@app.route("/dosen/grade/<int:submission_id>", methods=["POST"])
@login_required
@dosen_required
def grade_submission(submission_id):
    grade    = request.form.get("grade", "").strip()
    feedback = request.form.get("feedback", "").strip()

    conn = get_db()
    submission = conn.execute(
        """SELECT s.* FROM submissions s
           JOIN assignments a ON s.assignment_id = a.id
           WHERE s.id=? AND a.dosen_id=?""",
        (submission_id, session["user_id"])
    ).fetchone()

    if not submission:
        conn.close()
        flash("Kiriman tidak ditemukan.", "danger")
        return redirect(url_for("dosen_dashboard"))

    conn.execute(
        "UPDATE submissions SET grade=?, feedback=? WHERE id=?",
        (grade, feedback, submission_id)
    )
    conn.commit()
    assignment_id = submission["assignment_id"]
    conn.close()
    flash("Nilai berhasil disimpan!", "success")
    return redirect(url_for("view_submissions", assignment_id=assignment_id))


# ─────────────────────────────────────────────
#  Routes: Mahasiswa
# ─────────────────────────────────────────────

@app.route("/mahasiswa/dashboard")
@login_required
@mahasiswa_required
def mahasiswa_dashboard():
    conn = get_db()
    assignments = conn.execute(
        "SELECT a.*, u.full_name as dosen_name FROM assignments a JOIN users u ON a.dosen_id = u.id ORDER BY deadline ASC"
    ).fetchall()

    my_submissions = conn.execute(
        "SELECT * FROM submissions WHERE mahasiswa_id=?",
        (session["user_id"],)
    ).fetchall()
    submitted_ids = {s["assignment_id"] for s in my_submissions}

    conn.close()
    return render_template("mahasiswa_dashboard.html",
                           assignments=assignments,
                           submitted_ids=submitted_ids)

@app.route("/mahasiswa/submit/<int:assignment_id>", methods=["GET", "POST"])
@login_required
@mahasiswa_required
def submit_assignment(assignment_id):
    conn = get_db()
    assignment = conn.execute(
        "SELECT a.*, u.full_name as dosen_name FROM assignments a JOIN users u ON a.dosen_id=u.id WHERE a.id=?",
        (assignment_id,)
    ).fetchone()

    if not assignment:
        conn.close()
        flash("Tugas tidak ditemukan.", "danger")
        return redirect(url_for("mahasiswa_dashboard"))

    if request.method == "POST":
        if "file" not in request.files or request.files["file"].filename == "":
            flash("Pilih file untuk diunggah.", "danger")
            return render_template("submit_assignment.html", assignment=assignment)

        file = request.files["file"]
        original_filename = file.filename

        # ══════════════════════════════════════════════════════════
        # [VULN #2] UNRESTRICTED FILE UPLOAD
        # Tidak ada validasi ekstensi, MIME type, atau ukuran file.
        # Penyerang dapat mengunggah file .php, .py, .sh, dll.
        # Kode yang aman seharusnya memvalidasi ekstensi & MIME type.
        # ══════════════════════════════════════════════════════════
        saved_filename = f"sub_{session['user_id']}_{assignment_id}_{original_filename}"
        file_path = os.path.join(app.config["UPLOAD_FOLDER"], saved_filename)
        file.save(file_path)

        existing = conn.execute(
            "SELECT id FROM submissions WHERE assignment_id=? AND mahasiswa_id=?",
            (assignment_id, session["user_id"])
        ).fetchone()

        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        if existing:
            conn.execute(
                "UPDATE submissions SET filename=?, original_filename=?, submitted_at=?, grade=NULL, feedback=NULL WHERE id=?",
                (saved_filename, original_filename, now, existing["id"])
            )
        else:
            conn.execute(
                "INSERT INTO submissions (assignment_id, mahasiswa_id, filename, original_filename, submitted_at) VALUES (?,?,?,?,?)",
                (assignment_id, session["user_id"], saved_filename, original_filename, now)
            )
        conn.commit()
        conn.close()
        flash("Tugas berhasil dikirim!", "success")
        return redirect(url_for("mahasiswa_dashboard"))

    conn.close()
    return render_template("submit_assignment.html", assignment=assignment)


# ══════════════════════════════════════════════════════════════════
# [VULN #1] INSECURE DIRECT OBJECT REFERENCE (IDOR)
#
# Route ini mengambil data nilai berdasarkan submission_id dari URL.
# TIDAK ADA pemeriksaan apakah submission_id milik user yang login.
# Mahasiswa A dapat mengakses nilai Mahasiswa B hanya dengan
# mengganti angka di URL: /mahasiswa/grades/1 → /mahasiswa/grades/2
# ══════════════════════════════════════════════════════════════════
@app.route("/mahasiswa/grades/<int:submission_id>")
@login_required
@mahasiswa_required
def view_grade(submission_id):
    conn = get_db()
    # KODE RENTAN: Tidak memverifikasi mahasiswa_id == session["user_id"]
    submission = conn.execute("""
        SELECT s.*, a.title as assignment_title, a.description,
               u.full_name as mahasiswa_name
        FROM submissions s
        JOIN assignments a ON s.assignment_id = a.id
        JOIN users u ON s.mahasiswa_id = u.id
        WHERE s.id = ?
    """, (submission_id,)).fetchone()
    # KODE AMAN (seharusnya):
    # WHERE s.id = ? AND s.mahasiswa_id = ?  ← tambahkan parameter ini
    conn.close()

    if not submission:
        flash("Data tidak ditemukan.", "warning")
        return redirect(url_for("mahasiswa_dashboard"))

    return render_template("view_grade.html", submission=submission)

@app.route("/mahasiswa/my-grades")
@login_required
@mahasiswa_required
def my_grades():
    conn = get_db()
    submissions = conn.execute("""
        SELECT s.*, a.title as assignment_title, a.deadline
        FROM submissions s
        JOIN assignments a ON s.assignment_id = a.id
        WHERE s.mahasiswa_id = ?
        ORDER BY s.submitted_at DESC
    """, (session["user_id"],)).fetchall()
    conn.close()
    return render_template("my_grades.html", submissions=submissions)


# ─────────────────────────────────────────────
#  Route: File Download
# ─────────────────────────────────────────────

@app.route("/uploads/<path:filename>")
@login_required
def uploaded_file(filename):
    return send_from_directory(app.config["UPLOAD_FOLDER"], filename)


# ─────────────────────────────────────────────
#  Entry Point
# ─────────────────────────────────────────────

if __name__ == "__main__":
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    init_db()
    # [INTENTIONAL] Debug mode aktif — jangan dipakai di produksi
    app.run(debug=True, host="0.0.0.0", port=5000)
