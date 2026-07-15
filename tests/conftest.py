import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


for key, value in {
    "TENCENT_MAAS_API_KEY": "test-maas-key",
    "AMAP_API_KEY": "test-amap-key",
    "OPENWEATHER_API_KEY": "test-weather-key",
    "TAVILY_API_KEY": "test-tavily-key",
}.items():
    os.environ.setdefault(key, value)
