
import sqlite3
from pathlib import Path
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE_DIR = Path(__file__).resolve().parent.parent
DB = BASE_DIR / "litechat.db"

app.mount("/static", StaticFiles(directory=BASE_DIR / "frontend"), name="static")

def conn():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    return c

def init():
    db = conn()
    cur = db.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS messages(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        room TEXT,
        username TEXT,
        text TEXT
    )
    """)

    db.commit()
    db.close()

init()

clients = []

@app.get("/")
async def home():
    return FileResponse(BASE_DIR / "frontend" / "index.html")

@app.get("/messages/{room}")
async def get_messages(room:str):
    db = conn()
    cur = db.cursor()

    cur.execute(
        "SELECT username,text FROM messages WHERE room=? ORDER BY id ASC",
        (room,)
    )

    rows = cur.fetchall()
    db.close()

    return {
        "messages":[
            {"username":r["username"], "text":r["text"]}
            for r in rows
        ]
    }

@app.websocket("/ws")
async def ws(websocket: WebSocket):
    await websocket.accept()
    clients.append(websocket)

    try:
        while True:
            data = await websocket.receive_json()

            room = data["room"]
            username = data["username"]
            text = data["text"]

            db = conn()
            cur = db.cursor()

            cur.execute(
                "INSERT INTO messages(room,username,text) VALUES(?,?,?)",
                (room,username,text)
            )

            db.commit()
            db.close()

            for c in clients:
                await c.send_json({
                    "room":room,
                    "username":username,
                    "text":text
                })

    except WebSocketDisconnect:
        clients.remove(websocket)
