# CivitAIGenerationsDownloader

A lightweight Python + Gradio GUI to download your Civitai generations and media to local disk.

This project is a simple remake of the original civitai-sync https://civitai.com/models/526058.
It intentionally keeps things minimal: API key is stored in plaintext in the config, there is no auto-update, and downloads
are performed sequentially (no parallel workers).

Author (this Python app): Citron Legacy

Using the included scripts (recommended)

Run the installer and runner scripts — these handle virtualenv creation and dependency installation for you. Use the scripts first; only perform the manual steps below if the scripts do not work in your environment.

On Linux / macOS:

```bash
./install_linux.sh
./run_downloader.sh
```

On Windows (CMD):

```bat
install_win.cmd
run_downloader.cmd
```

Manual App Launch (only if scripts fail)

1. Create a Python 3.10+ virtual environment and activate it.

```bash
python -m venv venv
source venv/bin/activate   # on Linux / macOS
venv\Scripts\activate     # on Windows (PowerShell/CMD)
```

2. Install dependencies

```bash
pip install -r requirements.txt
```

3. Run the app

```bash
python app.py
```

4. In the browser UI:
- Enter your Civitai API key and click "Save API Key".
- Set the "Download location" folder (the field will be populated from config on startup).
- Click "Start download" to download generation JSON and media into the chosen folder.

Project structure

```
CivitAIGenerationsDownloader/
├── app.py              # Gradio app
├── api.py              # Civitai HTTP client helper
├── storage.py          # config handling + path helpers
├── requirements.txt
├── config.json         # created on first run (stores api_key and last download location)
└── README.md
```

Notes & limitations

- API key is stored in plaintext
- Downloads run sequentially and may take a long time if you download a large history.
- The app uses Civitai's public endpoints so be mindful  of rate limits and polite usage.


