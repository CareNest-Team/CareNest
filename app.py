
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv
from config import Config
from database import get_db_connection, init_db
from assistant import get_ai_reply, run_carenest_agent
import secrets
import string

load_dotenv()

app = Flask(__name__)
app.config.from_object(Config)


# ---------------- LOGIN PROTECTION ----------------

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper


# ---------------- DATABASE HELPER ----------------

def db_query(sql, params=(), fetchone=False, fetchall=False, commit=False):
    conn = get_db_connection()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute(sql, params)

        result = None
        if fetchone:
            result = cur.fetchone()
        elif fetchall:
            result = cur.fetchall()

        if commit:
            conn.commit()

        cur.close()
        return result
    finally:
        conn.close()


def make_family_code():
    alphabet = string.ascii_uppercase + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(8))


# ---------------- HOME ----------------

@app.route("/")
def index():
    if session.get("user_id"):
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


# ---------------- REGISTRATION ----------------

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        family_code = request.form.get("family_code", "").strip().upper()

        if not name or not email or len(password) < 8:
            flash("Enter your name and email, and use a password with at least 8 characters.", "error")
            return render_template("register.html")

        existing = db_query(
            "SELECT id FROM users WHERE email=%s",
            (email,),
            fetchone=True
        )

        if existing:
            flash("An account with this email already exists.", "error")
            return render_template("register.html")

        if family_code:
            family = db_query(
                "SELECT id FROM families WHERE family_code=%s",
                (family_code,),
                fetchone=True
            )

            if not family:
                flash("Family code not found.", "error")
                return render_template("register.html")

            family_id = family["id"]

        else:
            code = make_family_code()

            while db_query(
                "SELECT id FROM families WHERE family_code=%s",
                (code,),
                fetchone=True
            ):
                code = make_family_code()

            conn = get_db_connection()
            try:
                cur = conn.cursor()
                cur.execute(
                    "INSERT INTO families (family_code) VALUES (%s)",
                    (code,)
                )
                conn.commit()
                family_id = cur.lastrowid
                cur.close()
            finally:
                conn.close()

        db_query(
            """
            INSERT INTO users
            (family_id, name, email, password_hash, role)
            VALUES (%s, %s, %s, %s, 'member')
            """,
            (
                family_id,
                name,
                email,
                generate_password_hash(password)
            ),
            commit=True
        )

        user = db_query(
            """
            SELECT id, family_id, name, email, role
            FROM users
            WHERE email=%s
            """,
            (email,),
            fetchone=True
        )

        session["user_id"] = user["id"]
        session["family_id"] = user["family_id"]
        session["user_name"] = user["name"]
        session["role"] = user["role"]

        flash("Your account is ready.", "success")
        return redirect(url_for("dashboard"))

    return render_template("register.html")


# ---------------- LOGIN ----------------

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        login_value = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        user = db_query(
            """
            SELECT id, family_id, name, email, password_hash, role
            FROM users
            WHERE email=%s
            """,
            (login_value.lower(),),
            fetchone=True
        )

        if not user:
            user = db_query(
                """
                SELECT id, family_id, name, email, password_hash, role
                FROM users
                WHERE name=%s AND role='grandparent'
                """,
                (login_value,),
                fetchone=True
            )

        if not user or not check_password_hash(user["password_hash"], password):
            flash("Incorrect name/email or password.", "error")
            return render_template("login.html")

        session["user_id"] = user["id"]
        session["family_id"] = user["family_id"]
        session["user_name"] = user["name"]
        session["role"] = user["role"]

        if user["role"] == "grandparent":
            return redirect(url_for("grandparents_dashboard"))

        return redirect(url_for("dashboard"))

    return render_template("login.html")


# ---------------- LOGOUT ----------------

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# ---------------- GRANDPARENTS ----------------

@app.route("/grandparents/home")
@login_required
def grandparents_dashboard():
    if session.get("role") != "grandparent":
        return redirect(url_for("dashboard"))

    family_members = db_query(
        """
        SELECT id, name, email, profile_photo
        FROM users
        WHERE family_id=%s AND role='member'
        ORDER BY name
        """,
        (session["family_id"],),
        fetchall=True
    )

    return render_template(
        "grandparent_dashboard.html",
        family_members=family_members
    )


