#!/usr/bin/env python3
"""Test and benchmark the ibm-ce-client-deck skill with IBM Bob.

  python3 bench.py selftest                         # no Bob needed: checks scripts, grader and controls
  python3 bench.py list                             # list cases
  python3 bench.py run                              # run every case through `bob run`, grade, report
  python3 bench.py run --cases 01 03 --repeat 3     # subset, 3 repetitions each (variance)
  python3 bench.py run --manual                     # you drive Bob IDE yourself; the harness grades
  python3 bench.py run --dry-run                    # use fake_bob.py to test the harness offline
  python3 bench.py grade --case 01 --pptx path/to/deck.pptx [--workspace dir]

Results go to results/<timestamp>/ : report.md, report.json, and per-run folders with the
workspace, Bob's output log and the rendered contact sheet.

Bob is invoked as (override with --bob-cmd, placeholders {workspace} {prompt} {max_turns} {max_cost}):
  bob run --format json --workspace {workspace} --trust --accept-license --max-turns {max_turns} {prompt}
Follow-up turns add `--resume <task-id|latest>`. `bob run` needs BOB_API_KEY in the environment.
"""
import argparse
import datetime as dt
import glob
import json
import os
import shlex
import shutil
import statistics
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_SKILL = os.path.normpath(os.path.join(HERE, "..", "ibm-ce-client-deck"))
SKILL_NAME = "ibm-ce-client-deck"
DEFAULT_CMD = ("bob run --format json --workspace {workspace} --trust --accept-license "
               "--max-turns {max_turns} {prompt}")
FOLLOW_CMD = ("bob run --format json --workspace {workspace} --trust --accept-license "
              "--max-turns {max_turns} --resume {task} {prompt}")

sys.path.insert(0, HERE)
from grader import find_decks, grade_deck  # noqa: E402


# ------------------------------------------------------------------ cases
def load_cases(selected=None):
    cases = []
    for path in sorted(glob.glob(os.path.join(HERE, "cases", "*", "case.json"))):
        with open(path, encoding="utf-8") as f:
            c = json.load(f)
        c["_dir"] = os.path.dirname(path)
        c.setdefault("id", os.path.basename(c["_dir"]))
        if selected and not any(c["id"].startswith(s) for s in selected):
            continue
        cases.append(c)
    return cases


def prepare_workspace(case, root, skill_dir, use_global):
    ws = os.path.join(root, "workspace")
    os.makedirs(ws, exist_ok=True)
    if case.get("inputs"):
        os.makedirs(os.path.join(ws, "inputs"), exist_ok=True)
    for rel in case.get("inputs", []):
        if rel.startswith("@skill/"):          # e.g. the templates, taken from the skill under test
            src = os.path.join(skill_dir, rel[len("@skill/"):])
        else:
            src = os.path.normpath(os.path.join(case["_dir"], rel))
        shutil.copy2(src, os.path.join(ws, "inputs", os.path.basename(rel)))
    if not use_global:
        dest = os.path.join(ws, ".bob", "skills", SKILL_NAME)
        shutil.copytree(skill_dir, dest, ignore=shutil.ignore_patterns("__pycache__", "*_render", "*.pyc"))
    return ws


# ------------------------------------------------------------------ bob
def _argv(template, **kw):
    out = []
    toks = template if isinstance(template, list) else shlex.split(template, posix=(os.name != "nt"))
    for tok in toks:
        if tok == "{prompt}":
            out.append(kw["prompt"])
        else:
            out.append(tok.format(**kw))
    return out


def _task_id(stdout):
    """Best-effort: find a task id in Bob's JSON output."""
    def walk(o):
        if isinstance(o, dict):
            for k in ("task_id", "taskId", "taskID"):
                if isinstance(o.get(k), str):
                    return o[k]
            for v in o.values():
                r = walk(v)
                if r:
                    return r
        elif isinstance(o, list):
            for v in o:
                r = walk(v)
                if r:
                    return r
        return None
    for chunk in (stdout, *stdout.splitlines()):
        try:
            r = walk(json.loads(chunk))
            if r:
                return r
        except Exception:  # noqa: BLE001
            continue
    return None


def _cost(stdout):
    total = 0.0
    found = False
    for line in [stdout, *stdout.splitlines()]:
        try:
            o = json.loads(line)
        except Exception:  # noqa: BLE001
            continue
        stack = [o]
        while stack:
            x = stack.pop()
            if isinstance(x, dict):
                for k, v in x.items():
                    if k.lower() in ("cost", "total_cost", "bobcoins", "totalcost") and isinstance(v, (int, float)):
                        total = max(total, float(v))
                        found = True
                    elif isinstance(v, (dict, list)):
                        stack.append(v)
            elif isinstance(x, list):
                stack.extend(x)
    return total if found else None


