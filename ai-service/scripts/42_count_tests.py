"""Count the automated tests by component and file from the last run's own reports.

    python ai-service/scripts/42_count_tests.py REPORTS_DIR     (ai.xml of pytest, frontend.json of vitest)
Java reports are read from backend/*/target/surefire-reports.
"""
import glob
import json
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

root, reports = Path(__file__).resolve().parents[2], Path(sys.argv[1])
rows = []
for f in glob.glob(str(root / "backend/*/target/surefire-reports/TEST-*.xml")):
    s = ET.parse(f).getroot()
    bad = int(s.get("failures")) + int(s.get("errors"))
    rows.append([Path(f).parts[-4], s.get("name").split(".")[-1], int(s.get("tests")), bad, int(s.get("skipped")), float(s.get("time"))])
count, bad, took = Counter(), Counter(), Counter()
for c in ET.parse(reports / "ai.xml").getroot().iter("testcase"):
    name = c.get("classname").split(".")[1]
    count[name] += 1; took[name] += float(c.get("time"))
    bad[name] += any(x.tag in ("failure", "error") for x in c)
rows += [["ai-service", n, count[n], bad[n], 0, took[n]] for n in sorted(count)]
for t in json.loads((reports / "frontend.json").read_text(encoding="utf-8"))["testResults"]:
    a = t["assertionResults"]
    rows.append(["frontend", Path(t["name"]).name, len(a), sum(x["status"] == "failed" for x in a), 0, (t["endTime"] - t["startTime"]) / 1000])
total = Counter()
for r in rows:
    total[r[0]] += r[2]
out = root / "ai-service/data/eval/results/automated_tests.json"
out.write_text(json.dumps({"total": sum(total.values()), "failed": sum(r[3] for r in rows), "by_component": total, "files": rows}, ensure_ascii=False, indent=1), encoding="utf-8")
print(sum(total.values()), sum(r[3] for r in rows), sum(r[4] for r in rows), dict(total), len(rows), "files")
