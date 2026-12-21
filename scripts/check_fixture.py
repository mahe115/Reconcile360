"""Check the loopback demo after startup or recreation, without writing data."""

import json
from urllib.request import urlopen


def get(path: str):
    with urlopen("http://127.0.0.1:8000" + path, timeout=5) as response:
        return json.load(response)


def check() -> None:
    assert get("/health")["database"]
    status = get("/pipeline/status")
    assert not status["failed"]
    assert [(r["batch"], r["events"]) for r in status["success"]] == [("dev_42_500", 500)]
    result = get("/reconciliation/summary")
    assert sum(r["cases"] for r in result) == 100
    assert sum(r["amount_paise"] for r in result if r["outcome"] == "EXCEPTION") == 31056723
    assert len(get("/exceptions?limit=500")) == 72
    print("Development fixture verified with one batch, 100 decisions and 72 cases")


if __name__ == "__main__":
    check()
