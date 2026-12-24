import os
from typing import List
from .home.weather import WeatherSkill
from .home.web_search import WebSearchSkill
from .home.music import MusicSkill
from .home.movie import MovieSkill
from .home.timer import TimerSkill
from .home.memory import MemorySkill

def get_skills(profile: str = None) -> List:
    profile = profile or os.getenv("AGENT_PROFILE", "home")
    if profile == "dev":
        from app.tools import ALL_TOOLS
        return ALL_TOOLS
    return [
        WeatherSkill(),
        WebSearchSkill(),
        MusicSkill(),
        MovieSkill(),
        TimerSkill(),
        MemorySkill(),
    ]

def get_skill_schema(skill):
    return {
        "type": "function",
        "function": {
            "name": skill.name,
            "description": skill.description,
            "parameters": skill.parameters,
        },
    }

def get_skills_schema(profile: str = None):
    return [get_skill_schema(skill) for skill in get_skills(profile)]

def get_skill_by_name(name: str, profile: str = None):
    for skill in get_skills(profile):
        if skill.name == name:
            return skill
    return None

def get_tool(name: str, profile: str = None):
    return get_skill_by_name(name, profile)

def tools_to_prompt(profile: str = None):
    lines = []
    for skill in get_skills(profile):
        params_desc = str(skill.parameters)
        lines.append(f"- {skill.name}: {skill.description}\n  Parameters: {params_desc}")
    return "\n".join(lines)
