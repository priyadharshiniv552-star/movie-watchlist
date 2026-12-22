import sqlite3
from datetime import date
from flask import Flask, render_template, request, redirect, url_for

app = Flask(__name__)
DB_NAME = "watchlist.db"

def get_conn():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_conn()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS titles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            media_type TEXT NOT NULL,
            genre TEXT,
            platform TEXT,
            status TEXT DEFAULT 'Plan to Watch',
            rating REAL,
            notes TEXT,
            created_at TEXT
        )
    """)
    # Seed 4 starter entries so the dashboard looks sharp immediately
    count = conn.execute("SELECT COUNT(*) FROM titles").fetchone()[0]
    if count == 0:
        seed_titles = [
            ("Interstellar", "Movie", "Sci-Fi", "Prime Video", "Watched", 9.5, "Rewatch for the soundtrack and visuals", "2026-12-18"),
            ("Severance", "Series", "Thriller", "Apple TV+", "Watching", 9.0, "Halfway through Season 2", "2026-12-19"),
            ("Dune: Part Two", "Movie", "Sci-Fi", "JioCinema", "Plan to Watch", None, "Recommended for weekend watch", "2026-12-20"),
            ("The Bear", "Series", "Drama", "Hotstar", "Watched", 8.8, "Fast-paced and well acted", "2026-12-21"),
        ]
        conn.executemany("""
            INSERT INTO titles (title, media_type, genre, platform, status, rating, notes, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, seed_titles)
    conn.commit()
    conn.close()

@app.route("/", methods=["GET"])
def index():
    status_filter = request.args.get("status", "").strip()
    type_filter = request.args.get("media_type", "").strip()
    sort_by = request.args.get("sort", "newest")

    query = "SELECT * FROM titles WHERE 1=1"
    params = []

    if status_filter:
        query += " AND status = ?"
        params.append(status_filter)
    if type_filter:
        query += " AND media_type = ?"
        params.append(type_filter)

    order_clause = {
        "newest": "id DESC",
        "rating_desc": "rating DESC",
        "title_asc": "title ASC",
    }.get(sort_by, "id DESC")

    query += f" ORDER BY {order_clause}"

    conn = get_conn()
    rows = conn.execute(query, params).fetchall()
    all_rows = conn.execute("SELECT status, rating FROM titles").fetchall()
    conn.close()

    total_titles = len(all_rows)
    watched_count = sum(1 for r in all_rows if r["status"] == "Watched")
    watching_count = sum(1 for r in all_rows if r["status"] == "Watching")
    rated = [r["rating"] for r in all_rows if r["rating"] is not None]
    avg_rating = f"{sum(rated) / len(rated):.1f} / 10" if rated else "—"

    return render_template(
        "index.html",
        titles=rows,
        status_filter=status_filter,
        type_filter=type_filter,
        sort_by=sort_by,
        total_titles=total_titles,
        watched_count=watched_count,
        watching_count=watching_count,
        avg_rating=avg_rating,
    )

@app.route("/add", methods=["POST"])
def add_title():
    title = request.form.get("title", "").strip()
    media_type = request.form.get("media_type", "Movie")
    genre = request.form.get("genre", "").strip()
    platform = request.form.get("platform", "").strip()
    status = request.form.get("status", "Plan to Watch")
    rating = request.form.get("rating", "").strip()
    notes = request.form.get("notes", "").strip()

    if title:
        conn = get_conn()
        conn.execute("""
            INSERT INTO titles (title, media_type, genre, platform, status, rating, notes, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            title,
            media_type,
            genre,
            platform,
            status,
            float(rating) if rating else None,
            notes,
            str(date.today()),
        ))
        conn.commit()
        conn.close()
    return redirect(url_for("index"))

@app.route("/update/<int:item_id>", methods=["POST"])
def update_status(item_id):
    new_status = request.form.get("status", "Plan to Watch")
    conn = get_conn()
    conn.execute("UPDATE titles SET status = ? WHERE id = ?", (new_status, item_id))
    conn.commit()
    conn.close()
    return redirect(url_for("index"))

@app.route("/delete/<int:item_id>", methods=["POST"])
def delete_title(item_id):
    conn = get_conn()
    conn.execute("DELETE FROM titles WHERE id = ?", (item_id,))
    conn.commit()
    conn.close()
    return redirect(url_for("index"))

init_db()

if __name__ == "__main__":
    app.run(debug=True)