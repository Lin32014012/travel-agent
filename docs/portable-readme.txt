Travel Assistant - Windows Portable Edition
===========================================

First run
---------

1. Double-click TravelAssistant.exe.
2. The app creates a .env file in this folder and reports which API keys are missing.
3. Open .env in Notepad and fill in the Tencent MaaS, Amap, OpenWeather and Tavily API keys.
4. Save the file and start TravelAssistant.exe again.

Moving to another computer
--------------------------

- Copy the entire TravelAssistant folder. Do not copy only the EXE.
- .env contains real secrets. Transfer it only through a trusted private channel.
- data\travel.db contains local history. A new computer creates a new device identity, so old history is not shown automatically.
- The app needs internet access and local port 8000.

Important files
---------------

- TravelAssistant.exe: application entry point
- .env: API configuration, created on first run
- .env.example: configuration template
- data\travel.db: local history database, created on first run
- _internal: bundled runtime dependencies; do not delete

Troubleshooting
---------------

- Missing API key: make sure .env no longer contains your_xxx placeholder values.
- API startup failed: close other programs using port 8000 and try again.
- Antivirus scan: the portable EXE is unsigned, so the first scan may take a moment.
