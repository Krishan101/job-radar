"""Command line: python -m job_radar {run,audit,render,applied,close-issues,mark} [--seed] [--dry-run] [--root DIR]

Exit codes: 0 ok (a single failed source still counts as ok), 1 aborted / check failed / all sources failed
/ audit problems, 2 config error."""
import argparse
import json
import os
import shutil
import sys
import tempfile
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from .config import ConfigError, load_config
from .fetch import fetch_source, last_commit_time
from .pipeline import RunAborted, posted, run
from .render import PageCheckError, render
from .state import State, StateError, atomic_write
from .adapters import Row
from . import applied as ap


def emit(lines):
    text = "\n".join(lines)
    print(text)
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as f:
            f.write("```\n" + text + "\n```\n")


def summary_lines(result, written, root):
    head = "SEED RUN" if result.seed else "RUN"
    lines = [f"{head}: {len(result.new_ids)} new jobs, pages changed: "
             f"{', '.join(p.relative_to(root).as_posix() for p in written) or 'none'}"]
    lines += [s.line(sid) for sid, s in result.stats.items()]
    lines += [f"warning: {w}" for w in result.warnings[:30]]
    return lines


def copy_root(root):
    tmp = Path(tempfile.mkdtemp(prefix="job-radar-dry-"))
    for name in ("data", "jobs"):
        if (root / name).exists():
            shutil.copytree(root / name, tmp / name)
    if (root / "README.md").exists():
        shutil.copy(root / "README.md", tmp / "README.md")
    return tmp


def cmd_run(cfg, root, args, fetcher, commit_time, now):
    result = run(cfg, root / "data", now=now, fetcher=fetcher, seed_ok=args.seed,
                 commit_time=commit_time)
    if result.all_failed:
        emit(summary_lines(result, [], root) + ["ERROR: every source failed, nothing written"])
        return 1
    written = render(State.load(root / "data"), root, days=result.changed_days, site_repo=cfg.get("site_repo"))
    emit(summary_lines(result, written, root))
    return 0


def cmd_audit(cfg, root, args, fetcher, now):
    """H3: full re-read of every source (no 304 shortcuts) + check every page. Writes AUDIT.md."""
    tz = ZoneInfo(cfg["timezone"])
    now = (now or datetime.now(tz)).astimezone(tz)
    h1 = h2 = "not run"
    problems, outages, late, result, pages = [], [], [], None, 0
    try:
        result = run(cfg, root / "data", now=now, fetcher=fetcher, seed_ok=False, ignore_etags=True)
        h1 = "FAIL" if result.all_failed else "pass"
    except (RunAborted, StateError) as e:
        h1 = "FAIL"
        problems.append(str(e))
    if result and not result.all_failed:
        for sid, s in result.stats.items():
            problems += [f"source {sid}: {e}" for e in s.errors if e not in s.outages]
            outages += [f"source {sid}: {e}" for e in s.outages]
        st = State.load(root / "data")
        for jid in result.new_ids:   # added only now although the source dated them >1 day ago
            j = st.jobs[jid]
            d, _ = posted(Row("", "", "", "", [], "", extra=j["extra"]), now)
            if d and d < now.date() - timedelta(days=1):
                late.append(f"{j['company']} / {j['title']} (source date {d}, sources {', '.join(j['sources'])})")
        try:
            render(st, root, site_repo=cfg.get("site_repo"))   # every day page, H2 check on each
            h2 = "pass"
        except PageCheckError as e:
            h2 = "FAIL"
            problems.append(str(e))
        pages = len({j["day"] for j in st.jobs.values()} - {"backlog"})
    elif result:
        problems.append("every source failed")
    checked = sum(s.rows for s in result.stats.values()) if result else 0
    lines = [f"# Audit: {now.strftime('%Y-%m-%d %-I:%M %p')} ET", "",
             f"- Listings re-read from all sources: **{checked:,}**",
             f"- Every listing tracked by Job Radar: **{h1}**",
             f"- Every day page complete ({pages} pages): **{h2}**",
             f"- Problems: **{len(problems)}**",
             f"- Temporary source outages (retried next run): **{len(outages)}**",
             f"- Late catches (added only now, source date older than 1 day): **{len(late)}**", ""]
    if problems:
        lines += ["## Problems", "", *[f"- {p}" for p in problems], ""]
    if outages:
        lines += ["## Temporary source outages", "", *[f"- {o}" for o in outages], ""]
    if late:
        lines += ["## Late catches", "", *[f"- {l}" for l in late[:100]], ""]
    if result:
        lines += ["## Sources", "", "```", *[s.line(sid) for sid, s in result.stats.items()], "```", ""]
    atomic_write(root / "AUDIT.md", "\n".join(lines))
    emit(lines)
    return 1 if problems else 0


