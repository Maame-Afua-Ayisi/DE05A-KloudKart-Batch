#!/usr/bin/env python3
"""Stage-level evidence for one Spark application, from the history server
(http://localhost:18080, `docker compose --profile history up -d spark-history`).

    python3 tools/stage_report.py --app-name kk-rebuild-full [--nth -1] [--top 12] [--out file.md]

For each of the slowest stages: wall time, tasks, input, shuffle read/write,
spill (memory/disk), and the task-duration median vs max (skew).
"""
import argparse
import json
import os
import urllib.request

# HISTORY_PORT as in .env (the compose file's host port for the history server); default 18080.
H = f"http://localhost:{os.environ.get('HISTORY_PORT', '18080')}/api/v1"


def get(path):
    with urllib.request.urlopen(H + path, timeout=60) as r:
        return json.load(r)


def mb(x):
    return f"{(x or 0) / 2**20:,.0f}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--app-name")
    ap.add_argument("--app-id")
    ap.add_argument("--nth", type=int, default=-1, help="which run with that name (-1 = latest)")
    ap.add_argument("--top", type=int, default=12)
    ap.add_argument("--out")
    a = ap.parse_args()
    apps = get("/applications?limit=1000")
    if a.app_id:
        app = next(x for x in apps if x["id"] == a.app_id)
    else:
        cands = sorted([x for x in apps if x["name"] == a.app_name], key=lambda x: x["attempts"][0]["startTime"])
        app = cands[a.nth]
    aid = app["id"]
    att = app["attempts"][0]
    if not att.get("completed"):
        raise SystemExit(f"{aid} is not complete in the history server yet; retry")
    stages = [s for s in get(f"/applications/{aid}/stages?status=complete")]
    for s in stages:
        s["_dur"] = ((_t(s.get("completionTime")) - _t(s.get("firstTaskLaunchedTime") or s.get("submissionTime")))
                     if s.get("completionTime") else 0)
    total_exec = sum(s["executorRunTime"] for s in stages) or 1
    lines = [f"Application `{aid}` ({app['name']}), wall {att['duration'] / 1000:,.1f} s, "
             f"{len(stages)} stages; local mode, 4 CPUs / 6 GB container.", "",
             "| stage | what | wall s | tasks | input MiB | shuffle read MiB | shuffle write MiB | spill mem MiB | spill disk MiB | task p50 s | task max s | max/p50 | % of executor time |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    tot = {"in": 0, "sr": 0, "sw": 0, "sm": 0, "sd": 0}
    for s in stages:
        tot["in"] += s["inputBytes"]
        tot["sr"] += s["shuffleReadBytes"]
        tot["sw"] += s["shuffleWriteBytes"]
        tot["sm"] += s["memoryBytesSpilled"]
        tot["sd"] += s["diskBytesSpilled"]
    for s in sorted(stages, key=lambda x: -x["executorRunTime"])[: a.top]:
        q = get(f"/applications/{aid}/stages/{s['stageId']}/{s['attemptId']}/taskSummary?quantiles=0.5,1.0")
        p50, mx = q["executorRunTime"][0] / 1000, q["executorRunTime"][1] / 1000
        name = s["name"].split(" at ")[0][:40]
        lines.append(f"| {s['stageId']} | {name} | {s['_dur'] / 1000:,.1f} | {s['numTasks']} | {mb(s['inputBytes'])} | "
                     f"{mb(s['shuffleReadBytes'])} | {mb(s['shuffleWriteBytes'])} | {mb(s['memoryBytesSpilled'])} | "
                     f"{mb(s['diskBytesSpilled'])} | {p50:,.2f} | {mx:,.2f} | {mx / p50 if p50 else 0:,.1f} | "
                     f"{100 * s['executorRunTime'] / total_exec:,.0f}% |")
    lines += ["", f"Totals over all stages: input {mb(tot['in'])} MiB, shuffle read {mb(tot['sr'])} MiB, "
                  f"shuffle write {mb(tot['sw'])} MiB, spill memory {mb(tot['sm'])} MiB, spill disk {mb(tot['sd'])} MiB."]
    txt = "\n".join(lines)
    print(txt)
    if a.out:
        with open(a.out, "w") as f:
            f.write(txt + "\n")


def _t(s):
    import datetime as dt
    return dt.datetime.strptime(s.replace("GMT", ""), "%Y-%m-%dT%H:%M:%S.%f").timestamp() * 1000


if __name__ == "__main__":
    main()
