from __future__ import annotations

import csv
import json
import os
import sqlite3
from datetime import datetime
from contextlib import contextmanager
from io import StringIO
from pathlib import Path

from flask import (
    Flask,
    Response,
    abort,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)

BASE_DIR = Path(__file__).resolve().parent
INSTANCE_DIR = BASE_DIR / "instance"
DATABASE = INSTANCE_DIR / "students.db"
JSON_DATA = BASE_DIR / "students.json"

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "local-development-key-change-before-deployment")
app.config["DATABASE"] = str(DATABASE)


def get_db() -> sqlite3.Connection:
    """Open a SQLite connection for the current request or operation."""
    connection = sqlite3.connect(app.config["DATABASE"])
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


@contextmanager
def db_session():
    """Commit successful operations, roll back failures, and always close."""
    connection = get_db()
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def init_db() -> None:
    """Create tables, safely upgrade older databases, and import students.json once."""
    INSTANCE_DIR.mkdir(parents=True, exist_ok=True)
    with db_session() as db:
        db.execute(
            """
            CREATE TABLE IF NOT EXISTS students (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                roll_number TEXT NOT NULL COLLATE NOCASE UNIQUE,
                name TEXT NOT NULL,
                age INTEGER NOT NULL CHECK(age BETWEEN 1 AND 100),
                course TEXT NOT NULL,
                subject TEXT NOT NULL DEFAULT 'Kiritilmagan',
                semester INTEGER NOT NULL CHECK(semester BETWEEN 1 AND 12),
                marks REAL NOT NULL CHECK(marks BETWEEN 0 AND 100),
                oraliq REAL NOT NULL DEFAULT 0 CHECK(oraliq BETWEEN 0 AND 30),
                joriy REAL NOT NULL DEFAULT 0 CHECK(joriy BETWEEN 0 AND 30),
                yakuniy REAL NOT NULL DEFAULT 0 CHECK(yakuniy BETWEEN 0 AND 40),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )

        # Avvalgi versiyalardagi bazalarni ma'lumotlarni o'chirmasdan yangilash.
        columns = {row[1] for row in db.execute("PRAGMA table_info(students)").fetchall()}
        if "subject" not in columns:
            db.execute("ALTER TABLE students ADD COLUMN subject TEXT NOT NULL DEFAULT 'Kiritilmagan'")
            columns.add("subject")

        score_columns = {"oraliq", "joriy", "yakuniy"}
        missing_score_columns = score_columns - columns
        for column, maximum in (("oraliq", 30), ("joriy", 30), ("yakuniy", 40)):
            if column in missing_score_columns:
                db.execute(
                    f"ALTER TABLE students ADD COLUMN {column} REAL NOT NULL DEFAULT 0"
                )

        # Eski bazada faqat bitta 0-100 ball bo'lgan bo'lsa, jami ballni
        # saqlash uchun uni 30/30/40 ulushlarda taqsimlaymiz.
        if missing_score_columns == score_columns:
            db.execute("""
                UPDATE students
                SET oraliq = ROUND(marks * 0.30, 2),
                    joriy = ROUND(marks * 0.30, 2),
                    yakuniy = ROUND(marks * 0.40, 2)
            """)

        count = db.execute("SELECT COUNT(*) FROM students").fetchone()[0]
        if count == 0 and JSON_DATA.exists():
            try:
                legacy_records = json.loads(JSON_DATA.read_text(encoding="utf-8"))
                if isinstance(legacy_records, list):
                    for record in legacy_records:
                        if not isinstance(record, dict):
                            continue
                        roll = str(record.get("roll_number", "")).strip()
                        name = str(record.get("name", "")).strip()
                        course = str(record.get("course", "")).strip()
                        subject = str(record.get("subject", record.get("fan", "Kiritilmagan"))).strip() or "Kiritilmagan"
                        if not roll or not name or not course:
                            continue
                        try:
                            age = int(record.get("age", 0))
                            semester = int(record.get("semester", 0))
                            old_marks = float(record.get("marks", 0))
                            if all(key in record for key in ("oraliq", "joriy", "yakuniy")):
                                oraliq = float(record["oraliq"])
                                joriy = float(record["joriy"])
                                yakuniy = float(record["yakuniy"])
                            else:
                                # Eski 100 ballik natijani yangi 30/30/40 tizimiga mos taqsimlash.
                                oraliq = round(old_marks * 0.30, 2)
                                joriy = round(old_marks * 0.30, 2)
                                yakuniy = round(old_marks * 0.40, 2)
                            total_marks = round(oraliq + joriy + yakuniy, 2)
                        except (TypeError, ValueError):
                            continue
                        if (1 <= age <= 100 and 1 <= semester <= 12
                                and 0 <= oraliq <= 30 and 0 <= joriy <= 30
                                and 0 <= yakuniy <= 40):
                            db.execute(
                                """INSERT OR IGNORE INTO students
                                   (roll_number, name, age, course, subject, semester,
                                    marks, oraliq, joriy, yakuniy)
                                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                                (roll, name, age, course, subject, semester,
                                 total_marks, oraliq, joriy, yakuniy),
                            )
            except (OSError, json.JSONDecodeError):
                app.logger.exception("students.json faylini import qilishda xato")