@app.route("/grandparents/add", methods=["POST"])
@login_required
def add_grandparent():
    if session.get("role") != "member":
        flash("Only family members can add grandparents.", "error")
        return redirect(url_for("dashboard"))

    name = request.form.get("name", "").strip()
    password = request.form.get("password", "")

    if not name or len(password) < 8:
        flash("Enter a name and a password of at least 8 characters.", "error")
        return redirect(url_for("manage_grandparents"))

    db_query(
        """
        INSERT INTO users
        (family_id, name, email, password_hash, role)
        VALUES (%s, %s, NULL, %s, 'grandparent')
        """,
        (
            session["family_id"],
            name,
            generate_password_hash(password)
        ),
        commit=True
    )

    flash("Grandparent account created successfully.", "success")
    return redirect(url_for("manage_grandparents"))


@app.route("/grandparents")
@login_required
def manage_grandparents():
    if session.get("role") != "member":
        flash("Only family members can manage grandparents.", "error")
        return redirect(url_for("dashboard"))

    grandparents = db_query(
        """
        SELECT id, name, email, profile_photo
        FROM users
        WHERE family_id=%s AND role='grandparent'
        ORDER BY name
        """,
        (session["family_id"],),
        fetchall=True
    )

    return render_template(
        "grandparents.html",
        grandparents=grandparents
    )


# ---------------- DASHBOARD ----------------

@app.route("/dashboard")
@login_required
def dashboard():
    medicines = db_query(
        """
        SELECT id, medicine_name, dosage, reminder_time, notes
        FROM medicines
        WHERE family_id=%s
        ORDER BY reminder_time
        """,
        (session["family_id"],),
        fetchall=True
    )

    members = db_query(
        """
        SELECT id, name, email, sharing_enabled
        FROM users
        WHERE family_id=%s
        ORDER BY name
        """,
        (session["family_id"],),
        fetchall=True
    )

    reminders = db_query(
        """
        SELECT id, title, reminder_at, status
        FROM reminders
        WHERE family_id=%s
        ORDER BY reminder_at
        LIMIT 10
        """,
        (session["family_id"],),
        fetchall=True
    )

    family = db_query(
        "SELECT family_code FROM families WHERE id=%s",
        (session["family_id"],),
        fetchone=True
    )

    chat_messages = db_query(
        """
        SELECT fm.id, fm.message, fm.created_at, u.name
        FROM family_messages fm
        JOIN users u ON fm.user_id=u.id
        WHERE fm.family_id=%s
        ORDER BY fm.created_at ASC
        """,
        (session["family_id"],),
        fetchall=True
    )

    return render_template(
        "dashboard.html",
        medicines=medicines,
        members=members,
        reminders=reminders,
        family_code=family["family_code"] if family else "",
        chat_messages=chat_messages
    )


# ---------------- MEDICINES ----------------

@app.route("/medicines", methods=["POST"])
@login_required
def add_medicine():
    name = request.form.get("medicine_name", "").strip()
    dosage = request.form.get("dosage", "").strip()
    reminder_time = request.form.get("reminder_time", "").strip()
    notes = request.form.get("notes", "").strip()

    if not name or not reminder_time:
        flash("Medicine name and reminder time are required.", "error")
        return redirect(url_for("dashboard"))

    db_query(
        """
        INSERT INTO medicines
        (family_id, user_id, medicine_name, dosage, reminder_time, notes)
        VALUES (%s, %s, %s, %s, %s, %s)
        """,
        (
            session["family_id"],
            session["user_id"],
            name,
            dosage,
            reminder_time,
            notes
        ),
        commit=True
    )

    flash("Medicine reminder saved.", "success")
    return redirect(url_for("dashboard"))


@app.route("/medicines/<int:medicine_id>/delete", methods=["POST"])
@login_required
def delete_medicine(medicine_id):
    db_query(
        """
        DELETE FROM medicines
        WHERE id=%s AND family_id=%s
        """,
        (medicine_id, session["family_id"]),
        commit=True
    )

    flash("Medicine entry deleted.", "success")
    return redirect(url_for("dashboard"))


# ---------------- REMINDERS ----------------

@app.route("/reminders", methods=["POST"])
@login_required
def add_reminder():
    title = request.form.get("title", "").strip()
    reminder_at = request.form.get("reminder_at", "").strip()

    if not title or not reminder_at:
        flash("Reminder title and date/time are required.", "error")
        return redirect(url_for("dashboard"))

    db_query(
        """
        INSERT INTO reminders
        (family_id, user_id, title, reminder_at)
        VALUES (%s, %s, %s, %s)
        """,
        (
            session["family_id"],
            session["user_id"],
            title,
            reminder_at.replace("T", " ")
        ),
        commit=True
    )

    flash("Reminder created.", "success")
    return redirect(url_for("dashboard"))