DONE_FILE = ".applied_done.json"   # issues processed this run; closed only after the push succeeds


def cmd_applied(cfg, root, now, list_issues):
    site_repo = cfg.get("site_repo")
    token = os.environ.get("GITHUB_TOKEN")
    if not site_repo or not token:
        print("applied: no site_repo or GITHUB_TOKEN, skipped")
        return 0
    try:
        issues = list_issues(site_repo, token)
    except Exception as e:   # never block the job run over this; next run retries
        print(f"applied: could not list issues ({e}), skipped")
        return 0
    st = State.load(root / "data")
    tz = ZoneInfo(cfg["timezone"])
    applied = ap.load(root / "data")
    changed, done = ap.process(issues, site_repo.split("/")[0], st, applied,
                               (now or datetime.now(tz)).astimezone(tz))
    if changed:
        ap.save(root / "data", applied)
        render(st, root, days=changed, site_repo=site_repo)
    (root / DONE_FILE).write_text(json.dumps(done))
    emit([f"APPLIED: {len(done)} issue(s) processed, {len(applied)} applied in total"] + [f"  #{n}: {m}" for n, m in done])
    return 0


def cmd_close_issues(cfg, root, close_fn):
    p = root / DONE_FILE
    done = json.loads(p.read_text()) if p.exists() else []
    if not done:
        return 0
    failed = close_fn(cfg["site_repo"], os.environ.get("GITHUB_TOKEN"), done)
    p.unlink()
    print(f"closed {len(done) - len(failed)} issue(s)" + (f", failed: {failed} (next run retries)" if failed else ""))
    return 0


def cmd_mark(cfg, root, args, now):
    """Site Applied buttons (PLAN 9c): mark or unmark job ids. Malformed input -> exit 2, nothing written."""
    ids = [i.strip() for i in (args.ids or "").split(",") if i.strip()]
    if args.action not in ("applied", "unapply") or not ids or len(ids) > ap.MAX_MARK_IDS \
            or not all(ap.ID.fullmatch(i) for i in ids):
        print(f"mark: rejected (action must be applied/unapply, 1-{ap.MAX_MARK_IDS} ids like j_0123456789ab)")
        return 2
    st = State.load(root / "data")
    tz = ZoneInfo(cfg["timezone"])
    applied = ap.load(root / "data")
    changed, lines = ap.mark(ids, args.action, st, applied, (now or datetime.now(tz)).astimezone(tz))
    if changed:
        ap.save(root / "data", applied)
        render(st, root, days=changed, site_repo=cfg.get("site_repo"))
    emit([f"MARK: {args.action} {len(ids)} id(s), {len(applied)} applied in total"] + lines)
    return 0


def main(argv=None, fetcher=fetch_source, commit_time=last_commit_time, now=None,
         list_issues=ap.open_issues, close_fn=ap.close):
    parser = argparse.ArgumentParser(prog="job_radar")
    parser.add_argument("command", choices=["run", "audit", "render", "applied", "close-issues", "mark"])
    parser.add_argument("--seed", action="store_true", help="allow the first run (no stored data yet)")
    parser.add_argument("--dry-run", action="store_true", help="work on a temporary copy; change nothing")
    parser.add_argument("--ids", help="mark: comma-separated job ids")
    parser.add_argument("--action", help="mark: applied or unapply")
    parser.add_argument("--root", default=".", help="repo root (config.yaml, data/, jobs/)")
    args = parser.parse_args(argv)
    root = Path(args.root).resolve()
    try:
        cfg = load_config(root / "config.yaml")
    except ConfigError as e:
        print(f"CONFIG ERROR: {e}", file=sys.stderr)
        return 2
    work = copy_root(root) if args.dry_run else root
    if args.dry_run:
        print(f"dry run in {work} (repo untouched)")
    try:
        if args.command == "run":
            return cmd_run(cfg, work, args, fetcher, commit_time, now)
        if args.command == "audit":
            return cmd_audit(cfg, work, args, fetcher, now)
        if args.command == "applied":
            return cmd_applied(cfg, work, now, list_issues)
        if args.command == "mark":
            return cmd_mark(cfg, work, args, now)
        if args.command == "close-issues":
            return cmd_close_issues(cfg, work, close_fn)
        written = render(State.load(work / "data"), work, site_repo=cfg.get("site_repo"))
        print(f"rendered {len(written)} files")
        return 0
    except (RunAborted, StateError, PageCheckError) as e:
        emit([f"ABORTED: {e}"])
        return 1


if __name__ == "__main__":
    sys.exit(main())
