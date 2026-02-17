
from fastapi import FastAPI, Request, Form, WebSocket
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware
import json

from core.blockchain import Blockchain
from ai.forecasting import DemandForecasting
from auth.auth import authenticate, register_user, USERS

app = FastAPI()
app.add_middleware(SessionMiddleware, secret_key="supersecret")

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

blockchain = Blockchain()
forecast = DemandForecasting()
forecast.train()

class ConnectionManager:
    def __init__(self):
        self.active = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active.remove(websocket)

    async def broadcast(self, message: dict):
        for conn in self.active:
            await conn.send_json(message)

manager = ConnectionManager()

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except:
        manager.disconnect(websocket)

@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    return templates.TemplateResponse("landing.html", {"request": request})

@app.get("/dashboard", response_class=HTMLResponse)
def dashboard(request: Request):
    blocks = len(blockchain.chain)
    predicted = forecast.predict(35)
    return templates.TemplateResponse("dashboard.html", {
        "request": request,
        "blocks": blocks,
        "predicted": predicted
    })

@app.post("/transaction")
async def add_transaction(data: dict):
    blockchain.add_block(data)
    await manager.broadcast({"event": "new_block", "count": len(blockchain.chain)})
    return {"status": "added"}
