from fastapi import FastAPI, APIRouter, HTTPException
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional
import uuid
from datetime import datetime
import aiosqlite
import asyncio


ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# SQLite database path
DB_PATH = ROOT_DIR / "notes.db"

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")


# Define Models
class Note(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str
    content: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class NoteCreate(BaseModel):
    title: str
    content: str

class NoteUpdate(BaseModel):
    title: Optional[str] = None
    content: Optional[str] = None

# Database initialization
async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS notes (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)
        await db.commit()

# API Routes
@api_router.get("/")
async def root():
    return {"message": "Notes API"}

@api_router.get("/notes", response_model=List[Note])
async def get_all_notes():
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT id, title, content, created_at, updated_at FROM notes ORDER BY updated_at DESC"
        )
        rows = await cursor.fetchall()
        notes = []
        for row in rows:
            notes.append(Note(
                id=row[0],
                title=row[1], 
                content=row[2],
                created_at=datetime.fromisoformat(row[3]),
                updated_at=datetime.fromisoformat(row[4])
            ))
        return notes

@api_router.post("/notes", response_model=Note)
async def create_note(note_data: NoteCreate):
    note = Note(
        title=note_data.title,
        content=note_data.content
    )
    
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO notes (id, title, content, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
            (note.id, note.title, note.content, note.created_at.isoformat(), note.updated_at.isoformat())
        )
        await db.commit()
    
    return note

@api_router.get("/notes/{note_id}", response_model=Note)
async def get_note(note_id: str):
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT id, title, content, created_at, updated_at FROM notes WHERE id = ?",
            (note_id,)
        )
        row = await cursor.fetchone()
        
        if not row:
            raise HTTPException(status_code=404, detail="Note not found")
        
        return Note(
            id=row[0],
            title=row[1],
            content=row[2], 
            created_at=datetime.fromisoformat(row[3]),
            updated_at=datetime.fromisoformat(row[4])
        )

@api_router.put("/notes/{note_id}", response_model=Note)
async def update_note(note_id: str, note_update: NoteUpdate):
    async with aiosqlite.connect(DB_PATH) as db:
        # Check if note exists
        cursor = await db.execute("SELECT id, title, content, created_at FROM notes WHERE id = ?", (note_id,))
        row = await cursor.fetchone()
        
        if not row:
            raise HTTPException(status_code=404, detail="Note not found")
        
        # Update fields
        updated_title = note_update.title if note_update.title is not None else row[1]
        updated_content = note_update.content if note_update.content is not None else row[2]
        updated_at = datetime.utcnow()
        
        await db.execute(
            "UPDATE notes SET title = ?, content = ?, updated_at = ? WHERE id = ?",
            (updated_title, updated_content, updated_at.isoformat(), note_id)
        )
        await db.commit()
        
        return Note(
            id=row[0],
            title=updated_title,
            content=updated_content,
            created_at=datetime.fromisoformat(row[3]),
            updated_at=updated_at
        )

@api_router.delete("/notes/{note_id}")
async def delete_note(note_id: str):
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("SELECT id FROM notes WHERE id = ?", (note_id,))
        row = await cursor.fetchone()
        
        if not row:
            raise HTTPException(status_code=404, detail="Note not found")
        
        await db.execute("DELETE FROM notes WHERE id = ?", (note_id,))
        await db.commit()
        
        return {"message": "Note deleted successfully"}

@api_router.get("/notes/search/{query}", response_model=List[Note])
async def search_notes(query: str):
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT id, title, content, created_at, updated_at FROM notes WHERE title LIKE ? OR content LIKE ? ORDER BY updated_at DESC",
            (f"%{query}%", f"%{query}%")
        )
        rows = await cursor.fetchall()
        notes = []
        for row in rows:
            notes.append(Note(
                id=row[0],
                title=row[1],
                content=row[2],
                created_at=datetime.fromisoformat(row[3]),
                updated_at=datetime.fromisoformat(row[4])
            ))
        return notes

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("startup")
async def startup_event():
    await init_db()
    logger.info("Database initialized")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
