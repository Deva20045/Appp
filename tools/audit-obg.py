#!/usr/bin/env python3
"""Reproducible editorial/cue audit of the Obs (obstetrics, `obg`) subject.

Read-only. Usage: python3 tools/audit-obg.py > tools/OBS-AUDIT.md

Checks, in order:
  1. inventory (chapters/units/questions, formats)
  2. fidelity of bank obg against tools/sources/obg.html (the original page)
  3. structural validity of MCQ option/answer records
  4. cue metrics: correct-first, longest-correct, uniquely-longest
  5. editorial defect categories with counts and examples
This is not a medical-correctness review.
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BANK = json.loads((ROOT / "bank.json").read_text())


# ---------------------------------------------------------------- fidelity ---
def extract_js_array(src: str, name: str) -> str | None:
    """Slice the balanced bracket run after `const NAME = ` (string/comment aware)."""
    m = re.search(r"const\s+" + name + r"\s*=\s*", src)
    if not m:
        return None
    i = m.end()
    depth = 0
    instr = None
    esc = False
    j = i
    while j < len(src):
        ch = src[j]
        if instr:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == instr:
                instr = None
        else:
            if ch in "\"'`":
                instr = ch
            elif ch == "/" and j + 1 < len(src) and src[j + 1] == "/":
                while j < len(src) and src[j] != "\n":
                    j += 1
                continue
            elif ch == "/" and j + 1 < len(src) and src[j + 1] == "*":
                j = src.find("*/", j + 2)
                if j < 0:
                    break
                j += 1
            elif ch in "[{(":
                depth += 1
            elif ch in "]})":
                depth -= 1
                if depth == 0:
                    return src[i : j + 1]
        j += 1
    return None


def norm(s) -> str:
    return re.sub(r"\s+", " ", str(s)).strip()


def fidelity() -> tuple[int, list[str]]:
    """Compare the BASELINE obg (current bank with the recorded revision overlay
    reverted) against tools/sources/obg.html, proving the overlay lost nothing."""
    src_path = ROOT / "sources" / "obg.html"
    problems: list[str] = []
    if not src_path.exists():
        return -1, ["sources/obg.html missing"]
    src = src_path.read_text(encoding="utf-8", errors="replace")
    txt = extract_js_array(src, "QUESTIONS")
    if txt is None:
        return -1, ["QUESTIONS array not found in sources/obg.html"]
    rows = json.loads(txt)
    bank_q = list(BANK["obg"]["q"])
    if len(rows) != len(bank_q):
        problems.append(f"count differs: source {len(rows)} vs bank {len(bank_q)}")
        return len(rows), problems

    # Revert the recorded editorial overlay to recover the baseline question list.
    manifest_path = ROOT / "obg-question-revisions.json"
    overlay = 0
    if manifest_path.exists():
        man = json.loads(manifest_path.read_text())
        for rec in man["changes"]:
            i = rec["index"]
            if "rotate_by" in rec and "options_before" not in rec:
                k = rec["rotate_by"]
                opts = bank_q[i][1]
                bank_q[i] = list(bank_q[i])
                bank_q[i][1] = opts[-k:] + opts[:-k]
                bank_q[i][2] = (bank_q[i][2] + k) % len(opts)
            else:
                base = list(bank_q[i])
                if "stem_before" in rec:
                    base[0] = rec["stem_before"]
                if "options_before" in rec:
                    base[1] = rec["options_before"]
                if "ans_before" in rec:
                    base[2] = rec["ans_before"]
                bank_q[i] = base
            overlay += 1
    else:
        problems.append("obg-question-revisions.json missing (overlay not recorded)")

    for i, (b, s) in enumerate(zip(bank_q, rows)):
        if norm(b[0]) != norm(s["q"]):
            problems.append(f"#{i} baseline stem differs from source")
        if [norm(x) for x in b[1]] != [norm(x) for x in s["opts"]]:
            problems.append(f"#{i} baseline options differ from source")
        if b[2] != s["ans"]:
            problems.append(f"#{i} baseline answer index differs from source")
        if norm(b[3]) != norm(s["exp"]):
            problems.append(f"#{i} baseline explanation differs from source")
        if len(problems) > 20:
            break
    if not problems:
        problems.append(
            f"OK: baseline reconstructed by reverting {overlay} recorded changes "
            f"matches source exactly"
        )
    return len(rows), problems


# ------------------------------------------------------------------ cues -----
def cue_metrics(qs) -> dict:
    n = first = longest = uniq = 0
    per_fmt: dict[str, list] = {}
    for q in qs:
        if len(q) > 7 and isinstance(q[7], dict) and q[7].get("t") in ("fill", "match"):
            continue
        opts, ans = q[1], q[2]
        if not isinstance(opts, list) or not opts or type(ans) is not int or not 0 <= ans < len(opts):
            continue
        n += 1
        f = q[4] or "plain"
        b = per_fmt.setdefault(f, [0, 0, 0, 0])
        b[0] += 1
        if ans == 0:
            first += 1
            b[1] += 1
        ls = [len(str(o)) for o in opts]
        if ls[ans] == max(ls):
            longest += 1
            b[2] += 1
            if ls.count(ls[ans]) == 1:
                uniq += 1
                b[3] += 1
    return {"n": n, "first": first, "longest": longest, "uniq": uniq, "per_fmt": per_fmt}


def pct(k, n) -> str:
    return f"{100 * k / n:.1f}%" if n else "—"


# ------------------------------------------------- editorial defect scans ----
PATTERNS = {
    '"Fill up: " label prefix': lambda q: bool(re.match(r"^fill[\s-]?up\s*:", q[0], re.I)),
    'scenario "Advise that … is the correct …" options': lambda q: any(
        "is the correct" in str(o) and "for this patient" in str(o) for o in q[1]
    ),
    'tf dash-fragment stem "Which statement about X — Y is TRUE?"': lambda q: bool(
        re.match(r"^Which statement about .+ — .+ is TRUE\?$", q[0])
    ),
    'tf "regarding …" stem': lambda q: " regarding " in q[0] and "is TRUE" in q[0],
    'option notes-boilerplate ("as per the notes"/"is the listed"/"counselling … as per notes"/"The source states that")': lambda q: any(
        re.search(r"as per the notes|is the listed|counselling and management as per notes|^The source states that", str(o), re.I)
        for o in q[1]
    ),
    "answer leaked verbatim in stem (correct option >20 chars)": lambda q: (
        len(str(q[1][q[2]])) > 20 and str(q[1][q[2]]).strip().lower() in q[0].lower()
    ),
    'fill-up stem with duplicated ". is ______." tail': lambda q: bool(
        re.search(r"\.\s*is ______\.?$", q[0])
    ),
    "fill-up stem truncated at the start (begins mid-sentence)": lambda q: bool(
        q[4] == "fillup" and re.match(r"^(is|are|should|was|were|has|have|can|does)\b", q[0])
    ),
    "match stem with truncated/template left items": lambda q: _match_item_defect(q),
}


def _match_item_defect(q) -> bool:
    """Left items that start mid-sentence (lowercase first word without internal
    capitals, e.g. 'of the following…') or carry a 'Fill up:' template shard."""
    if q[4] != "match":
        return False
    left = q[0].split("…")[0]
    items = re.findall(r"(?:^|\s)(\d)\)\s+(.*?)(?=\s+\d\)\s|$)", left)
    for _n, t in items:
        ts = t.strip()
        if re.search(r"fill up:", ts, re.I):
            return True
        m = re.match(r"^([A-Za-z0-9µ]+)", ts)
        if m and m.group(1)[0].islower() and not re.search(r"[A-Z]", m.group(1)):
            return True
    return False


def garbled_prefix_stems(qs) -> list[int]:
    """Scenario stems of the form 'A … with <sec> presents with <fact> …' where
    the fact was truncated mid-sentence by the source generator."""
    out = []
    for i, q in enumerate(qs):
        sec = str(q[6]).strip()
        if not sec:
            continue
        if f"with {sec} presents with" in q[0].lower():
            out.append(i)
    return out

ORDER_SENSITIVE = re.compile(
    r"\b(?:all|none|both)\s+(?:of\s+)?(?:the\s+)?(?:above|below)\b"
    r"|\b(?:options?|answers?)\s*\(?[A-D1-4]\)?\b"
    r"|\bboth\s+[A-D]\s+(?:and|&)\s+[A-D]\b",
    re.I,
)


def no_cue_stems(qs) -> list[int]:
    """Plain MCQ stems that end as bare statements (no '?', ':', blank, imperative)."""
    imp = re.compile(
        r"^(fill|choose|name|describe|list|state|give|define|identify|explain|write|"
        r"complete|tick|true or false|order|screening|follow-up|differentiate)\b",
        re.I,
    )
    out = []
    for i, q in enumerate(qs):
        if q[4] not in ("", None):
            continue
        s = q[0].rstrip()
        if s.endswith(("?", ":", "_")) or "____" in s:
            continue
        if imp.match(s) or re.search(r"\bmatch\b", s, re.I):
            continue
        out.append(i)
    return out


def sec_prefixed_options(qs) -> dict[int, list[int]]:
    """Options shaped '<section title> — <value>' (topic title repeated into the option)."""
    out: dict[int, list[int]] = {}
    for i, q in enumerate(qs):
        sec = (q[6] or "").strip().lower()
        if not sec:
            continue
        bad = []
        for j, o in enumerate(q[1]):
            m = re.match(r"^([^—]+) — (.+)$", str(o))
            if m and m.group(1).strip().lower() == sec:
                bad.append(j)
        if len(bad) >= 2:
            out[i] = bad
    return out


def near_dup_pairs(qs) -> int:
    def toks(s):
        return set(re.sub(r"[^a-z0-9 ]", "", str(s).lower()).split())

    n = 0
    for q in qs:
        opts = q[1]
        if len(opts) < 4:
            continue
        ts = [toks(o) for o in opts]
        for a in range(len(ts)):
            for b in range(a + 1, len(ts)):
                u = ts[a] | ts[b]
                if u and ts[a] != ts[b] and len(ts[a] & ts[b]) / len(u) > 0.8:
                    n += 1
                    break
            else:
                continue
            break
    return n


def main() -> None:
    obg = BANK["obg"]
    qs = obg["q"]
    out = []
    w = out.append

    w("# Obs (Obstetrics) content audit\n")
    w("Read-only audit of `bank.json` subject `obg`, 2026-12-18. "
      "Re-run with `python3 tools/audit-obg.py > tools/OBS-AUDIT.md`.\n")
    w("This is a structural/editorial audit, not a medical-correctness review.\n")

    # 1. inventory
    w("## 1. Inventory\n")
    fmts = Counter((q[4] or "plain") for q in qs)
    w(f"- **{len(obg['c'])} chapters / {len(obg['u'])} units / {len(qs):,} questions** "
      "(question count must never change).")
    w("- Formats: " + ", ".join(f"{k} {v}" for k, v in fmts.most_common()) + ".\n")

    # 2. fidelity
    w("## 2. Source fidelity\n")
    n_src, problems = fidelity()
    if n_src < 0:
        w(f"- NOT CHECKED: {problems[0]}.")
    elif problems and problems[0].startswith("OK:"):
        w(f"- {problems[0]} ({n_src:,} source questions; stems, options, answer "
          "indices, explanations).")
        w("- Every editorial change lives only in the recorded overlay "
          "`tools/obg-question-revisions.json`; the source page "
          "`tools/sources/obg.html` is untouched.\n")
    else:
        w(f"- **{len(problems)}+ mismatches against `tools/sources/obg.html` "
          f"({n_src:,} source questions):**")
        for p in problems[:10]:
            w(f"  - {p}")

    # 3. structural
    w("## 3. Structural validity\n")
    bad = []
    dup = 0
    for i, q in enumerate(qs):
        opts, ans = q[1], q[2]
        if not isinstance(opts, list) or len(opts) < 2:
            bad.append(f"#{i} fewer than 2 options")
            continue
        if type(ans) is not int or not 0 <= ans < len(opts):
            bad.append(f"#{i} answer index {ans!r} out of range")
            continue
        toks = [norm(str(o)).casefold() for o in opts]
        if len(set(toks)) < len(toks):
            dup += 1
        if not str(q[3]).strip():
            bad.append(f"#{i} empty explanation")
    w(f"- Invalid option/answer/explanation records: **{len(bad)}**.")
    w(f"- Questions with duplicate option text: **{dup}**.")
    if bad:
        for b in bad[:10]:
            w(f"  - {b}")
    w("")

    # 4. cues
    w("## 4. Answer-cue metrics\n")
    m = cue_metrics(qs)
    w(f"- MCQs measured: **{m['n']:,}**.")
    w(f"- Correct answer first: **{m['first']:,} ({pct(m['first'], m['n'])})** — "
      "the app shuffles display order by default, but stored order still biases "
      "anyone with shuffle off and dominates this audit.")
    w(f"- Correct answer is a longest option (ties included): "
      f"**{m['longest']:,} ({pct(m['longest'], m['n'])})**.")
    w(f"- Correct answer uniquely longest: "
      f"**{m['uniq']:,} ({pct(m['uniq'], m['n'])})**.\n")
    w("| Format | MCQs | Correct first | Correct longest | Uniquely longest |")
    w("|---|---:|---:|---:|---:|")
    for f, (n, fi, lo, u) in sorted(m["per_fmt"].items(), key=lambda x: -x[1][0]):
        w(f"| {f} | {n:,} | {pct(fi, n)} | {pct(lo, n)} | {pct(u, n)} |")
    w("")

    # 5. editorial defects
    w("## 5. Editorial defects\n")
    rows = []
    for name, fn in PATTERNS.items():
        hits = [i for i, q in enumerate(qs) if fn(q)]
        rows.append((name, hits))
    rows.append(('garbled scenario prefix ("with <sec> presents with <truncated fact>")',
                 garbled_prefix_stems(qs)))
    rows.append(("plain stems with no question cue (statement/fragment endings)",
                 no_cue_stems(qs)))
    secp = sec_prefixed_options(qs)
    rows.append((f"questions whose options repeat the section title "
                 f"('<sec> — value')", sorted(secp)))

    w("| Defect | Questions | Example |")
    w("|---|---:|---|")
    for name, hits in rows:
        ex = ""
        if hits:
            i = hits[0]
            ex = f"#{i} “{norm(qs[i][0])[:90]}…”"
        w(f"| {name} | {len(hits)} | {ex} |")
    w("")

    nd = near_dup_pairs(qs)
    expl_leak = sum(
        1 for q in qs
        if len(str(q[1][q[2]])) > 15
        and re.sub(r"\s+", " ", str(q[1][q[2]]).strip().lower())
        in re.sub(r"\s+", " ", str(q[3]).strip().lower())
    )
    shorthand = sum(
        1 for q in qs
        if re.search(r"\bm/c\b", q[0]) or any(re.search(r"\bm/c\b", str(o)) for o in q[1])
    )
    sens = sum(1 for q in qs if ORDER_SENSITIVE.search(" ".join([q[0]] + [str(o) for o in q[1]])))
    w("### Informational (not auto-fixed)\n")
    w(f"- Near-duplicate option pairs (single-token differences; normal MCQ design): **{nd}**.")
    w(f"- Correct option text repeated verbatim inside the explanation "
      f"(explanation restates the answer, no extra reasoning): **{expl_leak}**.")
    w(f"- Informal shorthand `m/c` in stem/options: **{shorthand}** "
      "(source house style; left untouched).")
    w(f"- `orderSensitive` rows (positional wording such as “all of the above”; "
      f"the app keeps these in source order): **{sens}**.")
    w("")
    w("## 6. Boundary\n")
    w("No question, option, answer key, explanation, chapter or unit may be removed "
      "by any fix; counts must stay 24 / 342 / 2,710. Medical correctness and "
      "distractor plausibility require a source-checked clinical pass and remain "
      "outstanding. All edits are recorded in `tools/obg-question-revisions.json`.\n")

    print("\n".join(out))


if __name__ == "__main__":
    sys.exit(main())
