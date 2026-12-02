import os
import random
from flask import Flask, render_template, jsonify, session, request, redirect, url_for
from threading import Lock
import psycopg
from contextlib import contextmanager

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-key-please-12345")

LOCK = Lock()
DATABASE_URL = os.environ.get("DATABASE_URL")

ORIGINAL_NAMES = ["Alex", "603", "Lily", "Ernest", "Mac", "ToTo", "Carmen", "Ann", "Kenny", "Cindy"]
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "reset123")

@contextmanager
def get_db():
    conn = psycopg.connect(DATABASE_URL)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def init_db():
    with get_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS names (
                    id SERIAL PRIMARY KEY,
                    name TEXT UNIQUE NOT NULL
                )
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS app_state (
                    key TEXT PRIMARY KEY,
                    value TEXT
                )
            """)
            cur.execute("""
                INSERT INTO app_state (key, value)
                VALUES ('generation', '1')
                ON CONFLICT (key) DO NOTHING
            """)
            cur.execute("SELECT COUNT(*) FROM names")
            if cur.fetchone()[0] == 0:
                for name in ORIGINAL_NAMES:
                    cur.execute("INSERT INTO names (name) VALUES (%s) ON CONFLICT DO NOTHING", (name,))

def get_generation():
    with get_db() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT value FROM app_state WHERE key = 'generation'")
            row = cur.fetchone()
            return int(row[0]) if row else 1

def set_generation(gen):
    with get_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO app_state (key, value) VALUES ('generation', %s)
                ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value
            """, (str(gen),))

def load_names():
    with get_db() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT name FROM names ORDER BY name")
            return [row[0] for row in cur.fetchall()]

def save_names(names):
    with get_db() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM names")
            for name in names:
                cur.execute("INSERT INTO names (name) VALUES (%s)", (name,))

def has_drawn_this_round():
    drawn_gen = session.get("drawn_generation")
    current_gen = get_generation()
    return drawn_gen is not None and drawn_gen == current_gen

if DATABASE_URL:
    try:
        init_db()
    except Exception as e:
        print("DB init warning:", e)

@app.route("/")
def index():
    already = session.get("drawn_name") if has_drawn_this_round() else None
    remaining = len(load_names()) if DATABASE_URL else 0
    return render_template("index.html", already=already, remaining=remaining)

@app.route("/draw", methods=["POST"])
def draw():
    if has_drawn_this_round():
        return jsonify({
            "success": False,
            "message": "你已經抽過了，不能再抽。",
            "name": session.get("drawn_name")
        })

    data = request.get_json(silent=True) or {}
    own_name = data.get("own_name", "").strip()

    if not own_name:
        return jsonify({"success": False, "message": "請先輸入你的姓名"})

    matched_own = None
    for n in ORIGINAL_NAMES:
        if n.lower() == own_name.lower():
            matched_own = n
            break

    if not matched_own:
        return jsonify({"success": False, "message": "姓名不在名單中，請確認拼寫"})

    with LOCK:
        names = load_names()
        if not names:
            return jsonify({"success": False, "message": "名單已經抽完了！"})

        available = [n for n in names if n.lower() != matched_own.lower()]
        if not available:
            return jsonify({"success": False, "message": "只剩下你自己，無法抽籤"})

        name = random.choice(available)
        names.remove(name)
        save_names(names)

        session["drawn_name"] = name
        session["own_name"] = matched_own
        session["drawn_generation"] = get_generation()
        session.permanent = True

        return jsonify({
            "success": True,
            "name": name,
            "remaining": len(names)
        })

@app.route("/admin", methods=["GET", "POST"])
def admin():
    if request.method == "POST":
        password = request.form.get("password", "")
        if password == ADMIN_PASSWORD:
            session["admin"] = True
            return redirect(url_for("admin"))
        else:
            return render_template("admin.html", error="密碼錯誤", logged_in=False)

    logged_in = session.get("admin", False)
    remaining = len(load_names()) if DATABASE_URL else 0
    return render_template("admin.html", logged_in=logged_in, remaining=remaining, error=None)

@app.route("/admin/reset", methods=["POST"])
def admin_reset():
    if not session.get("admin"):
        return jsonify({"success": False, "message": "未登入"}), 403

    with LOCK:
        save_names(ORIGINAL_NAMES[:])
        new_gen = get_generation() + 1
        set_generation(new_gen)

    return jsonify({"success": True, "message": "名單已重設，所有人可以重新抽籤", "remaining": len(ORIGINAL_NAMES)})

@app.route("/admin/logout")
def admin_logout():
    session.pop("admin", None)
    return redirect(url_for("admin"))

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
