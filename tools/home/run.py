"""Nightly run on Ryan's home computer for the programs whose sites block cloud servers.

Reads the blocked directory entries from scraper/schools.csv, reads each roster, coaches list and camps
the same way the cloud job does (same honest User-Agent, robots.txt respected, one page at a time per site),
saves data/home.json and pushes it. The cloud job at 5:17 AM ET picks it up.

  py -3 tools\\home\\run.py --test     try 5 schools, print what happened, change nothing
  py -3 tools\\home\\run.py            the real run (Task Scheduler does this every night)
"""
import argparse, csv, datetime, json, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scraper"))
import scrape  # noqa: E402

OUT = ROOT / "data" / "home.json"
LOG = ROOT / "home-run.log"


def log(msg):
    line = f"{datetime.datetime.now():%Y-%m-%d %H:%M} {msg}"
    print(line, flush=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)


def blocked_rows():
    return [r for r in csv.DictReader((ROOT / "scraper" / "schools.csv").open(encoding="utf-8"))
            if r["platform"] == "listing" and "blocks" in (r.get("note") or "")]


def read_one(row, prev):
    """Tries the PrestoSports layout first (most of these sites), then Sidearm."""
    for plat in ("presto", "sidearm"):
        prof = scrape.scrape_school({**row, "platform": plat, "roster_path": ""}, prev, None)
        prof.pop("listing", None)
        if prof.get("roster") or prof.get("coaches"):
            prof["via"], prof["platform"] = "home", plat
            return prof
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", action="store_true", help="try 5 schools and change nothing")
    a = ap.parse_args()
    if not a.test:
        r = git("pull", "--quiet", "--rebase", "origin", "main")
        if r.returncode:
            log("could not update from GitHub: " + r.stderr.strip()[:300])
    rows = blocked_rows()
    if a.test:
        rows = rows[:5]
    prev = {p["id"]: p for p in json.loads(OUT.read_text(encoding="utf-8"))} if OUT.exists() else {}
    log(f"reading {len(rows)} programs")
    start = time.time()

    def one(row):
        try:
            prof = read_one(row, prev.get(row["id"]))
        except Exception as e:  # one bad site never stops the run
            prof = None
            log(f"  {row['name']}: error {e}")
        time.sleep(scrape.PAUSE)
        if a.test:
            print(f"  {row['name']}: " + (f"{len(prof['roster'].splitlines())} players, {len(prof.get('coaches') or [])} coaches" if prof else "still blocked or not readable"))
        return row["id"], prof

    with ThreadPoolExecutor(scrape.WORKERS) as ex:
        got = dict(ex.map(one, rows))
    ok = {i: p for i, p in got.items() if p}
    # keep last night's copy for a school that failed tonight, as the cloud job does
    keep = {i: p for i, p in prev.items() if i not in ok and i in {r["id"] for r in blocked_rows()}}
    log(f"read {len(ok)} of {len(rows)} in {int(time.time() - start) // 60} min; kept {len(keep)} from before")
    if a.test:
        print("\nTest only: nothing was saved. If most schools above show players, home reading works.")
        return
    for p in ok.values():
        p["checked"] = datetime.date.today().isoformat()
    OUT.write_text(json.dumps(list({**keep, **ok}.values()), indent=1, ensure_ascii=False), encoding="utf-8")
    git("add", "data/home.json")
    if git("diff", "--cached", "--quiet").returncode:
        git("-c", "user.name=recruiting-home", "-c", "user.email=recruiting-home@users.noreply.github.com", "commit", "-q", "-m", f"Home run {datetime.date.today()}")
        git("pull", "--quiet", "--rebase", "-X", "theirs", "origin", "main")
        r = git("push", "--quiet", "origin", "main")
        log("pushed to GitHub" if r.returncode == 0 else "push failed: " + r.stderr.strip()[:300])


if __name__ == "__main__":
    main()
