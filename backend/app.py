import os
from pathlib import Path
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from livekit import api
from database import init_db, list_products, list_orders

load_dotenv(Path(__file__).resolve().parents[1] / ".env")
init_db()

app = FastAPI(title="ShopMate AI API", version="1.0.0")
origin = os.getenv("FRONTEND_ORIGIN", "http://localhost:5173")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin, "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

@app.get("/api/health")
def health():
    return {"status": "ok", "shop": os.getenv("SHOP_NAME", "ShopMate")}

@app.get("/api/products")
def products(q: str = ""):
    return list_products(q)

@app.get("/api/orders")
def orders():
    # Demo admin endpoint. Add authentication before public deployment.
    return list_orders()

@app.post("/api/token")
async def create_token():
    url = os.getenv("LIVEKIT_URL")
    key = os.getenv("LIVEKIT_API_KEY")
    secret = os.getenv("LIVEKIT_API_SECRET")
    if not all([url, key, secret]) or "replace_me" in (key or ""):
        raise HTTPException(status_code=503, detail="LiveKit credentials are not configured.")
    import uuid
    room_name = f"shopmate-{uuid.uuid4().hex[:12]}"
    token = api.AccessToken(key, secret)
    token.with_identity(f"customer-{uuid.uuid4().hex[:8]}")
    token.with_name("Shop customer")
    token.with_grants(api.VideoGrants(
        room_join=True,
        room=room_name,
        can_publish=True,
        can_subscribe=True,
    ))
    return {
        "serverUrl": url,
        "participantToken": token.to_jwt(),
        "roomName": room_name,
        "agentName": "shopmate-agent",
    }
