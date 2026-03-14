from flask import Flask, render_template, request, redirect, url_for, session
import sqlite3
import os
from werkzeug.utils import secure_filename
from datetime import datetime
import smtplib
from email.message import EmailMessage

app = Flask(__name__)
app.secret_key = "complaint_secret_key"

DB_NAME = "apartment.db"
UPLOAD_FOLDER = "static/uploads"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

# ================= DB CONNECTION =================
def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

# ================= EMAIL FUNCTION =================
def send_email(to_email, subject, body):
    EMAIL_ADDRESS = "babuharini18@gmail.com"      
    EMAIL_PASSWORD = "frjp kzrc dtyx xsml"      

    msg = EmailMessage()
    msg["From"] = EMAIL_ADDRESS
    msg["To"] = to_email
    msg["Subject"] = subject
    msg.set_content(body)

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
        server.send_message(msg)

# ================= GET USER EMAIL =================
def get_user_email(user_id):
    conn = get_db()
    user = conn.execute(
        "SELECT email FROM users WHERE id=?",
        (user_id,)
    ).fetchone()
    conn.close()
    return user["email"]

# ================= ADD NOTIFICATION =================
def add_notification(user_id, message, ntype="info"):
    conn = get_db()
    conn.execute("""
        INSERT INTO notifications (user_id, message, type)
        VALUES (?, ?, ?)
    """, (user_id, message, ntype))
    conn.commit()
    conn.close()

# ================= HOME =================
@app.route("/")
def home():
    return redirect("/login")

# ================= LOGIN =================
@app.route("/login", methods=["GET", "POST"])
def login():
    error = None

    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        conn = get_db()
        user = conn.execute(
            "SELECT * FROM users WHERE email=?",
            (email,)
        ).fetchone()
        conn.close()

        if user is None:
            error = "Email not registered"

        elif user["password"] != password:
            error = "Invalid Password"

        else:
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]
            return redirect("/dashboard")

    return render_template("login.html", error=error)

# ================= REGISTER =================
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        conn = get_db()
        conn.execute("""
            INSERT INTO users (name, email, flat, phone, password)
            VALUES (?, ?, ?, ?, ?)
        """, (
            request.form["name"],
            request.form["email"],
            request.form["flat"],
            request.form["phone"],
            request.form["password"]
        ))
        conn.commit()
        conn.close()
        return redirect("/login")

    return render_template("register.html")

# ================= DASHBOARD =================
@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect("/login")

    conn = get_db()
    note = conn.execute(
        "SELECT message FROM notifications WHERE user_id=? ORDER BY id DESC LIMIT 1",
        (session["user_id"],)
    ).fetchone()
    conn.close()

    return render_template(
        "user_dashboard.html",
        flash_msg=note["message"] if note else None
    )


# ================= RAISE COMPLAINT =================
@app.route("/raise-complaint", methods=["GET","POST"])
def raise_complaint():
    if "user_id" not in session:
        return redirect("/login")

    if request.method == "POST":
        conn = get_db()
        cur = conn.cursor()

        cur.execute("""
            INSERT INTO complaints
            (category, description, status, technician, user_id, created_time)
            VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
        """, (
            request.form["category"],
            request.form["description"],
            "Pending",
            "Not Assigned",
            session["user_id"]
        ))

        cid = cur.lastrowid
        conn.commit()
        conn.close()

        return render_template(
            "complaint_success.html",
            complaint_id=f"CMP{cid+1000}"
        )

    return render_template("raise_complaint.html")

# ================= UPLOAD ISSUE PHOTO =================

@app.route("/upload-issue", methods=["GET", "POST"])
def upload_issue():
    if request.method == "POST":
        photo = request.files.get("photo")
        complaint_id = session.get("latest_complaint_id")

        if photo and complaint_id:
            os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
            filename = secure_filename(f"CMP{complaint_id}_{photo.filename}")
            photo.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))

        return redirect(url_for("dashboard"))

    return render_template("upload_issue.html")
# =================TRACK TECHNICIAN =================
@app.route("/track-technician/<int:cid>")
def track_technician(complaint_id):

    conn = get_db()
    complaint = conn.execute(
        "SELECT * FROM complaints WHERE id = ?",
        (complaint_id,)
    ).fetchone()

    if not complaint:
        return "Complaint not found"

    return render_template(
        "track_technician.html",
        c=complaint
    )



