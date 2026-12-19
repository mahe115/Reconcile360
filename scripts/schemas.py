"""Cache the public Microsoft JSON schemas needed for offline PBIR validation."""

import concurrent.futures
import json
from pathlib import Path
from urllib.parse import urljoin
from urllib.request import urlopen

root = "https://developer.microsoft.com/json-schemas/fabric/"
folder = Path("artifacts/schemas")
folder.mkdir(exist_ok=True, parents=True)
queue = {
    root + "item/" + s + "/schema.json"
    for s in ["report/definitionProperties/2.0.0", "semanticModel/definitionProperties/1.0.0"]
    + [
        "report/definition/" + v
        for v in [
            "versionMetadata/1.0.0",
            "report/2.1.0",
            "pagesMetadata/1.0.0",
            "page/2.0.0",
            "visualContainer/2.1.0",
        ]
    ]
}
queue.add(root + "pbip/pbipProperties/1.0.0/schema.json")


def fetch(url):
    if not url.startswith(root):
        raise ValueError(url)
    f = folder / url[len(root) :].removeprefix("item/").replace("/", "_")
    if not f.exists():
        try:
            raw = urlopen(url, timeout=20).read()
            json.loads(raw)
            f.write_bytes(raw)
        except Exception as exc:
            print(url, str(exc))
            return []
    import re

    return [
        urljoin(url, v.split("#")[0])
        for v in re.findall(r'"\$ref"\s*:\s*"([^"]+)"', f.read_text(encoding="utf8"))
        if not v.startswith("#")
    ]


seen = set()
with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
    while queue:
        seen.update(queue)
        queue = set().union(*pool.map(fetch, queue)) - seen
print("cached", len(list(folder.glob("*"))))
