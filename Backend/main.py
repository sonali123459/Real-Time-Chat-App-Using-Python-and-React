from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from typing import List
from database import SessionLocal, Message

app = FastAPI()

class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def broadcast(self, message: str):
        for connection in self.active_connections:
            await connection.send_text(message)

manager = ConnectionManager()

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    
    # Create DB session
    db = SessionLocal()

    try:
        while True:
            data = await websocket.receive_text()

            # ✅ STEP 1: Save message to DB
            print("Received message:", data)

            new_message = Message(text=data)
            db.add(new_message)
            db.commit()

            print("Saved to database:", data)

            # ✅ STEP 2: Broadcast message
            await manager.broadcast(data)

    except WebSocketDisconnect:
        manager.disconnect(websocket)
        db.close()

@app.get("/messages")
def get_messages():
    db = SessionLocal()
    messages = db.query(Message).all()
    return [{"id": m.id, "text": m.text} for m in messages]