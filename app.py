from fastapi import FastAPI, Form, Request, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
import sqlite3
import requests
import random
from datetime import datetime

app = FastAPI(title="Simple Bank SME System")

templates = Jinja2Templates(directory="templates")

TRUSTLENS_URL = "http://127.0.0.1:8000/event"


DB = "bank.db"   # ⭐ separate DB (IMPORTANT)


# =========================================
# DB SETUP
# =========================================
def init_db():
    conn = sqlite3.connect(DB)
    c = conn.cursor()

    c.execute("""
        CREATE TABLE IF NOT EXISTS users(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            password TEXT
        )
    """)

    conn.commit()
    conn.close()


init_db()


# =========================================
# PAGES
# =========================================
@app.get("/", response_class=HTMLResponse)
def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})


@app.get("/admin", response_class=HTMLResponse)
def admin_page(request: Request):
    return templates.TemplateResponse("admin.html", {"request": request})


# =========================================
# CREATE USER
# =========================================
@app.post("/create-user")
def create_user(username: str = Form(...), password: str = Form(...)):
    conn = sqlite3.connect(DB)
    c = conn.cursor()

    try:
        c.execute("INSERT INTO users(username, password) VALUES(?,?)", (username, password))
        conn.commit()
    except sqlite3.IntegrityError:
        raise HTTPException(400, "User already exists")

    conn.close()

    return RedirectResponse("/admin", status_code=303)


# =========================================
# LOGIN
# =========================================
@app.post("/login")
def login(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    device: str = Form(...)
):

    conn = sqlite3.connect(DB)
    c = conn.cursor()

    c.execute("SELECT * FROM users WHERE username=? AND password=?", (username, password))
    user = c.fetchone()

    conn.close()

    success = user is not None

    unknown_user_flag = 0 if success else 1

    # ⭐ send REAL data always
    event = {
        "user": username,
        "ip": f"192.168.1.{random.randint(2,200)}",
        "device": device,
        "location": "Kisumu Office",
        "role": "staff",
        "access_count": random.randint(1, 5),
        "device_known": 1 if device == "Office PC" else 0,
        "location_known": 1,
        "login_hour": datetime.now().hour,
        "unknown_user": unknown_user_flag
    }

    headers = {"x-api-key": API_KEY}

    r = requests.post(TRUSTLENS_URL, json=event, headers=headers)
    result = r.json()

    return templates.TemplateResponse(
        "login.html",
        {
            "request": request,
            "message": "Login success" if success else "Blocked ⚠ Suspicious login",
            "risk": result["risk"],
            "reasons": result["reasons"]
        }
    )