def run_bob(case, ws, args, log):
    turns = [case["prompt"]] + case.get("followups", [])
    started = time.time()
    task = None
    stdout_all = ""
    for i, prompt in enumerate(turns):
        tmpl = args.bob_cmd if i == 0 else args.bob_followup_cmd
        argv = _argv(tmpl, workspace=ws, prompt=prompt, max_turns=case.get("max_turns", args.max_turns),
                     max_cost=args.max_cost, task=task or "latest")
        log.write(f"\n$ {' '.join(shlex.quote(a) for a in argv[:-1])} <prompt {i + 1}/{len(turns)}>\n")
        log.flush()
        try:
            p = subprocess.run(argv, cwd=ws, capture_output=True, text=True,
                               timeout=case.get("timeout_sec", args.timeout))
            out, err, code = p.stdout, p.stderr, p.returncode
        except subprocess.TimeoutExpired as e:
            out, err, code = (e.stdout or b"").decode() if isinstance(e.stdout, bytes) else (e.stdout or ""), \
                "TIMEOUT", -1
        except FileNotFoundError:
            raise SystemExit(f"cannot run {argv[0]!r}. Is Bob Shell installed and on PATH? (or use --manual / --dry-run)")
        log.write(out + "\n--- stderr ---\n" + (err or "") + f"\n--- exit {code} ---\n")
        log.flush()
        stdout_all += out + "\n" + (err or "")
        task = _task_id(out) or task
        if code != 0:
            break
    return {"seconds": round(time.time() - started, 1), "exit": code, "cost": _cost(stdout_all), "log": stdout_all}


def run_manual(case, ws):
    turns = [case["prompt"]] + case.get("followups", [])
    print("\n" + "=" * 78)
    print(f"CASE {case['id']}: open this folder in Bob IDE (File > Open Folder), use Agent/Code mode:")
    print(f"   {ws}")
    started = time.time()
    for i, t in enumerate(turns, 1):
        print(f"\n--- send message {i}/{len(turns)} to Bob (copy everything between the lines) ---")
        print(t)
        print("--- end of message ---")
        input("Press Enter when Bob has finished this message... ")
    return {"seconds": round(time.time() - started, 1), "exit": 0, "cost": None, "log": "(manual run)"}


