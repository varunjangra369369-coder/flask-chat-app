from flask import Flask, render_template, request, redirect, session, jsonify
import mysql.connector
import os
from werkzeug.security import generate_password_hash, check_password_hash

# ---------------- APP CONFIG ----------------
app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY")

# ---------------- DATABASE CONNECTION ----------------
def get_db():
    return mysql.connector.connect(
        host=os.environ.get("DB_HOST"),
        user=os.environ.get("DB_USER"),
        password=os.environ.get("DB_PASSWORD"),
        database=os.environ.get("DB_NAME"),
    )

# ---------------- INIT DATABASE ----------------
def init_db():
    con = get_db()
    cur = con.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INT AUTO_INCREMENT PRIMARY KEY,
        username VARCHAR(50) UNIQUE,
        password VARCHAR(255),
        role VARCHAR(10)
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS relations (
        sender VARCHAR(50),
        receiver VARCHAR(50),
        UNIQUE(sender, receiver)
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS messages (
        id INT AUTO_INCREMENT PRIMARY KEY,
        sender VARCHAR(50),
        receiver VARCHAR(50),
        message TEXT
    )
    """)

    # DEFAULT ADMIN (hashed password)
    admin_pass = generate_password_hash(os.environ.get("ADMIN_PASSWORD"))
    cur.execute("""
    INSERT IGNORE INTO users (username, password, role)
    VALUES ('admin', %s, 'admin')
    """, (admin_pass,))

    con.commit()
    con.close()

init_db()

# ---------------- LOGIN ----------------
@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        con = get_db()
        cur = con.cursor()
        cur.execute(
            "SELECT password, role FROM users WHERE username=%s",
            (username,)
        )
        row = cur.fetchone()
        con.close()

        if row and check_password_hash(row[0], password):
            session["user"] = username
            session["role"] = row[1]

            con = get_db()
            cur = con.cursor()
            cur.execute(
                "INSERT IGNORE INTO relations VALUES (%s,%s)",
                (username, username)
            )
            con.commit()
            con.close()

            return redirect("/admin" if row[1] == "admin" else "/chat")

    return render_template("login.html")

# ---------------- ADMIN PANEL ----------------
@app.route("/admin", methods=["GET", "POST"])
def admin():
    if session.get("role") != "admin":
        return redirect("/")

    con = get_db()
    cur = con.cursor()

    if request.method == "POST":
        username = request.form["username"]
        password = generate_password_hash(request.form["password"])

        if username != "admin":
            cur.execute(
                "INSERT INTO users (username, password, role) VALUES (%s,%s,'user')",
                (username, password)
            )
            con.commit()

    cur.execute("SELECT username, role FROM users")
    users = cur.fetchall()
    con.close()

    return render_template("admin.html", users=users)

# ---------------- CHAT ----------------
@app.route("/chat")
def chat():
    if "user" not in session:
        return redirect("/")
    return render_template("chat.html", user=session["user"])

# ---------------- START CHAT ----------------
@app.route("/start_chat", methods=["POST"])
def start_chat():
    u1 = session["user"]
    u2 = request.json["with"]

    con = get_db()
    cur = con.cursor()
    cur.execute("INSERT IGNORE INTO relations VALUES (%s,%s)", (u1, u2))
    cur.execute("INSERT IGNORE INTO relations VALUES (%s,%s)", (u2, u1))
    con.commit()
    con.close()

    return jsonify({"status": "chat_started"})

# ---------------- SEND MESSAGE ----------------
@app.route("/send", methods=["POST"])
def send():
    sender = session["user"]
    receiver = request.json["to"]
    msg = request.json["msg"]

    con = get_db()
    cur = con.cursor()
    cur.execute(
        "SELECT 1 FROM relations WHERE sender=%s AND receiver=%s",
        (sender, receiver)
    )

    if cur.fetchone():
        cur.execute(
            "INSERT INTO messages (sender, receiver, message) VALUES (%s,%s,%s)",
            (sender, receiver, msg)
        )
        con.commit()

    con.close()
    return jsonify({"status": "ok"})

# ---------------- LOAD MESSAGES ----------------
@app.route("/messages/<user>")
def messages(user):
    me = session["user"]

    con = get_db()
    cur = con.cursor()
    cur.execute("""
        SELECT sender, message FROM messages
        WHERE (sender=%s AND receiver=%s)
           OR (sender=%s AND receiver=%s)
        ORDER BY id
    """, (me, user, user, me))

    data = cur.fetchall()
    con.close()
    return jsonify(data)

# ---------------- LOGOUT ----------------
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

# ---------------- RUN ----------------
if __name__ == "__main__":
    app.run()
