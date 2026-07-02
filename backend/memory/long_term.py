import aiosqlite
import os
from dotenv import load_dotenv

load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///agent_memory.db")


class LongTermMemory:
    def __init__(self):
        self.db_path = DATABASE_URL.replace("sqlite:///", "")

    async def _init_db(self):
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                CREATE TABLE IF NOT EXISTS memories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    content TEXT NOT NULL,
                    category TEXT DEFAULT 'general',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            await db.commit()

    async def store(self, content: str, category: str = "general"):
        await self._init_db()
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("INSERT INTO memories (content, category) VALUES (?, ?)", (content, category))
            await db.commit()

    async def retrieve(self, query: str, top_k: int = 3):
        await self._init_db()
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                "SELECT content FROM memories WHERE content LIKE ? ORDER BY created_at DESC LIMIT ?",
                (f"%{query}%", top_k)
            )
            rows = await cursor.fetchall()
            return "\n".join([row[0] for row in rows]) if rows else ""

    async def get_all_categories(self):
        await self._init_db()
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("SELECT DISTINCT category FROM memories")
            rows = await cursor.fetchall()
            return [row[0] for row in rows]
