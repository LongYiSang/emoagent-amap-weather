import json
import urllib.parse
import urllib.request
from typing import Any

from emoagent_plugin import Plugin, tool

plugin = Plugin()

SETTINGS_KEY = "settings"
AMAP_WEATHER_URL = "https://restapi.amap.com/v3/weather/weatherInfo"


class PluginConfigError(RuntimeError):
    pass


def normalize_extensions(value: Any) -> str:
    text = str(value or "base").strip().lower()
    if text not in {"base", "all"}:
        return "base"
    return text


def require_non_empty(value: Any, name: str) -> str:
    text = str(value or "").strip()
    if not text:
        raise PluginConfigError(f"Amap Weather setting {name!r} is required")
    return text


async def load_settings(ctx) -> dict[str, str]:
    resp = await ctx.kv_get(SETTINGS_KEY)
    if not isinstance(resp, dict) or not resp.get("found"):
        raise PluginConfigError(
            "Amap Weather plugin is not configured. "
            "Open the plugin settings page and fill amap_key and city_adcode."
        )

    value = resp.get("value")
    if not isinstance(value, dict):
        raise PluginConfigError("Amap Weather settings must be a JSON object")

    return {
        "amap_key": require_non_empty(value.get("amap_key"), "amap_key"),
        "city_adcode": require_non_empty(value.get("city_adcode"), "city_adcode"),
        "extensions": normalize_extensions(value.get("extensions")),
    }


def build_amap_url(amap_key: str, city_adcode: str, extensions: str) -> str:
    query = urllib.parse.urlencode({
        "key": amap_key,
        "city": city_adcode,
        "extensions": normalize_extensions(extensions),
        "output": "JSON",
    })
    return f"{AMAP_WEATHER_URL}?{query}"


def fetch_amap_weather(amap_key: str, city_adcode: str, extensions: str) -> dict[str, Any]:
    url = build_amap_url(amap_key, city_adcode, extensions)
    req = urllib.request.Request(url, headers={"User-Agent": "emoagent-amap-weather/0.1.2"})
    with urllib.request.urlopen(req, timeout=5) as resp:
        raw = resp.read().decode("utf-8")
    data = json.loads(raw)
    if str(data.get("status")) != "1":
        raise RuntimeError(f"Amap weather API failed: {data.get('info')} ({data.get('infocode')})")
    return data


def simplify_live_weather(data: dict[str, Any]) -> dict[str, Any]:
    lives = data.get("lives") or []
    if not lives:
        raise RuntimeError("Amap weather API returned no live weather data")
    live = lives[0]
    summary = (
        f"{live.get('province', '')}{live.get('city', '')}当前天气："
        f"{live.get('weather', '')}，{live.get('temperature', '')}℃，"
        f"{live.get('winddirection', '')}风{live.get('windpower', '')}级，"
        f"湿度{live.get('humidity', '')}%，发布时间{live.get('reporttime', '')}。"
    )
    return {
        "mode": "base",
        "province": live.get("province", ""),
        "city": live.get("city", ""),
        "adcode": live.get("adcode", ""),
        "weather": live.get("weather", ""),
        "temperature_c": live.get("temperature", ""),
        "winddirection": live.get("winddirection", ""),
        "windpower": live.get("windpower", ""),
        "humidity": live.get("humidity", ""),
        "reporttime": live.get("reporttime", ""),
        "summary": summary,
    }


def simplify_forecast_weather(data: dict[str, Any]) -> dict[str, Any]:
    forecasts = data.get("forecasts") or []
    if not forecasts:
        raise RuntimeError("Amap weather API returned no forecast weather data")
    forecast = forecasts[0]
    casts = forecast.get("casts") or []

    lines = []
    for item in casts:
        lines.append(
            f"{item.get('date', '')}：白天{item.get('dayweather', '')} "
            f"{item.get('daytemp', '')}℃，夜间{item.get('nightweather', '')} "
            f"{item.get('nighttemp', '')}℃，白天{item.get('daywind', '')}风"
            f"{item.get('daypower', '')}级。"
        )

    return {
        "mode": "all",
        "province": forecast.get("province", ""),
        "city": forecast.get("city", ""),
        "adcode": forecast.get("adcode", ""),
        "reporttime": forecast.get("reporttime", ""),
        "casts": casts,
        "summary": f"{forecast.get('city', '')}天气预报：" + "；".join(lines),
    }


def simplify_weather(data: dict[str, Any], extensions: str) -> dict[str, Any]:
    if normalize_extensions(extensions) == "all":
        return simplify_forecast_weather(data)
    return simplify_live_weather(data)


@tool(
    "weather",
    description=(
        "查询 Amap Weather 插件设置中配置地区的天气。"
        "当用户询问当前天气、气温、湿度、风力、今天是否适合出门、或未来几天天气时调用。"
        "参数 extensions=base 查询实时天气；extensions=all 查询未来天气预报。"
    ),
    parameters={
        "type": "object",
        "properties": {
            "extensions": {
                "type": "string",
                "enum": ["base", "all"],
                "description": "base 查询实时天气；all 查询未来天气预报。未传时使用插件设置里的默认值。",
            }
        },
        "additionalProperties": False,
    },
    scope="emotion",
    permission="read-only",
    invocation_policy="auto",
)
async def weather(input_data, ctx):
    settings = await load_settings(ctx)
    extensions = normalize_extensions(input_data.get("extensions") or settings.get("extensions"))
    data = fetch_amap_weather(settings["amap_key"], settings["city_adcode"], extensions)
    simplified = simplify_weather(data, extensions)
    return {
        "ok": True,
        "source": "amap",
        "city_adcode": settings["city_adcode"],
        "extensions": extensions,
        "weather": simplified,
    }


if __name__ == "__main__":
    plugin.run_stdio()
