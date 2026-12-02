import os
import random
import json
from flask import Flask, render_template, jsonify, session, request
from threading import Lock

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-key-please-12345")

NAMES_FILE = "names.txt"
LOCK = Lock()

def load_names():
    if not os.path.exists(NAMES_FILE):
        return []
    with open(NAMES_FILE, "r", encoding="utf-8") as f:
        names = [line.strip() for line in f if line.strip()]
    return names

def save_names(names):
    with open(NAMES_FILE, "w", encoding="utf-8") as f:
        for name in names:
            f.write(name + "\n")

@app.route("/")
def index():
    already = session.get("drawn_name")
    remaining = len(load_names())
    return render_template("index.html", already=already, remaining=remaining)

@app.route("/draw", methods=["POST"])
def draw():
    # 已經抽過
    if session.get("drawn_name"):
        return jsonify({
            "success": False,
            "message": "你已經抽過了，不能再抽。",
            "name": session.get("drawn_name")
        })

    with LOCK:
        names = load_names()
        if not names:
            return jsonify({
                "success": False,
                "message": "名單已經抽完了！"
            })

        name = random.choice(names)
        names.remove(name)
        save_names(names)

        # 記住這個瀏覽器已抽過
        session["drawn_name"] = name
        session.permanent = True

        return jsonify({
            "success": True,
            "name": name,
            "remaining": len(names)
        })

@app.route("/remaining")
def remaining():
    names = load_names()
    return jsonify({"remaining": len(names), "names": names})

@app.route("/reset", methods=["POST"])
def reset():
    # 簡單保護：需要傳入密碼（可自行修改）
    password = request.json.get("password", "") if request.is_json else ""
    if password != os.environ.get("ADMIN_PASSWORD", "reset123"):
        return jsonify({"success": False, "message": "密碼錯誤"}), 403

    original = ["Alex", "603", "Lily", "Ernest", "Mac", "ToTo", "Carmen", "Ann", "Kenny", "Cindy"]
    with LOCK:
        save_names(original)
    return jsonify({"success": True, "message": "名單已重設", "remaining": len(original)})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
