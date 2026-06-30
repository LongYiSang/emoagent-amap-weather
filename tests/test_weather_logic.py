import unittest
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import main


class WeatherLogicTest(unittest.TestCase):
    def test_normalize_extensions(self):
        self.assertEqual(main.normalize_extensions("all"), "all")
        self.assertEqual(main.normalize_extensions(" bad "), "base")
        self.assertEqual(main.normalize_extensions(None), "base")

    def test_build_amap_url(self):
        url = main.build_amap_url("KEY", "110101", "all")
        parsed = urlparse(url)
        query = parse_qs(parsed.query)
        self.assertEqual(parsed.scheme, "https")
        self.assertEqual(parsed.netloc, "restapi.amap.com")
        self.assertEqual(query["key"], ["KEY"])
        self.assertEqual(query["city"], ["110101"])
        self.assertEqual(query["extensions"], ["all"])
        self.assertEqual(query["output"], ["JSON"])

    def test_simplify_live_weather(self):
        data = {
            "status": "1",
            "lives": [{
                "province": "北京",
                "city": "东城区",
                "adcode": "110101",
                "weather": "晴",
                "temperature": "25",
                "winddirection": "东",
                "windpower": "≤3",
                "humidity": "40",
                "reporttime": "2026-06-30 10:00:00",
            }],
        }
        result = main.simplify_live_weather(data)
        self.assertEqual(result["mode"], "base")
        self.assertEqual(result["city"], "东城区")
        self.assertEqual(result["temperature_c"], "25")
        self.assertIn("东城区当前天气", result["summary"])

    def test_simplify_forecast_weather(self):
        data = {
            "status": "1",
            "forecasts": [{
                "province": "北京",
                "city": "东城区",
                "adcode": "110101",
                "reporttime": "2026-06-30 08:00:00",
                "casts": [{
                    "date": "2026-06-30",
                    "dayweather": "晴",
                    "nightweather": "多云",
                    "daytemp": "30",
                    "nighttemp": "22",
                    "daywind": "东",
                    "daypower": "≤3",
                }],
            }],
        }
        result = main.simplify_forecast_weather(data)
        self.assertEqual(result["mode"], "all")
        self.assertEqual(len(result["casts"]), 1)
        self.assertIn("天气预报", result["summary"])

    def test_weather_tool_is_emotion_read_only(self):
        spec, _handler = main.plugin._tools["weather"]
        self.assertEqual(spec["scope"], "emotion")
        self.assertEqual(spec["permission"], "read-only")
        self.assertEqual(spec["invocation"], "auto")

    def test_manifest_declares_settings_schema_for_runtime_keys(self):
        manifest = Path(__file__).resolve().parents[1].joinpath("emo_plugin.yaml").read_text(encoding="utf-8")
        for text in [
            "settings:",
            "key: settings",
            "schema:",
            "amap_key:",
            "city_adcode:",
            "extensions:",
            "secret: true",
            "enum_titles:",
        ]:
            self.assertIn(text, manifest)


if __name__ == "__main__":
    unittest.main()