# ---------------- FAMILY LOCATION ----------------

@app.route("/location")
@login_required
def location():
    members = db_query(
        """
        SELECT id, name, sharing_enabled
        FROM users
        WHERE family_id=%s AND id<>%s
        """,
        (session["family_id"], session["user_id"]),
        fetchall=True
    )

    return render_template("location.html", members=members)


@app.route("/api/location/share", methods=["POST"])
@login_required
def save_location():
    data = request.get_json(silent=True) or {}

    try:
        latitude = float(data.get("latitude"))
        longitude = float(data.get("longitude"))
        accuracy = float(data.get("accuracy", 0))

        if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
            raise ValueError()

    except (TypeError, ValueError):
        return jsonify({
            "success": False,
            "message": "Invalid location coordinates."
        }), 400

    db_query(
        """
        UPDATE users
        SET latitude=%s, longitude=%s, accuracy=%s,
            sharing_enabled=1, location_updated_at=NOW()
        WHERE id=%s AND family_id=%s
        """,
        (
            latitude,
            longitude,
            accuracy,
            session["user_id"],
            session["family_id"]
        ),
        commit=True
    )

    return jsonify({
        "success": True,
        "message": "Location sharing is on."
    })


@app.route("/api/location/stop", methods=["POST"])
@login_required
def stop_location():
    db_query(
        """
        UPDATE users
        SET sharing_enabled=0,
            latitude=NULL,
            longitude=NULL,
            accuracy=NULL
        WHERE id=%s AND family_id=%s
        """,
        (session["user_id"], session["family_id"]),
        commit=True
    )

    return jsonify({
        "success": True,
        "message": "Location sharing stopped."
    })


@app.route("/api/location/members")
@login_required
def family_locations():
    members = db_query(
        """
        SELECT id, name, latitude, longitude,
               accuracy, location_updated_at
        FROM users
        WHERE family_id=%s
          AND sharing_enabled=1
          AND id<>%s
        """,
        (session["family_id"], session["user_id"]),
        fetchall=True
    )

    return jsonify({"members": members})


# ---------------- AIRA AI ASSISTANT ----------------

@app.route("/assistant")
@login_required
def assistant_page():
    return render_template("assistant.html")


@app.route("/api/assistant", methods=["POST"])
@login_required
def assistant_api():
    data = request.get_json(silent=True) or {}
    message = (data.get("message") or "").strip()

    if not message:
        return jsonify({"reply": "Please type a message."}), 400

    action = run_carenest_agent(
        message,
        session["family_id"],
        session["user_id"]
    )

    if action:
        return jsonify({"reply": action})

    medicines = db_query(
        """
        SELECT medicine_name, dosage, reminder_time
        FROM medicines
        WHERE family_id=%s
        """,
        (session["family_id"],),
        fetchall=True
    )

    reminders = db_query(
        """
        SELECT title, reminder_at
        FROM reminders
        WHERE family_id=%s
        ORDER BY reminder_at
        LIMIT 10
        """,
        (session["family_id"],),
        fetchall=True
    )

    reply = get_ai_reply(message, medicines, reminders)
    return jsonify({"reply": reply})


# ---------------- FAMILY CHAT ----------------

@app.route("/chat")
@login_required
def family_chat():
    messages = db_query(
        """
        SELECT fm.id, fm.message, fm.created_at, u.name
        FROM family_messages fm
        JOIN users u ON fm.user_id=u.id
        WHERE fm.family_id=%s
        ORDER BY fm.created_at ASC
        """,
        (session["family_id"],),
        fetchall=True
    )

    return render_template("chat.html", messages=messages)


@app.route("/chat/send", methods=["POST"])
@login_required
def send_chat_message():
    message = request.form.get("message", "").strip()

    if not message:
        flash("Please enter a message.")
        return redirect(url_for("family_chat"))

    if len(message) > 2000:
        flash("Message is too long.")
        return redirect(url_for("family_chat"))

    db_query(
        """
        INSERT INTO family_messages (family_id, user_id, message)
        VALUES (%s, %s, %s)
        """,
        (session["family_id"], session["user_id"], message),
        commit=True
    )

    return redirect(url_for("family_chat"))


