from app.tools.base import BaseTool
import os
import json
import re

class MusicSkill(BaseTool):
    name = "play_music"
    description = "Найти и (опционально) запустить трек из локальной медиатеки."
    parameters = {
        "query": {"type": "string", "description": "Поисковый запрос (название или исполнитель)"}
    }

    def execute(self, query: str) -> str:
        # Load library from JSON if exists
        lib_path = os.path.join(os.path.dirname(__file__), "..", "..", "data", "music", "library.json")
        if os.path.exists(lib_path):
            try:
                with open(lib_path, "r", encoding="utf-8") as f:
                    library = json.load(f)
            except Exception:
                library = []
        else:
            library = []

        # Normalize query
        q = query.lower().replace('ё', 'е')
        matches = []
        for entry in library:
            title = entry.get("title", "").lower().replace('ё', 'е')
            artist = entry.get("artist", "").lower().replace('ё', 'е')
            if q in title or q in artist:
                matches.append(entry)
        if not matches:
            return f"Трек «{query}» не найден в библиотеке."
        # Return up to 3 matches
        out = []
        for m in matches[:3]:
            out.append(f"Найден: {m['title']} — {m['artist']} (путь: {m['path']})")
        return "\n".join(out)
