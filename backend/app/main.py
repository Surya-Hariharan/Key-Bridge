from fastapi import FastAPI
from .routes.message_routes import router as message_router

app = FastAPI(title="Enhanced DH OOB Key Delivery API")

@app.get("/health")
def health():
    return {"status": "ok"}

app.include_router(message_router, prefix="/messages")
