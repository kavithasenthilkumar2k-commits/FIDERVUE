from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from .db import init
from .api.routes import router

@asynccontextmanager
async def lifespan(app):
 init()
 yield

app=FastAPI(title="FIDERVUE Demo API",version="0.6.0",lifespan=lifespan,description="Synthetic banking sandbox only. No live banking integration or production authentication.")
app.include_router(router,prefix="/api")
dist=Path(__file__).resolve().parents[2]/"frontend"/"dist"
if (dist/"index.html").exists():
 app.mount("/assets",StaticFiles(directory=dist/"assets"),name="assets")
 @app.get("/",include_in_schema=False)
 def home(): return FileResponse(dist/"index.html")
else:
 @app.get("/",include_in_schema=False)
 def home(): return {"message":"Start the Vite frontend or build frontend/dist. API docs: /docs"}
