from app.tools.base import BaseTool
import requests

class WeatherSkill(BaseTool):
    name = "get_weather"
    description = "Получить погоду для города за указанное количество дней."
    parameters = {
        "city": {"type": "string", "description": "Город, например, Магнитогорск"},
        "days": {"type": "integer", "description": "Количество дней (1‑7), по умолчанию 3"}
    }

    def execute(self, city: str, days: int = 3) -> str:
        # Get coordinates
        geocode_url = f"https://geocoding-api.open-meteo.com/v1/search?name={city}&count=1&language=ru&format=json"
        try:
            geo_resp = requests.get(geocode_url, timeout=5)
            geo_resp.raise_for_status()
            data = geo_resp.json()
            if not data["results"]:
                return f"Не удалось найти город {city}."
            lat = data["results"][0]["latitude"]
            lon = data["results"][0]["longitude"]
        except Exception:
            return f"Ошибка получения координат для {city}."

        # Get forecast
        forecast_url = (
            f"https://api.open-meteo.com/v1/forecast?"
            f"latitude={lat}&longitude={lon}&daily=temperature_2m_max,temperature_2m_min,weather_code,precipitation_probability_max&forecast_days={days}&timezone=auto"
        )
        try:
            forecast_resp = requests.get(forecast_url, timeout=5)
            forecast_resp.raise_for_status()
            forecast = forecast_resp.json()
            daily = forecast["daily"]
            lines = []
            for i in range(days):
                date = daily["time"][i]
                t_max = daily["temperature_2m_max"][i]
                t_min = daily["temperature_2m_min"][i]
                code = daily["weather_code"][i]
                # Simple mapping of weather_code to Russian description
                weather_desc = {
                    0: "ясно",
                    1: "малооблачно",
                    2: "облачно",
                    3: "пасмурно",
                    45: "туман",
                    48: "туман",
                    51: "дождь",
                    53: "дождь",
                    55: "дождь",
                    56: "дождь со снегом",
                    57: "дождь со снегом",
                    61: "дождь",
                    63: "дождь",
                    65: "дождь",
                    66: "дождь со снегом",
                    67: "дождь со снегом",
                    71: "снег",
                    73: "снег",
                    75: "снег",
                    77: "снег",
                    80: "дождь",
                    81: "дождь",
                    82: "дождь",
                    85: "дождь со снегом",
                    86: "дождь со снегом",
                    95: "гроза",
                    96: "гроза",
                    99: "гроза",
                }.get(code, "неизвестно")
                lines.append(f"{date}: {t_min}…{t_max}°C, {weather_desc}")
            return " | ".join(lines)
        except Exception:
            return f"Ошибка получения прогноза погоды."
