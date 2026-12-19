"""Write sample files into PALMIMO_DATA_DIR on every start and report what survived."""

import json
import os
import tempfile
import time
import uuid
from datetime import datetime
from pathlib import Path

APP_VERSION = 1


def write_json(path: Path, data: object, mode: int = 0o640) -> None:
    """Write atomically, as an app that keeps state should; chmod before the rename."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as file:
        json.dump(data, file, ensure_ascii=False, indent=2)
        file.write("\n")
        os.fchmod(file.fileno(), mode)
    os.replace(file.name, path)


data = os.environ.get("PALMIMO_DATA_DIR")
print(f"app={os.environ.get('PALMIMO_APP_ID')} version={APP_VERSION} PALMIMO_DATA_DIR={data!r}", flush=True)
if not data:
    raise SystemExit("PALMIMO_DATA_DIR is not set")

root = Path(data)
state_path = root / "state.json"
state = json.loads(state_path.read_text()) if state_path.exists() else {"boots": 0, "versions": []}
state["boots"] += 1
state["versions"].append(APP_VERSION)
write_json(state_path, state)
print(f"boots={state['boots']} versions={state['versions']}", flush=True)

profiles = root / "profiles"
if not profiles.exists():
    for name in ("展示ブース", "受付"):
        profile_id = str(uuid.uuid4())
        write_json(
            profiles / f"{profile_id}.json",
            {
                "id": profile_id,
                "name": name,
                "persona": "あなたはパルミーモ。来場者に明るく話しかけます。",
                "knowledge": "見どころは 3 つあります。\n1. 歩くデモ\n2. 顔の表示と会話\n3. アプリを入れる体験",
                "conversation_engine": {"type": "pipeline", "llm": "gemini/gemini-flash"},
            },
        )

write_json(root / "settings.json", {"revision": state["boots"], "speaker_volume": 70, "autostart": False})
write_json(root / "private.json", {"note": "0600 で書いたので Portal からは読めない"}, mode=0o600)

log = root / "logs" / "events.jsonl"
log.parent.mkdir(exist_ok=True)
with log.open("a", encoding="utf-8") as file:
    for index in range(400):
        event = {"at": datetime.now().isoformat(), "boot": state["boots"], "seq": index, "text": "来場者が手を振りました" * 4}
        file.write(json.dumps(event, ensure_ascii=False) + "\n")
log.chmod(0o640)
print(f"events.jsonl={log.stat().st_size} bytes", flush=True)

while True:
    time.sleep(60)