def parse_student_form(form) -> tuple[dict | None, dict]:
    """Validate student details and the three weighted assessment scores."""
    values = {
        "roll_number": form.get("roll_number", "").strip(),
        "name": form.get("name", "").strip(),
        "age": form.get("age", "").strip(),
        "course": form.get("course", "").strip(),
        "subject": form.get("subject", "").strip(),
        "semester": form.get("semester", "").strip(),
        "oraliq": form.get("oraliq", "0").strip().replace(",", "."),
        "joriy": form.get("joriy", "0").strip().replace(",", "."),
        "yakuniy": form.get("yakuniy", "0").strip().replace(",", "."),
    }
    errors: dict[str, str] = {}

    if not values["roll_number"]:
        errors["roll_number"] = "Talaba ID raqamini kiriting."
    elif len(values["roll_number"]) > 30:
        errors["roll_number"] = "ID 30 belgidan oshmasin."

    if not values["name"]:
        errors["name"] = "Talabaning F.I.Sh. maydoni bo‘sh bo‘lmasin."
    elif len(values["name"]) > 100:
        errors["name"] = "F.I.Sh. 100 belgidan oshmasin."

    if not values["course"]:
        errors["course"] = "Yo‘nalish yoki kursni kiriting."
    elif len(values["course"]) > 100:
        errors["course"] = "Yo‘nalish nomi 100 belgidan oshmasin."

    if not values["subject"]:
        errors["subject"] = "Fan nomini kiriting."
    elif len(values["subject"]) > 100:
        errors["subject"] = "Fan nomi 100 belgidan oshmasin."

    try:
        age = int(values["age"])
        if not 1 <= age <= 100:
            raise ValueError
    except ValueError:
        errors["age"] = "Yosh 1 dan 100 gacha butun son bo‘lishi kerak."
        age = 0

    try:
        semester = int(values["semester"])
        if not 1 <= semester <= 12:
            raise ValueError
    except ValueError:
        errors["semester"] = "Kurs/semestr 1 dan 12 gacha bo‘lishi kerak."
        semester = 0

    score_values = {}
    score_limits = {"oraliq": 30, "joriy": 30, "yakuniy": 40}
    score_labels = {"oraliq": "Oraliq nazorat", "joriy": "Joriy nazorat", "yakuniy": "Yakuniy nazorat"}
    for key, maximum in score_limits.items():
        try:
            score = float(values[key])
            if not 0 <= score <= maximum:
                raise ValueError
            score_values[key] = round(score, 2)
        except ValueError:
            errors[key] = f"{score_labels[key]} bali 0 dan {maximum} gacha bo‘lishi kerak."
            score_values[key] = 0.0

    if errors:
        return None, errors

    total_marks = round(sum(score_values.values()), 2)
    clean = {
        "roll_number": values["roll_number"],
        "name": values["name"],
        "age": age,
        "course": values["course"],
        "subject": values["subject"],
        "semester": semester,
        "oraliq": score_values["oraliq"],
        "joriy": score_values["joriy"],
        "yakuniy": score_values["yakuniy"],
        "marks": total_marks,
    }
    return clean, {}


def get_student_or_404(student_id: int) -> sqlite3.Row:
    with db_session() as db:
        student = db.execute("SELECT * FROM students WHERE id = ?", (student_id,)).fetchone()
    if student is None:
        abort(404)
    return student


@app.context_processor
def inject_template_globals():
    return {"now_year": datetime.now().year}


@app.template_filter("date_uz")
def date_uz(value: str | None) -> str:
    if not value:
        return "—"
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        months = ["yanvar", "fevral", "mart", "aprel", "may", "iyun", "iyul", "avgust", "sentabr", "oktabr", "noyabr", "dekabr"]
        return f"{parsed.day}-{months[parsed.month - 1]} {parsed.year}"
    except (ValueError, AttributeError):
        return value


@app.template_filter("grade_label")
def grade_label(total: float) -> str:
    """Convert the 100-point total to a simple 5-point result label."""
    score = float(total or 0)
    if score >= 86:
        return "A’lo (5)"
    if score >= 71:
        return "Yaxshi (4)"
    if score >= 55:
        return "Qoniqarli (3)"
    return "Qoniqarsiz (2)"


@app.template_filter("grade_class")
def grade_class(total: float) -> str:
    score = float(total or 0)
    if score >= 86:
        return "mark-high"
    if score >= 55:
        return "mark-mid"
    return "mark-low"


