"""How often the upload form's proposals are right (ADR 0022), on documents whose labels are known.

A field below 90% must not be filled in by itself: move it between FILLED and
OFFERED in frontend/src/components/documents/useFieldSuggestions.ts.

Input: a JSON list of {code, title, category, authority, sensitivity, file}, `file`
being a path this process can read. Titles are printed side by side: whether two
wordings name the same document is for a person to judge.

    docker compose exec ai-service python scripts/34_eval_document_fields.py /path/truth.json
"""
import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import document_fields  # noqa: E402

CHECKED = ("category", "authority")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("truth", type=Path)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--pause", type=float, default=9.0, help="seconds between calls, for free-tier limits")
    args = parser.parse_args()
    documents = json.loads(args.truth.read_text(encoding="utf-8"))[: args.limit]

    proposed = dict.fromkeys(CHECKED, 0)
    right = dict.fromkeys(CHECKED, 0)
    for number, document in enumerate(documents):
        if number:
            time.sleep(args.pause)
        opening = document_fields.read_opening(document["file"], Path(document["file"]).suffix.lower())
        result = document_fields.suggest(opening, document["sensitivity"])
        fields = result["fields"]
        print(f"\n{document['code']}  [{result['model'] or result['reason']}]")
        print(f"  title      {document['title']}\n          -> {fields.get('title', {}).get('value')}")
        for name in CHECKED:
            value = fields.get(name, {}).get("value")
            if value is None:
                continue
            proposed[name] += 1
            right[name] += value == document[name]
            if value != document[name]:
                print(f"  {name:10} {document[name]} -> {value}")
    print()
    for name in CHECKED:
        share = right[name] / proposed[name] if proposed[name] else 0.0
        print(f"{name}: {right[name]}/{proposed[name]} right ({share:.0%}), {len(documents)} documents")


if __name__ == "__main__":
    main()
