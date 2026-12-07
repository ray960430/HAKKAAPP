from __future__ import annotations

import os
import sqlite3
from datetime import date, datetime, timedelta
from pathlib import Path

from flask import Flask, jsonify, render_template, request

app = Flask(__name__)
app.config["JSON_AS_ASCII"] = False
BASE_DIR = Path(__file__).resolve().parent
DB_PATH = Path(os.environ.get("DATABASE_PATH", BASE_DIR / "hakka.db"))

SCENARIOS = [
    {"id": "check-in", "category": "生活情境", "title": "加班晚歸，跟爸媽報平安", "subtitle": "今晚會較晏轉屋下，毋使愁。", "hakka": "今晡日會較晏轉屋下，毋使愁。", "pinyin": "Gimˊ buˊ ngit hoiˊ gaˇ onˇ zonˊ vugˋ haˊ, mˇ siiˊ seuˇ.", "translation": "今天會比較晚回家，不用擔心。", "duration": "35 秒", "emoji": "🌙", "tag": "下班必學"},
    {"id": "stocks", "category": "科技新詞", "title": "用客語聊台股與科技新詞", "subtitle": "這下个科技發展當遽。", "hakka": "這下个科技發展當遽。", "pinyin": "Liˋ haˊ geˊ foˊ-giˋ fatˋ-zanˋ dongˊ kiug.", "translation": "現在的科技發展很快。", "duration": "40 秒", "emoji": "📈", "tag": "新詞挑戰"},
    {"id": "coffee", "category": "日常生活", "title": "週末買咖啡與超商日常", "subtitle": "𠊎想愛一杯燒个咖啡。", "hakka": "𠊎想愛一杯燒个咖啡。", "pinyin": "Ngaiˇ xiongˋ oiˋ idˋ buiˊ seuˊ geˊ kaˊ-feˊ.", "translation": "我想要一杯熱咖啡。", "duration": "30 秒", "emoji": "☕", "tag": "週末慢活"},
    {"id": "hometown", "category": "返鄉暖心", "title": "返鄉見長輩，問候防身句", "subtitle": "阿婆，您好無？𠊎當久無看著你。", "hakka": "阿婆，您好無？𠊎當久無看著你。", "pinyin": "Aˊ-poˇ, hoˋ moˇ? Ngaiˇ dongˊ giuˋ moˇ konˊ doˋ ngiˇ.", "translation": "阿婆，您最近好嗎？我好久沒看到您了。", "duration": "45 秒", "emoji": "🏡", "tag": "回家有話聊"},
    {"id": "delivery", "category": "都會日常", "title": "外送到了，謝謝外送員", "subtitle": "承蒙你，辛苦晒！", "hakka": "承蒙你，辛苦晒！", "pinyin": "Shinˇ-mungˇ ngiˇ, xinˊ kuˋ saiˋ!", "translation": "謝謝你，辛苦了！", "duration": "25 秒", "emoji": "🛵", "tag": "城市生存句"},
]

SEED_POSTS = [
    ("下班練一句", "𠊎轉屋下咧！今天下班也用客語跟媽媽報平安，感覺離家近了一點。", "🏙️", 12),
    ("小小突破", "以前只敢聽，今天在咖啡店點單時小聲說了「一杯咖啡」，店員聽懂了！", "☕", 8),
    ("週末返鄉", "阿婆教我講「食飽吂？」簡單一句話，就聊了好多以前的故事。", "🌼", 16),
]


def get_db() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with get_db() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS posts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                author TEXT NOT NULL,
                content TEXT NOT NULL,
                emoji TEXT NOT NULL DEFAULT '🌼',
                likes INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS game_completions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                score INTEGER NOT NULL,
                xp INTEGER NOT NULL,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS practice_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                minutes INTEGER NOT NULL,
                created_at TEXT NOT NULL
            );
        """)
        if conn.execute("SELECT COUNT(*) FROM posts").fetchone()[0] == 0:
            now = datetime.now().isoformat(timespec="seconds")
            conn.executemany("INSERT INTO posts(author, content, emoji, likes, created_at) VALUES (?, ?, ?, ?, ?)",
                             [(a, c, e, likes, now) for a, c, e, likes in SEED_POSTS])
        if conn.execute("SELECT COUNT(*) FROM practice_sessions").fetchone()[0] == 0:
            today = date.today()
            conn.executemany("INSERT INTO practice_sessions(minutes, created_at) VALUES (?, ?)",
                             [(3, datetime.combine(today - timedelta(days=d), datetime.min.time()).isoformat()) for d in (0, 1, 3, 4)])


init_db()


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/bootstrap")
def bootstrap():
    with get_db() as conn:
        posts = [dict(row) for row in conn.execute("SELECT * FROM posts ORDER BY id DESC LIMIT 30")]
        week_start = (date.today() - timedelta(days=date.today().weekday())).isoformat()
        minutes = conn.execute("SELECT COALESCE(SUM(minutes), 0) FROM practice_sessions WHERE date(created_at) >= ?", (week_start,)).fetchone()[0]
        completions = conn.execute("SELECT COUNT(*), COALESCE(SUM(xp), 0) FROM game_completions").fetchone()
        active_dates = {row[0] for row in conn.execute("SELECT DISTINCT date(created_at) FROM practice_sessions ORDER BY date(created_at) DESC LIMIT 60")}
    streak, cursor = 0, date.today()
    while cursor.isoformat() in active_dates:
        streak += 1
        cursor -= timedelta(days=1)
    return jsonify({"posts": posts, "minutes": minutes, "streak": streak, "xp": completions[1], "games": completions[0], "scenarios": SCENARIOS})


@app.post("/api/posts")
def create_post():
    data = request.get_json(silent=True) or {}
    author = str(data.get("author", "")).strip()[:24] or "匿名客友"
    content = str(data.get("content", "")).strip()[:180]
    if not content:
        return jsonify({"error": "請先寫下一句客語心情。"}), 400
    with get_db() as conn:
        cur = conn.execute("INSERT INTO posts(author, content, emoji, likes, created_at) VALUES (?, ?, ?, 0, ?)",
                           (author, content, "🌼", datetime.now().isoformat(timespec="seconds")))
        post = dict(conn.execute("SELECT * FROM posts WHERE id = ?", (cur.lastrowid,)).fetchone())
    return jsonify(post), 201


@app.post("/api/posts/<int:post_id>/like")
def like_post(post_id: int):
    with get_db() as conn:
        cur = conn.execute("UPDATE posts SET likes = likes + 1 WHERE id = ?", (post_id,))
        if cur.rowcount == 0:
            return jsonify({"error": "找不到這則貼文。"}), 404
        post = dict(conn.execute("SELECT * FROM posts WHERE id = ?", (post_id,)).fetchone())
    return jsonify(post)


@app.post("/api/game/complete")
def complete_game():
    data = request.get_json(silent=True) or {}
    score = max(0, min(10, int(data.get("score", 0))))
    xp = score * 10 + 20
    now = datetime.now().isoformat(timespec="seconds")
    with get_db() as conn:
        conn.execute("INSERT INTO game_completions(score, xp, created_at) VALUES (?, ?, ?)", (score, xp, now))
        conn.execute("INSERT INTO practice_sessions(minutes, created_at) VALUES (3, ?)", (now,))
    return jsonify({"score": score, "xp": xp})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
