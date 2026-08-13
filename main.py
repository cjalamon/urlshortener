# main.py
from fastapi import FastAPI, HTTPException
from fastapi.responses import RedirectResponse
from pydantic import BaseModel
import random
import string
import sqlite3

app = FastAPI()


# In-memory store for now: {short_code: original_url}
links = {}

class URLRequest(BaseModel):
    url: str

def generate_short_code(length=6):
    chars = string.ascii_letters + string.digits
    return ''.join(random.choices(chars, k=length))

@app.post("/shorten")
def shorten_url(request: URLRequest):
    conn = sqlite3.connect("links.db")
    cursor = conn.cursor()
    code = generate_short_code()

    cursor.execute("SELECT short_code FROM links WHERE short_code = ?", (code,))
    result = cursor.fetchone()

    while result:
        code = generate_short_code()
        cursor.execute("SELECT short_code FROM links WHERE short_code = ?", (code,))
        result = cursor.fetchone()
    cursor.execute(
        "INSERT INTO links (short_code, original_url) VALUES (?, ?)",
        (code, request.url)
    )
    conn.commit()
    conn.close()
    return {"short_code": code, "short_url": f"http://localhost:8000/{code}"}

@app.get("/{code}")
def redirect_to_url(code: str):
    conn = sqlite3.connect("links.db")
    cursor = conn.cursor()
    cursor.execute("SELECT original_url FROM links WHERE short_code = ?", (code,))
    row = cursor.fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Short link not found")
    else:
        cursor.execute("UPDATE links SET click_count = click_count + 1 WHERE short_code = ?", (code,))
    conn.commit()
    conn.close()
@app.get("/stats/{code}")
def get_stats(code: str):
    conn = sqlite3.connect("links.db")
    cursor = conn.cursor()
    cursor.execute("SELECT short_code, original_url, click_count FROM links WHERE short_code = ?", (code,))
    row = cursor.fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Short link not found")
    
    conn.close()
    return {
        "short_code" : row[0],
        "original_url" : row[1],
        "click_count" : row[2]
    }
def init_db():
    conn = sqlite3.connect("links.db")
    conn.execute("""
        CREATE TABLE IF NOT EXISTS links(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            short_code TEXT UNIQUE,
            original_url TEXT ,
            click_count INTEGER DEFAULT 0
        )
    """)
    conn.commit()
    conn.close()

init_db()