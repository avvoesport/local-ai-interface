from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import uvicorn
import os

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def read_index():
    return FileResponse("index.html")

# Global state
agent = None
current_project = ""

class ChatRequest(BaseModel):
    message: str

class ProjectRequest(BaseModel):
    path: str

@app.on_event("startup")
async def startup_event():
    global agent
    from agent import Agent
    print("Initializing AI agent (this may take a moment on first run)...")
    agent = Agent()
    print("Agent ready!")

@app.post("/api/project")
async def set_project(req: ProjectRequest):
    global current_project
    path = req.path.strip()
    
    if not os.path.isdir(path):
        return JSONResponse(content={"error": f"Directory not found: {path}"})
    
    current_project = os.path.abspath(path)
    
    # Tell the agent about the project
    agent.set_project(current_project)
    
    return {"path": current_project, "status": "ok"}

@app.post("/api/chat")
async def chat_endpoint(req: ChatRequest):
    try:
        response_text = agent.process_message(req.message)
        return {"response": response_text}
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e)})

@app.post("/api/reset")
async def reset_chat():
    agent.reset()
    return {"status": "ok"}

# Serve static files — must be LAST
app.mount("/", StaticFiles(directory=".", html=True), name="static")

if __name__ == "__main__":
    print("Starting Web Server on http://localhost:8000")
    uvicorn.run(app, host="127.0.0.1", port=8000)
