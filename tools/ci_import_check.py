"""CI: import every module this expansion touches and fail loudly if one of them breaks.
Run from the repository root. Uses dummy env values; it never contacts Telegram or MongoDB."""
import importlib
import os
import sys

os.environ.setdefault("BOT_TOKEN", "000000:ci-dummy")
os.environ.setdefault("MONGODB_URI", "mongodb://localhost:27017")
os.environ.setdefault("HMAC_SECRET", "ci-only-dummy-secret-not-used-in-production-000")
os.environ.setdefault("OWNER_ID", "1")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

MODULES = [
    "config", "security", "i18n", "locale_infinite", "data_infinite_world",
    "service_visual", "database", "service_infinite_world", "ui", "handlers_infinite_world",
]


def main() -> int:
    bad = []
    for name in MODULES:
        try:
            importlib.import_module(name)
            print("OK   ", name)
        except Exception as exc:  # noqa: BLE001 - CI needs the reason, whatever it is
            bad.append((name, exc))
            print("FAIL ", name, type(exc).__name__, exc)
    if bad:
        print("\n%d module(s) failed to import" % len(bad))
        return 1
    print("\nall %d modules import cleanly" % len(MODULES))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