# ---------------- PROFILE SETTINGS ----------------

@app.route("/settings", methods=["GET", "POST"])
@login_required
def settings():
    user_id = session["user_id"]
    family_id = session["family_id"]

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip()
        address = request.form.get("address", "").strip()
        date_of_birth = request.form.get("date_of_birth") or None
        emergency_name = request.form.get("emergency_contact_name", "").strip()
        emergency_phone = request.form.get("emergency_contact_phone", "").strip()

        if not name:
            flash("Name is required.", "error")
            return redirect(url_for("settings"))

        db_query(
            """
            UPDATE users
            SET name=%s, email=%s, phone=%s, address=%s,
                date_of_birth=%s,
                emergency_contact_name=%s,
                emergency_contact_phone=%s
            WHERE id=%s AND family_id=%s
            """,
            (
                name, email or None, phone or None, address or None,
                date_of_birth, emergency_name or None,
                emergency_phone or None, user_id, family_id
            ),
            commit=True
        )

        session["user_name"] = name
        flash("Your profile has been updated!", "success")
        return redirect(url_for("settings"))

    user = db_query(
        """
        SELECT u.name, u.email, u.phone, u.address, u.date_of_birth,
               u.emergency_contact_name, u.emergency_contact_phone,
               u.profile_photo, f.family_code
        FROM users u
        JOIN families f ON u.family_id=f.id
        WHERE u.id=%s AND u.family_id=%s
        """,
        (user_id, family_id),
        fetchone=True
    )

    return render_template("settings.html", user=user)


# ---------------- FAMILY TASKS ----------------

@app.route("/family-tasks", methods=["GET", "POST"])
@login_required
def family_tasks():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        assigned_to = request.form.get("assigned_to") or None
        priority = request.form.get("priority", "normal")
        due_at = request.form.get("due_at") or None

        if not title:
            flash("Please enter a task title.")
            return redirect(url_for("family_tasks"))

        if due_at:
            due_at = due_at.replace("T", " ")

        db_query(
            """
            INSERT INTO family_tasks
            (family_id, created_by, assigned_to, title,
             description, priority, due_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            """,
            (
                session["family_id"],
                session["user_id"],
                assigned_to,
                title,
                description,
                priority,
                due_at
            ),
            commit=True
        )

        flash("Family task added successfully!")
        return redirect(url_for("family_tasks"))

    tasks = db_query(
        """
        SELECT ft.*, creator.name AS creator_name,
               assignee.name AS assignee_name
        FROM family_tasks ft
        JOIN users creator ON ft.created_by=creator.id
        LEFT JOIN users assignee ON ft.assigned_to=assignee.id
        WHERE ft.family_id=%s
        ORDER BY ft.created_at DESC
        """,
        (session["family_id"],),
        fetchall=True
    )

    members = db_query(
        """
        SELECT id, name
        FROM users
        WHERE family_id=%s
        ORDER BY name
        """,
        (session["family_id"],),
        fetchall=True
    )

    return render_template(
        "family_tasks.html",
        tasks=tasks,
        members=members
    )


@app.route("/family-tasks/<int:task_id>/status", methods=["POST"])
@login_required
def update_family_task_status(task_id):
    status = request.form.get("status")

    if status not in ("pending", "in_progress", "completed"):
        flash("Invalid task status.")
        return redirect(url_for("family_tasks"))

    db_query(
        """
        UPDATE family_tasks
        SET status=%s
        WHERE id=%s AND family_id=%s
        """,
        (status, task_id, session["family_id"]),
        commit=True
    )

    flash("Task status updated!")
    return redirect(url_for("family_tasks"))


@app.route("/family-tasks/<int:task_id>/delete", methods=["POST"])
@login_required
def delete_family_task(task_id):
    db_query(
        """
        DELETE FROM family_tasks
        WHERE id=%s AND family_id=%s
        """,
        (task_id, session["family_id"]),
        commit=True
    )

    flash("Task deleted.")
    return redirect(url_for("family_tasks"))


# ---------------- ERROR HANDLER ----------------

@app.errorhandler(500)
def internal_error(error):
    app.logger.exception(error)
    return "Something went wrong on the server. Check the VS Code terminal.", 500


# ---------------- START APPLICATION ----------------

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