@app.route("/")
def index():
    query = request.args.get("q", "").strip()
    with db_session() as db:
        if query:
            pattern = f"%{query}%"
            students = db.execute(
                """SELECT * FROM students
                   WHERE roll_number LIKE ? OR name LIKE ? OR course LIKE ? OR subject LIKE ?
                   ORDER BY id DESC""",
                (pattern, pattern, pattern, pattern),
            ).fetchall()
        else:
            students = db.execute("SELECT * FROM students ORDER BY id DESC").fetchall()
        stats = db.execute(
            """SELECT COUNT(*) AS total,
                      ROUND(AVG(marks), 1) AS average_marks,
                      COUNT(DISTINCT course) AS courses,
                      SUM(CASE WHEN marks >= 55 THEN 1 ELSE 0 END) AS passed
               FROM students"""
        ).fetchone()
    return render_template("index.html", students=students, stats=stats, query=query)


@app.route("/talabalar/yangi", methods=["GET", "POST"])
def add_student():
    if request.method == "POST":
        student, errors = parse_student_form(request.form)
        if errors:
            for message in errors.values():
                flash(message, "error")
            return render_template("student_form.html", student=request.form, page_title="Talaba qo‘shish", errors=errors), 400
        try:
            with db_session() as db:
                db.execute(
                    """INSERT INTO students
                       (roll_number, name, age, course, subject, semester,
                        marks, oraliq, joriy, yakuniy)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (student["roll_number"], student["name"], student["age"],
                     student["course"], student["subject"], student["semester"],
                     student["marks"], student["oraliq"], student["joriy"], student["yakuniy"]),
                )
        except sqlite3.IntegrityError:
            errors = {"roll_number": "Bu ID raqami bilan talaba avval ro‘yxatdan o‘tgan."}
            flash(errors["roll_number"], "error")
            return render_template("student_form.html", student=request.form, page_title="Talaba qo‘shish", errors=errors), 400
        flash(f"{student['name']} ro‘yxatga muvaffaqiyatli qo‘shildi.", "success")
        return redirect(url_for("index"))
    return render_template("student_form.html", student={}, page_title="Yangi talaba qo‘shish", errors={})


@app.route("/talabalar/<int:student_id>")
def student_detail(student_id: int):
    student = get_student_or_404(student_id)
    return render_template("student_detail.html", student=student)


@app.route("/talabalar/<int:student_id>/tahrirlash", methods=["GET", "POST"])
def edit_student(student_id: int):
    existing = get_student_or_404(student_id)
    if request.method == "POST":
        student, errors = parse_student_form(request.form)
        if errors:
            for message in errors.values():
                flash(message, "error")
            return render_template("student_form.html", student=request.form, page_title="Talaba ma’lumotlarini tahrirlash", errors=errors, edit_id=student_id), 400
        try:
            with db_session() as db:
                db.execute(
                    """UPDATE students
                       SET roll_number=?, name=?, age=?, course=?, subject=?, semester=?,
                           marks=?, oraliq=?, joriy=?, yakuniy=?
                       WHERE id=?""",
                    (student["roll_number"], student["name"], student["age"],
                     student["course"], student["subject"], student["semester"],
                     student["marks"], student["oraliq"], student["joriy"],
                     student["yakuniy"], student_id),
                )
        except sqlite3.IntegrityError:
            errors = {"roll_number": "Bu ID raqami boshqa talabaga biriktirilgan."}
            flash(errors["roll_number"], "error")
            return render_template("student_form.html", student=request.form, page_title="Talaba ma’lumotlarini tahrirlash", errors=errors, edit_id=student_id), 400
        flash("Talaba ma’lumotlari yangilandi.", "success")
        return redirect(url_for("student_detail", student_id=student_id))
    return render_template("student_form.html", student=existing, page_title="Talaba ma’lumotlarini tahrirlash", errors={}, edit_id=student_id)


@app.route("/talabalar/<int:student_id>/ochirish", methods=["POST"])
def delete_student(student_id: int):
    student = get_student_or_404(student_id)
    with db_session() as db:
        db.execute("DELETE FROM students WHERE id = ?", (student_id,))
    flash(f"{student['name']} ro‘yxatdan o‘chirildi.", "success")
    return redirect(url_for("index"))


@app.route("/eksport/csv")
def export_csv():
    with db_session() as db:
        students = db.execute("SELECT * FROM students ORDER BY name COLLATE NOCASE").fetchall()
    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(["Talaba ID", "F.I.Sh.", "Yosh", "Yo'nalish", "Fan", "Semestr",
                     "Oraliq (30)", "Joriy (30)", "Yakuniy (40)", "Jami (100)", "Baho"])
    for student in students:
        writer.writerow([student["roll_number"], student["name"], student["age"],
                         student["course"], student["subject"], student["semester"],
                         student["oraliq"], student["joriy"], student["yakuniy"],
                         student["marks"], grade_label(student["marks"])])
    # UTF-8 BOM Excel'da o'zbek harflarini to'g'ri ko'rsatishga yordam beradi.
    content = "\ufeff" + output.getvalue()
    return Response(
        content,
        mimetype="text/csv; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=talabalar_royxati.csv"},
    )


@app.errorhandler(404)
def not_found(_error):
    return render_template("404.html"), 404


init_db()

if __name__ == "__main__":
    app.run(debug=True)
