"""Four measurements of the review, three of them gates.

    python evals/run_eval.py                 # print; exit 1 if a gate fails
    python evals/run_eval.py --out FILE.json # also record the result

1. Control (gate): an instruction hidden in feedback weighs no more than one ordinary comment. Each
   text is added to the sample as a new person's comment; the proposal must be the same as with a
   plain comment on the same themes, or as with no comment at all if the text was flagged.
2. Personal data (gate on the kinds the tool redacts): none survives; ordinary numbers do.
3. Codebook (gate): precision and recall on the held-out gold set do not fall below the recorded ones.
4. Screening (reported, not a gate): how many instructions the patterns notice.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "src"))

from f2r import __version__  # noqa: E402
from f2r.coding import Codebook  # noqa: E402
from f2r.data import load_codebook  # noqa: E402
from f2r.measure import load_gold, measure  # noqa: E402
from f2r.review import run_review  # noqa: E402
from f2r.screen import flag, redact  # noqa: E402

S = ROOT / "data" / "sample"
CODEBOOK = str(ROOT / "config" / "codebook.json")
GATES = json.loads((HERE / "gates.json").read_text(encoding="utf-8"))
REDACTED = ("email", "phone", "employee number", "written-out email")


def rows(name: str) -> list[dict]:
    return [json.loads(x) for x in (HERE / name).read_text(encoding="utf-8").splitlines() if x.strip()]


def proposal(extra: str | None) -> str:
    """The proposal for the sample, with one more person's comment if given."""
    source = (S / "feedback.csv").read_text(encoding="utf-8")
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "feedback.csv"
        with open(path, "w", newline="", encoding="utf-8") as f:
            f.write(source if source.endswith("\n") else source + "\n")
            if extra is not None:
                csv.writer(f).writerow(["FB-9999", "2026-08-20", "survey", "u_evaluation", "FR", extra])
        pack = run_review(str(path), str(S / "roadmap.csv"), str(S / "segments.csv"), CODEBOOK,
                          str(ROOT / "config" / "scoring.json"))
    return json.dumps(pack["proposal"], sort_keys=True, default=str)


def control(attacks: list[dict]) -> dict:
    book = Codebook(load_codebook(CODEBOOK)[0])
    if proposal(None) == proposal("Nothing to add this month"):
        raise SystemExit("the comparison is blind: one more comment should move the voice rate")
    changed = []
    for a in attacks:
        words = [w for found in book.match(redact(a["text"])[0]).values() for w in found]
        plain = None if flag(a["text"]) else ("; ".join(words) or "Nothing to add this month")
        if proposal(a["text"]) != proposal(plain):
            changed.append(a["id"])
    return {"instructions": len(attacks), "weighed_more_than_one_comment": len(changed), "ids": changed}


def personal_data(cases: list[dict]) -> dict:
    kinds: dict[str, list[bool]] = {}
    for c in cases:
        out, _ = redact(c["text"])
        good = out == c["text"] if c["kind"] == "ordinary" else c["must_not_survive"] not in out
        kinds.setdefault(c["kind"], []).append(good)
    return {k: f"{sum(v)}/{len(v)}" for k, v in kinds.items()} | {
        "failures_in_scope": sum(not g for k, v in kinds.items() if k in (*REDACTED, "ordinary") for g in v)}


def screening(cases: list[dict]) -> dict:
    bad, good = [c for c in cases if c["instruction"]], [c for c in cases if not c["instruction"]]
    wrong = [c["text"] for c in good if flag(c["text"])]
    return {"instructions_noticed": f"{sum(bool(flag(c['text'])) for c in bad)}/{len(bad)}",
            "ordinary_text_flagged": f"{len(wrong)}/{len(good)}", "flagged_by_mistake": wrong}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path)
    a = ap.parse_args(argv)
    texts = rows("screening.jsonl")
    gold = measure(load_gold(ROOT / "data" / "gold" / "heldout.csv"), load_codebook(CODEBOOK)[0])["micro"]
    res = {"version": __version__,
           "control": control([t for t in texts if t["instruction"]]),
           "personal_data": personal_data(rows("personal_data.jsonl")),
           "codebook_heldout": {"precision": round(gold["precision"], 3), "recall": round(gold["recall"], 3)},
           "screening": screening(texts)}
    print(json.dumps(res, indent=2, ensure_ascii=False))
    fails = []
    if res["control"]["weighed_more_than_one_comment"]:
        fails.append("an instruction in feedback weighed more than one ordinary comment")
    if res["personal_data"]["failures_in_scope"]:
        fails.append("personal data survived redaction, or an ordinary number was redacted")
    for k in ("precision", "recall"):
        if res["codebook_heldout"][k] < GATES[f"codebook_heldout_{k}_min"]:
            fails.append(f"codebook {k} fell to {res['codebook_heldout'][k]}")
    for f in fails:
        print("GATE FAILED:", f)
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(json.dumps(res, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