# -------- MY COMPLAINTS --------
@app.route("/my-complaints")
def my_complaints():
    if "user_id" not in session:
        return redirect("/login")

    conn = get_db()
    complaints = conn.execute(
        "SELECT * FROM complaints WHERE user_id=?",
        (session["user_id"],)
    ).fetchall()
    conn.close()

    return render_template("my_complaints.html", complaints=complaints)
#--------------------complaint details-----------------
@app.route("/complaint/<int:complaint_id>")
def complaint_details(complaint_id):
    conn = sqlite3.connect("apartment.db")
    cursor = conn.cursor()

    cursor.execute("""
    SELECT c.id, c.category, c.description, c.status,
           t.name, t.phone
    FROM complaints c
    LEFT JOIN technicians t ON c.technician = t.name
    WHERE c.id = ?
    """, (complaint_id,))

    complaint = cursor.fetchone()
    conn.close()

    return render_template("complaint_details.html", complaint=complaint)


# -------- NOTIFICATIONS --------
@app.route("/notifications")
def notifications():
    if "user_id" not in session:
        return redirect("/login")

    conn = get_db()
    notes = conn.execute("""
        SELECT * FROM notifications
        WHERE user_id=?
        ORDER BY id DESC
    """, (session["user_id"],)).fetchall()
    conn.close()

    return render_template("notifications.html", notifications=notes)

#------------------------PROFILE---------------------------

@app.route("/profile")
def profile():
    conn = get_db()
    user = conn.execute(
        "SELECT * FROM users WHERE id=?",
        (session["user_id"],)
    ).fetchone()
    conn.close()

    return render_template("profile.html", user=user)
@app.route("/edit-profile", methods=["GET","POST"])
def edit_profile():
    if request.method == "POST":
        conn = get_db()
        conn.execute("""
            UPDATE users
            SET name=?, email=?, flat=?, phone=?
            WHERE id=?
        """, (
            request.form["name"],
            request.form["email"],
            request.form["flat"],
            request.form["phone"],
            session["user_id"]
        ))
        conn.commit()
        conn.close()
        return redirect("/profile")

    conn = get_db()
    user = conn.execute(
        "SELECT * FROM users WHERE id=?",
        (session["user_id"],)
    ).fetchone()
    conn.close()

    return render_template("edit_profile.html", user=user)

# ================= ADMIN SIDE =================

@app.route("/admin", methods=["GET","POST"])
def admin_login():
    if request.method == "POST":
        if request.form["username"] == "admin" and request.form["password"] == "admin123":
            session["admin"] = True
            return redirect("/admin/dashboard")
    return render_template("admin_login.html")

@app.route("/admin/dashboard")
def admin_dashboard():
    return render_template("admin_dashboard.html")

@app.route("/admin/complaints")
def admin_complaints():
    conn = get_db()
    complaints = conn.execute("""
        SELECT c.*, u.name AS user_name, u.phone AS user_phone
        FROM complaints c
        JOIN users u ON c.user_id = u.id
        ORDER BY c.id DESC
    """).fetchall()
    conn.close()

    return render_template("admin_view_complaint.html", complaints=complaints)
# -------- DELETE COMPLAINT --------
@app.route("/admin/delete-complaint/<int:c_id>")
def admin_delete_complaint(c_id):

    conn = get_db()

    complaint = conn.execute(
        "SELECT user_id FROM complaints WHERE id=?",
        (c_id,)
    ).fetchone()

    if complaint:
        user_id = complaint["user_id"]

        conn.execute("DELETE FROM bills WHERE complaint_id=?", (c_id,))
        conn.execute("DELETE FROM notifications WHERE user_id=?", (user_id,))
        conn.execute("DELETE FROM complaints WHERE id=?", (c_id,))

        conn.commit()

    conn.close()
    return redirect("/admin/complaints")

# -------- ASSIGN TECHNICIAN --------
@app.route("/admin/assign-technician", methods=["POST"])
def admin_assign_technician():
    complaint_id = request.form["complaint_id"]
    technician = request.form["technician"]

    tech_phone = {
        "Arun": "7339059907",
        "Kumar": "9865865856",
        "Suresh": "9940763477"
    }

    conn = get_db()
    complaint = conn.execute(
        "SELECT user_id FROM complaints WHERE id=?",
        (complaint_id,)
    ).fetchone()

    user_id = complaint["user_id"]

    conn.execute("""
        UPDATE complaints
        SET technician=?, technician_phone=?, status=?
        WHERE id=?
    """, (technician, tech_phone[technician], "Assigned", complaint_id))

    conn.commit()
    conn.close()