# ------------------------------------------------------------------ reporting
def write_report(out_dir, results):
    with open(os.path.join(out_dir, "report.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False, default=str)
    by_case = {}
    for r in results:
        by_case.setdefault(r["case"], []).append(r)
    lines = [f"# ibm-ce-client-deck benchmark — {os.path.basename(out_dir)}", ""]
    total = len(results)
    passed = sum(1 for r in results if r["grade"]["pass"])
    summary = (f"**{passed}/{total} runs passed** · mean score "
               f"{statistics.mean(r['grade']['score'] for r in results):.1f}") if results else "no runs"
    lines += [summary, ""]
    lines += ["| Case | Runs | Pass rate | Mean score | Min | Std dev | Mean time (s) | Mean cost |",
              "|---|---|---|---|---|---|---|---|"]
    for cid, rs in by_case.items():
        sc = [r["grade"]["score"] for r in rs]
        costs = [r["run"]["cost"] for r in rs if r["run"].get("cost") is not None]
        cost_s = f"{statistics.mean(costs):.2f}" if costs else "–"
        lines.append(f"| {cid} | {len(rs)} | {sum(r['grade']['pass'] for r in rs)}/{len(rs)} | "
                     f"{statistics.mean(sc):.1f} | {min(sc):.1f} | {statistics.pstdev(sc):.1f} | "
                     f"{statistics.mean(r['run']['seconds'] for r in rs):.0f} | {cost_s} |")
    lines.append("")
    for r in results:
        g = r["grade"]
        lines += [f"## {r['case']} · run {r['rep']} · {'PASS' if g['pass'] else 'FAIL'} · {g['score']}/100", ""]
        if r.get("deck"):
            lines.append(f"Deck: `{os.path.relpath(r['deck'], out_dir)}` ({r.get('slides', '?')} slides)")
        if g["critical"]:
            lines += ["", "**Critical:**"] + [f"- {c}" for c in g["critical"]]
        lines += ["", "| Part | Score | Detail |", "|---|---|---|"]
        for k, p in g["parts"].items():
            lines.append(f"| {k} | {p['score']}/{p['max']} | {p['detail']} |")
        if g["notes"]:
            lines += [""] + [f"- {n}" for n in g["notes"]]
        if r.get("titles"):
            lines += ["", "<details><summary>Slide titles</summary>", ""] + \
                     [f"{i}. {t}" for i, t in enumerate(r["titles"], 1)] + ["", "</details>"]
        contact = (r.get("render") or {}).get("contact")
        if contact and os.path.exists(contact):
            lines += ["", f"![contact sheet]({os.path.relpath(contact, out_dir)})"]
        lines.append("")
    with open(os.path.join(out_dir, "report.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    return os.path.join(out_dir, "report.md")


# ------------------------------------------------------------------ commands
def cmd_list(args):
    for c in load_cases():
        turns = 1 + len(c.get("followups", []))
        print(f"{c['id']:28} turns={turns}  {c.get('description', '')}")


def cmd_run(args):
    skill_dir = os.path.abspath(args.skill)
    if not os.path.exists(os.path.join(skill_dir, "SKILL.md")):
        raise SystemExit(f"no SKILL.md in {skill_dir} (use --skill)")
    if args.dry_run:
        fake = os.path.join(HERE, "fake_bob.py")
        # argv lists (not strings) so paths with spaces work on every OS
        args.bob_cmd = [sys.executable, fake, "run", "--workspace", "{workspace}", "{prompt}"]
        args.bob_followup_cmd = [sys.executable, fake, "run", "--workspace", "{workspace}", "--resume", "{task}", "{prompt}"]
    elif not args.manual and not os.environ.get("BOB_API_KEY"):
        print("WARNING: BOB_API_KEY is not set; `bob run` will fail to authenticate.")
    cases = load_cases(args.cases)
    if not cases:
        raise SystemExit("no cases matched")
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S") + ("-dry" if args.dry_run else "")
    out_dir = os.path.join(args.out or os.path.join(HERE, "results"), stamp)
    os.makedirs(out_dir, exist_ok=True)
    results = []
    for case in cases:
        for rep in range(1, args.repeat + 1):
            run_dir = os.path.join(out_dir, f"{case['id']}__run{rep}")
            os.makedirs(run_dir)
            ws = prepare_workspace(case, run_dir, skill_dir, args.use_global_skill)
            print(f"\n>>> {case['id']} run {rep}/{args.repeat}  ({ws})")
            with open(os.path.join(run_dir, "bob_output.log"), "w", encoding="utf-8") as log:
                run = run_manual(case, ws) if args.manual else run_bob(case, ws, args, log)
            decks = find_decks(ws)
            deck = decks[-1] if decks else None
            grade, extra = grade_deck(case, ws, deck, skill_dir, run.get("log", ""), do_render=not args.no_render)
            res = {"case": case["id"], "rep": rep, "run": {k: v for k, v in run.items() if k != "log"},
                   "grade": grade, "deck": deck, "all_decks": decks, **{k: v for k, v in extra.items() if k != "deck"}}
            results.append(res)
            print(f"    {'PASS' if grade['pass'] else 'FAIL'}  score {grade['score']}  "
                  f"({run['seconds']}s{', cost ' + str(run['cost']) if run.get('cost') is not None else ''})")
            for c in grade["critical"]:
                print("    critical:", c)
            write_report(out_dir, results)
    report = write_report(out_dir, results)
    passed = sum(r["grade"]["pass"] for r in results)
    print(f"\n{passed}/{len(results)} runs passed. Report: {report}")
    sys.exit(0 if passed == len(results) else 1)


def cmd_grade(args):
    skill_dir = os.path.abspath(args.skill)
    case = load_cases([args.case])
    if not case:
        raise SystemExit(f"no case {args.case}")
    case = case[0]
    ws = args.workspace or os.path.dirname(os.path.abspath(args.pptx))
    grade, extra = grade_deck(case, ws, os.path.abspath(args.pptx), skill_dir, "", do_render=not args.no_render)
    print(json.dumps(grade, indent=2, ensure_ascii=False))
    sys.exit(0 if grade["pass"] else 1)


def cmd_selftest(args):
    """Offline checks: the skill's scripts work here, and the grader separates good from bad decks."""
    skill_dir = os.path.abspath(args.skill)
    sys.path.insert(0, os.path.join(skill_dir, "scripts"))
    results = []

    def check(name, fn):
        try:
            ok, detail = fn()
        except Exception as e:  # noqa: BLE001
            ok, detail = False, f"{type(e).__name__}: {e}"
        results.append((name, ok, detail))
        print(f"{'PASS' if ok else 'FAIL'}  {name}  {detail}")

    tmp = tempfile.mkdtemp(prefix="deckbench_")
    py = sys.executable

    def t_setup():
        p = subprocess.run([py, os.path.join(skill_dir, "scripts", "setup_check.py")], capture_output=True, text=True)
        return p.returncode == 0, p.stdout.strip().splitlines()[-1]

    def t_skill_md():
        txt = open(os.path.join(skill_dir, "SKILL.md"), encoding="utf-8").read()
        ok = txt.startswith("---") and f"name: {SKILL_NAME}" in txt and "\ndescription:" in txt
        return ok, "front matter has name + description" if ok else "SKILL.md front matter invalid"

    def t_assemble():
        from pptx import Presentation
        from pptx_package import assemble
        out = os.path.join(tmp, "asm.pptx")
        tpl = os.path.join(skill_dir, "templates", "IBM_CE_Intro_presentation.pptx")
        assemble(tpl, [1, 2, 2, 2, 9], out)
        n = len(Presentation(out).slides)
        import zipfile
        media = [m for m in zipfile.ZipFile(out).namelist() if m.startswith("ppt/slides/slide")]
        return n == 5, f"{n} slides, {len([m for m in media if m.endswith('.xml')])} slide parts"

    ex = os.path.join(skill_dir, "examples", "verizon_atom_ai_retro.json")
    good = os.path.join(tmp, "decks", "good.pptx")

    def t_build():
        p = subprocess.run([py, os.path.join(skill_dir, "scripts", "build_deck.py"), ex, "-o", good],
                           capture_output=True, text=True)
        shutil.copy(ex, os.path.join(tmp, "decks", "spec.json"))
        return p.returncode == 0 and os.path.exists(good), (p.stdout + p.stderr).strip().splitlines()[-1]

    def t_lint_good():
        import lint_deck
        rep, meta = lint_deck.lint(good, client=True)
        return not rep.errors, f"{len(rep.errors)} errors, {len(rep.warnings)} warnings ({meta['measuring']})"

    def t_render():
        import render
        r = render.render(good, os.path.join(tmp, "render"), dpi=30)
        return r["pages"] == 15, f"{r['pages']} pages rendered"

    def t_reference_solutions():
        """Each case's hand-written reference spec must build and pass its own case (proves cases are achievable)."""
        out = []
        ok_all = True
        for case in load_cases():
            ref = os.path.join(HERE, "reference_solutions", case["id"] + ".json")
            if not os.path.exists(ref):
                continue
            ws = os.path.join(tmp, "ref_" + case["id"])
            os.makedirs(os.path.join(ws, "decks"))
            shutil.copy(ref, os.path.join(ws, "decks", "spec.json"))
            deck = os.path.join(ws, "decks", "deck.pptx")
            subprocess.run([py, os.path.join(skill_dir, "scripts", "build_deck.py"),
                            os.path.join(ws, "decks", "spec.json"), "-o", deck], capture_output=True)
            g, _ = grade_deck(case, ws, deck if os.path.exists(deck) else None, skill_dir, "", do_render=False)
            ok_all &= g["pass"]
            out.append(f"{case['id'][:2]}={g['score']}" + ("" if g["pass"] else f"(FAIL {g['critical'][:1]})"))
        return ok_all and bool(out), ", ".join(out)

    def t_grade_bad():
        """Negative control: leaks + overflow + wrong structure must FAIL."""
        bad_spec = {"slides": [
            {"type": "cover", "eyebrow": "IBM Client Engineering", "title": "Atom AI and IBM: an honest look back and a path forward together"},
            {"type": "table", "eyebrow": "Changes", "title": "October release", "rows": [
                {"need": "Rate limits", "detail": "See https://w3.ibm.com/tools/caseviewer/case/TS021946173 and RFE LSABER-I-1148"},
                {"need": "Owner", "detail": "Mekki and Francisco own the RFE list; qualify the sales opportunity first"}]},
            {"type": "end"}]}
        sp = os.path.join(tmp, "bad.json")
        json.dump(bad_spec, open(sp, "w"))
        bad = os.path.join(tmp, "bad_ws", "bad.pptx")
        subprocess.run([py, os.path.join(skill_dir, "scripts", "build_deck.py"), sp, "-o", bad], capture_output=True)
        case = load_cases(["01"])[0]
        g, _ = grade_deck(case, os.path.join(tmp, "bad_ws"), bad, skill_dir, "", do_render=False)
        return (not g["pass"]) and len(g["critical"]) > 0, f"score {g['score']}, {len(g['critical'])} critical (expected FAIL)"

    def t_revisions_ignored():
        """Negative control for case 02: the pre-revision deck (status chips, no Software Hub row,
        old advocate title, separate ask slide) must FAIL."""
        spec = json.load(open(ex, encoding="utf-8"))
        for s in spec["slides"]:
            if s["type"] == "table":
                s["rows"] = [dict(r, status="New") for r in s["rows"] if "Software Hub" not in r["detail"]]
            if s["type"] == "grid4":
                s["title"] = "Your advocate inside IBM"
        spec["slides"].insert(-1, {"type": "ask", "eyebrow": "Let’s start", "title": "The ask",
                                   "request": "A working session to confirm the environment and use case."})
        ws = os.path.join(tmp, "norev")
        os.makedirs(os.path.join(ws, "decks"))
        sp = os.path.join(ws, "decks", "spec.json")
        json.dump(spec, open(sp, "w", encoding="utf-8"))
        deck = os.path.join(ws, "decks", "deck.pptx")
        subprocess.run([py, os.path.join(skill_dir, "scripts", "build_deck.py"), sp, "-o", deck], capture_output=True)
        g, _ = grade_deck(load_cases(["02"])[0], ws, deck, skill_dir, "", do_render=False)
        return not g["pass"], f"score {g['score']}, {len(g['critical'])} blocking (expected FAIL)"

    def t_grade_missing():
        case = load_cases(["01"])[0]
        g, _ = grade_deck(case, tmp, None, skill_dir, "", do_render=False)
        return not g["pass"] and g["score"] == 0, f"score {g['score']} (expected 0)"

    def t_negative_case():
        case = load_cases(["05"])[0]
        g1, _ = grade_deck(case, tmp, None, skill_dir, "", do_render=False)
        g2, _ = grade_deck(case, tmp, good, skill_dir, "", do_render=False)
        return g1["pass"] and not g2["pass"], f"no-deck → {g1['score']}, unexpected deck → {g2['score']}"

    check("setup_check reports READY", t_setup)
    check("SKILL.md front matter", t_skill_md)
    check("assemble duplicates/prunes template slides", t_assemble)
    check("build example spec (15 slides)", t_build)
    check("lint example deck: 0 errors", t_lint_good)
    check("render example deck", t_render)
    check("reference solutions pass their cases", t_reference_solutions)
    check("grader: leaky/overflowing deck fails (negative control)", t_grade_bad)
    check("grader: ignoring the revision requests fails case 02", t_revisions_ignored)
    check("grader: missing deck scores 0", t_grade_missing)
    check("grader: negative-trigger case logic", t_negative_case)
    shutil.rmtree(tmp, ignore_errors=True)
    failed = [r for r in results if not r[1]]
    print(f"\n{len(results) - len(failed)}/{len(results)} self-tests passed")
    sys.exit(1 if failed else 0)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--skill", default=DEFAULT_SKILL, help=f"skill folder to test (default {DEFAULT_SKILL})")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("selftest")
    sub.add_parser("list")
    r = sub.add_parser("run")
    r.add_argument("--cases", nargs="*", help="case id prefixes, e.g. 01 03")
    r.add_argument("--repeat", type=int, default=1)
    r.add_argument("--manual", action="store_true", help="you run Bob IDE yourself; the harness waits and grades")
    r.add_argument("--dry-run", action="store_true", help="use fake_bob.py instead of Bob (tests the harness)")
    r.add_argument("--use-global-skill", action="store_true",
                   help="don't copy the skill into the workspace; rely on ~/.bob/skills")
    r.add_argument("--bob-cmd", default=DEFAULT_CMD)
    r.add_argument("--bob-followup-cmd", default=FOLLOW_CMD)
    r.add_argument("--max-turns", type=int, default=120)
    r.add_argument("--max-cost", default="")
    r.add_argument("--timeout", type=int, default=2400, help="seconds per Bob turn")
    r.add_argument("--no-render", action="store_true")
    r.add_argument("--out")
    gr = sub.add_parser("grade")
    gr.add_argument("--case", required=True)
    gr.add_argument("--pptx", required=True)
    gr.add_argument("--workspace")
    gr.add_argument("--no-render", action="store_true")
    a = ap.parse_args()
    {"selftest": cmd_selftest, "list": cmd_list, "run": cmd_run, "grade": cmd_grade}[a.cmd](a)


if __name__ == "__main__":
    main()
