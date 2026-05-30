from flask import Flask, render_template, request, jsonify, send_file
import sqlite3
from datetime import datetime
import qrcode
import io
import csv

app = Flask(__name__)
DB_NAME = "attendance.db"


# ------------------ DB INIT ------------------
def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()

    c.execute("""
    CREATE TABLE IF NOT EXISTS classes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        class_id TEXT UNIQUE,
        class_name TEXT
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS attendance (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        class_id TEXT,
        student_name TEXT,
        device_id TEXT,
        timestamp TEXT,
        UNIQUE(class_id, device_id)
    )
    """)

    conn.commit()
    conn.close()

init_db()


# ------------------ HOME -> DASHBOARD ------------------
@app.route("/")
def dashboard():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT * FROM classes")
    classes = c.fetchall()
    conn.close()

    return render_template("dashboard.html", classes=classes)


# ------------------ CREATE CLASS ------------------
@app.route("/create_class", methods=["POST"])
def create_class():
    data = request.form
    class_id = data["class_id"]
    class_name = data["class_name"]

    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()

    try:
        c.execute("INSERT INTO classes (class_id, class_name) VALUES (?, ?)",
                  (class_id, class_name))
        conn.commit()
    except:
        pass

    conn.close()
    return jsonify({"status": "success"})


# ------------------ CLASS PAGE (LECTURER VIEW) ------------------
@app.route("/class/<class_id>")
def class_page(class_id):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()

    c.execute("SELECT student_name, timestamp FROM attendance WHERE class_id=?",
              (class_id,))
    records = c.fetchall()

    c.execute("SELECT class_name FROM classes WHERE class_id=?",
              (class_id,))
    class_name = c.fetchone()

    conn.close()

    return render_template("class_detail.html",
                           class_id=class_id,
                           class_name=class_name[0] if class_name else class_id,
                           records=records)


# ------------------ STUDENT PAGE ------------------
@app.route("/student/<class_id>")
def student_page(class_id):
    return render_template("student.html", class_id=class_id)


# ------------------ MARK ATTENDANCE ------------------
@app.route("/mark_attendance", methods=["POST"])
def mark_attendance():
    data = request.json

    class_id = data["class_id"]
    student_name = data["student_name"]
    device_id = data["device_id"]

    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()

    try:
        c.execute("""
            INSERT INTO attendance (class_id, student_name, device_id, timestamp)
            VALUES (?, ?, ?, ?)
        """, (class_id, student_name, device_id,
              datetime.now().strftime("%Y-%m-%d %H:%M:%S")))

        conn.commit()
        return jsonify({"status": "success", "message": "Attendance marked"})

    except:
        return jsonify({"status": "failed", "message": "Already marked"})

    finally:
        conn.close()


# ------------------ QR CODE GENERATOR ------------------
@app.route("/qr/<class_id>")
def generate_qr(class_id):
    url = request.host_url + f"student/{class_id}"

    img = qrcode.make(url)

    buf = io.BytesIO()
    img.save(buf)
    buf.seek(0)

    return send_file(buf, mimetype='image/png')


# ------------------ EXPORT CSV ------------------
@app.route("/export/<class_id>")
def export_csv(class_id):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()

    c.execute("SELECT student_name, timestamp FROM attendance WHERE class_id=?",
              (class_id,))
    data = c.fetchall()
    conn.close()

    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow(["Student Name", "Timestamp"])
    writer.writerows(data)

    output.seek(0)

    return send_file(
        io.BytesIO(output.getvalue().encode()),
        mimetype="text/csv",
        as_attachment=True,
        download_name=f"{class_id}_attendance.csv"
    )


# ------------------ RUN ------------------
if __name__ == "__main__":
    
    import os
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)