# ================= UPDATE STATUS =================
@app.route('/admin/update-status/<int:c_id>', methods=['GET','POST'])
def admin_update_status(c_id):
    conn = get_db()
    cur = conn.cursor()

    if request.method == "POST":
        status = request.form["status"]
        technician = request.form["technician"]

        complaint = cur.execute(
            "SELECT user_id FROM complaints WHERE id=?",
            (c_id,)
        ).fetchone()

        user_id = complaint["user_id"]

        cur.execute("""
            UPDATE complaints
            SET status=?, technician=?
            WHERE id=?
        """, (status, technician, c_id))
        conn.commit()
        conn.close()

        message = f"Your complaint has been {status} by technician {technician}"

        add_notification(user_id, message, "status")

        user_email = get_user_email(user_id)
        send_email(user_email, "Complaint Status Update", message)

        return redirect("/admin/complaints")

    complaint = cur.execute(
        "SELECT * FROM complaints WHERE id=?",
        (c_id,)
    ).fetchone()
    conn.close()

    return render_template("admin_update_status.html", complaint=complaint)

# ================= GENERATE BILL =================
@app.route("/admin/generate-bill/<int:c_id>", methods=["GET", "POST"])
def admin_generate_bill(c_id):
    conn = get_db()

    if request.method == "POST":
        amount = request.form["amount"]

        complaint = conn.execute(
            "SELECT user_id FROM complaints WHERE id=?",
            (c_id,)
        ).fetchone()
        user_id = complaint["user_id"]

        conn.execute("""
            INSERT INTO bills (complaint_id, user_id, amount)
            VALUES (?, ?, ?)
        """, (c_id, user_id, amount))
        conn.commit()
        conn.close()

        message = f"Bill of ₹{amount} generated for your service"

        add_notification(user_id, message, "bill")

        user_email = get_user_email(user_id)
        send_email(user_email, "Service Bill Generated", message)

        return redirect("/admin/complaints")

    conn.close()
    return render_template("admin_generate_bill.html", complaint_id=c_id)
@app.route("/my-bills")
def my_bills():
    if "user_id" not in session:
        return redirect("/login")

    user_id = session["user_id"]

    conn = get_db()
    bills = conn.execute("""
        SELECT 
            bills.id,
            bills.amount,
            bills.status,
            bills.created_at,
            complaints.id AS complaint_id,
            complaints.technician,
            users.name AS user_name
        FROM bills
        LEFT JOIN complaints ON bills.complaint_id = complaints.id
        LEFT JOIN users ON complaints.user_id = users.id
        WHERE bills.user_id = ?
    """, (user_id,)).fetchall()

    conn.close()
    return render_template("my_bills.html", bills=bills)
@app.route("/test-bills")
def test_bills():
    conn = get_db()
    bills = conn.execute("SELECT * FROM bills").fetchall()
    conn.close()
    return render_template("my_bills.html",bills=bills)
@app.route("/pay-bill/<int:bill_id>")
def pay_bill(bill_id):
    if "user_id" not in session:
        return redirect("/login")

    conn = get_db()
    conn.execute("""
        UPDATE bills
        SET status='Paid'
        WHERE id=?
    """, (bill_id,))
    conn.commit()
    conn.close()

    return redirect("/my-bills")
@app.route('/admin/manage-technicians')
def admin_manage_technicians():
    conn = get_db()
    technicians = conn.execute(
        'SELECT * FROM technicians'
    ).fetchall()
    conn.close()
    return render_template(
        'admin_manage_technicians.html',
        technicians=technicians
    )
@app.route("/admin/users")
def admin_users():
    conn = get_db()
    
    users = conn.execute("SELECT id, name, email, flat, phone, password FROM users").fetchall()
    conn.close()

    return render_template("admin_user_details.html", users=users)


# ================= LOGOUT =================
@app.route("/admin/logout")
def admin_logout():
    session.clear()
    return redirect("/admin")

# ================= RUN =================
if __name__ == "__main__":
    app.run(debug=True)