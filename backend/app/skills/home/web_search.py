from app.tools.base import BaseTool
import requests
import json

class WebSearchSkill(BaseTool):
    name = "web_search"
    description = "Выполняет поиск в интернете (DuckDuckGo) и возвращает топ‑3 сниппета."
    parameters = {
        "query": {"type": "string", "description": "Поисковый запрос"}
    }

    def execute(self, query: str) -> str:
        # Try DuckDuckGo HTML
        ddg_url = f"https://html.duckduckgo.com/html/?q={requests.utils.quote(query)}"
        try:
            resp = requests.get(ddg_url, timeout=5)
            resp.raise_for_status()
            html = resp.text
            # Simple extraction of result titles and snippets
            # Look for <a class="result__a" ...> and <a class="result__snippet" ...>
            # We'll extract using basic string search
            results = []
            # Find all result blocks
            start = 0
            while True:
                title_start = html.find('<a class="result__a" href="', start)
                if title_start == -1:
                    break
                title_start += len('<a class="result__a" href="')
                title_end = html.find('"', title_start)
                title = html[title_start:title_end]
                # Get snippet
                snippet_start = html.find('<a class="result__snippet"', title_end)
                if snippet_start == -1:
                    break
                snippet_start = html.find('>', snippet_start) + 1
                snippet_end = html.find('</a>', snippet_start)
                snippet = html[snippet_start:snippet_end].replace('<br>', ' ').strip()
                results.append(f"{title}: {snippet}")
                if len(results) >= 3:
                    break
                start = snippet_end
            if results:
                return "\n".join(results[:3])
        except Exception:
            pass

        # Fallback to Wikipedia API
        try:
            api_url = f"https://ru.wikipedia.org/w/api.php?action=query&list=search&srsearch={requests.utils.quote(query)}&utf8=&format=json&language=ru&origin=*
"
            resp = requests.get(api_url, timeout=5)
            resp.raise_for_status()
            data = resp.json()
            if "query" in data and "search" in data["query"]:
                lines = []
                for item in data["query"]["search"][:3]:
                    lines.append(f"{item['title']}: {item['snippet']}")
                return "\n".join(lines)
        except Exception:
            pass

        return f"Не удалось выполнить поиск по запросу «{query}»."
