import os
import secrets
import sqlite3
from datetime import datetime, timezone
from functools import wraps

from flask import (Flask, abort, flash, g, redirect, render_template,
                   request, session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "capsule.db")
KEY_PATH = os.path.join(BASE_DIR, ".secret_key")

app = Flask(__name__)


def load_secret_key():
    """Secret key ek baar banta hai aur file me save ho jata hai."""
    if os.environ.get("SECRET_KEY"):
        return os.environ["SECRET_KEY"]
    if not os.path.exists(KEY_PATH):
        with open(KEY_PATH, "w") as f:
            f.write(secrets.token_hex(32))
    with open(KEY_PATH) as f:
        return f.read().strip()


app.config["SECRET_KEY"] = load_secret_key()
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"


# ---------- Database ----------
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(_exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = sqlite3.connect(DB_PATH)
    db.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS capsules (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            title TEXT NOT NULL,
            message TEXT NOT NULL,
            unlock_at TEXT NOT NULL,   -- UTC, ISO format
            created_at TEXT NOT NULL
        );
    """)
    db.commit()
    db.close()


# ---------- Helpers ----------
def now_utc():
    return datetime.now(timezone.utc)


def parse_utc(value):
    return datetime.fromisoformat(value).astimezone(timezone.utc)


def is_unlocked(capsule):
    return now_utc() >= parse_utc(capsule["unlock_at"])


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in first.", "error")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


@app.before_request
def csrf_protect():
    if "csrf" not in session:
        session["csrf"] = secrets.token_hex(16)
    if request.method == "POST":
        if request.form.get("csrf") != session["csrf"]:
            abort(400, "Invalid form token. Please go back and try again.")


@app.context_processor
def inject_globals():
    return {"csrf_token": session.get("csrf", ""),
            "user_name": session.get("user_name")}


# ---------- Pages ----------
@app.route("/")
def index():
    if "user_id" in session:
        return redirect(url_for("capsules"))
    return render_template("index.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        error = None
        if not name or len(name) > 60:
            error = "Enter your name (up to 60 characters)."
        elif "@" not in email or "." not in email or len(email) > 120:
            error = "Enter a valid email address."
        elif len(password) < 6:
            error = "Password must be at least 6 characters."

        if error:
            flash(error, "error")
            return render_template("register.html", name=name, email=email)

        db = get_db()
        try:
            cur = db.execute(
                "INSERT INTO users (name, email, password_hash, created_at) VALUES (?,?,?,?)",
                (name, email, generate_password_hash(password), now_utc().isoformat()))
            db.commit()
        except sqlite3.IntegrityError:
            flash("This email is already registered. Try logging in.", "error")
            return render_template("register.html", name=name, email=email)

        session.clear()
        session["user_id"] = cur.lastrowid
        session["user_name"] = name
        flash("Account created. Welcome!", "ok")
        return redirect(url_for("capsules"))
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = get_db().execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]
            return redirect(url_for("capsules"))
        flash("Email or password is wrong.", "error")
        return render_template("login.html", email=email)
    return render_template("login.html")


@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("index"))


@app.route("/capsules")
@login_required
def capsules():
    rows = get_db().execute(
        "SELECT id, title, unlock_at, created_at FROM capsules WHERE user_id = ? ORDER BY unlock_at ASC",
        (session["user_id"],)).fetchall()
    items = [{**dict(r), "unlocked": is_unlocked(r)} for r in rows]
    return render_template("capsules.html", capsules=items)


@app.route("/capsules/new", methods=["GET", "POST"])
@login_required
def create():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        message = request.form.get("message", "").strip()
        unlock_raw = request.form.get("unlock_utc", "").strip()

        error = None
        unlock = None
        if not title or len(title) > 100:
            error = "Give your capsule a title (up to 100 characters)."
        elif not message or len(message) > 5000:
            error = "Write a message (up to 5000 characters)."
        else:
            try:
                unlock = parse_utc(unlock_raw.replace("Z", "+00:00"))
                if unlock <= now_utc():
                    error = "Pick an unlock date and time in the future."
            except ValueError:
                error = "Pick a valid unlock date and time."

        if error:
            flash(error, "error")
            return render_template("create.html", title=title, message=message)

        db = get_db()
        db.execute(
            "INSERT INTO capsules (user_id, title, message, unlock_at, created_at) VALUES (?,?,?,?,?)",
            (session["user_id"], title, message, unlock.isoformat(), now_utc().isoformat()))
        db.commit()
        flash("Capsule sealed. It stays locked until the date you chose.", "ok")
        return redirect(url_for("capsules"))
    return render_template("create.html")


@app.route("/capsules/<int:capsule_id>")
@login_required
def view_capsule(capsule_id):
    row = get_db().execute(
        "SELECT * FROM capsules WHERE id = ? AND user_id = ?",
        (capsule_id, session["user_id"])).fetchone()
    if row is None:
        abort(404)
    unlocked = is_unlocked(row)
    # Locked hone par message server se bhejte hi nahi -> browser me chhedchhad se nahi khulega.
    return render_template("view.html", capsule=row, unlocked=unlocked,
                           message=row["message"] if unlocked else None)


@app.route("/capsules/<int:capsule_id>/delete", methods=["POST"])
@login_required
def delete_capsule(capsule_id):
    db = get_db()
    db.execute("DELETE FROM capsules WHERE id = ? AND user_id = ?",
               (capsule_id, session["user_id"]))
    db.commit()
    flash("Capsule deleted.", "ok")
    return redirect(url_for("capsules"))


@app.errorhandler(404)
def not_found(_e):
    return render_template("error.html", code=404, text="This page doesn't exist."), 404


@app.errorhandler(400)
def bad_request(e):
    return render_template("error.html", code=400, text=getattr(e, "description", "Bad request.")), 400


init_db()

if __name__ == "__main__":
    app.run(debug=True)
