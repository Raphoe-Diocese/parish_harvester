"""One-off: free Gemini alone reads each newsletter (one retry), same question and checks as scripts/whats_on_auto.py."""
import json
import sys
from pathlib import Path

sys.path[:0] = [".", "scripts"]
import whats_on_auto as auto

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
newsletters = auto.read_newsletters(Path("trial/week3"), json.loads(Path("trial/week3/issues.json").read_text()))
readers = auto.reader.Readers()
if not readers.gemini or readers.groq:
    raise SystemExit("Needs the Gemini key only")
answers, calls = {}, {}
for name, (lines, issue) in newsletters.items():
    print(f"{name}: {len(lines)} lines", flush=True)
    answers[name], calls[name] = auto.read_alone(readers, lines, issue, False)
    (out / "gemini_answers.json").write_text(json.dumps({"answers": answers, "calls": calls}, ensure_ascii=False, indent=1))
print(sum(a is not None for a in answers.values()), "of", len(newsletters), "read")
