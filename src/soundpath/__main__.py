"""python -m soundpath <scene.json> [--json]"""

import json
import sys

from .hints import SceneObject, generate


def main(argv: list[str]) -> int:
    if not argv:
        print("usage: python -m soundpath <scene.json> [--json]", file=sys.stderr)
        return 2
    with open(argv[0], encoding="utf-8") as f:
        scene = json.load(f)
    hints = generate(SceneObject.from_dict(o) for o in scene["objects"])
    if "--json" in argv:
        print(json.dumps([h.to_dict() for h in hints], ensure_ascii=False, indent=2))
    else:
        for h in hints:
            print(("⚠ " if h.priority == "danger" else "") + h.text)
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main(sys.argv[1:]))
