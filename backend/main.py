import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from api.routes.tasks import router as tasks_router
from api.websocket import router as ws_router

app = FastAPI(title="TestSprite MVP", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(tasks_router, prefix="/api")
app.include_router(ws_router)

SCREENSHOT_DIR = os.path.join(os.path.dirname(__file__), "sandbox", "screenshots")
os.makedirs(SCREENSHOT_DIR, exist_ok=True)
app.mount("/api/screenshots", StaticFiles(directory=SCREENSHOT_DIR), name="screenshots")


@app.get("/api/health")
async def health():
    return {"status": "ok"}
