"""Lab 4. A small, polite load test for a service you own.

  python scripts/load.py --concurrency 5 --requests 20
"""
import argparse
import os
import subprocess
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from client import Agent, explain, target  # noqa: E402

p = argparse.ArgumentParser()
p.add_argument("--concurrency", type=int, default=5)
p.add_argument("--requests", type=int, default=20)
p.add_argument("--instructor", action="store_true", help="allow up to 2000 requests. Only for a service with MODEL=fake")
a = p.parse_args()
limit, width = (2000, 200) if a.instructor else (40, 10)
if not (1 <= a.requests <= limit and 1 <= a.concurrency <= width):
    sys.exit(f"Limits: at most {limit} requests, {width} at the same time.")

os.environ.setdefault("REGION", "asia-south1")
os.environ.setdefault("SERVICE", "cv-checker")
if "PROJECT" not in os.environ and "AGENT_URL" not in os.environ:
    os.environ["PROJECT"] = subprocess.run(["gcloud", "config", "get-value", "project"], capture_output=True, text=True).stdout.strip()
url, token = target()


def one(_):
    start = time.perf_counter()
    try:
        Agent(url, token).ask("Score CV01")
        return time.perf_counter() - start, "ok"
    except Exception as e:
        return time.perf_counter() - start, explain(e)


began = time.perf_counter()
with ThreadPoolExecutor(a.concurrency) as pool:
    rows = list(pool.map(one, range(a.requests)))
total = time.perf_counter() - began
times = sorted(t for t, r in rows if r == "ok")
pick = lambda q: times[min(len(times) - 1, int(q * len(times)))]
print(f"{len(rows)} questions, {a.concurrency} at a time, {total:.1f} s in total")
if times:
    print(f"Latency: p50 {pick(.5):.2f} s, p95 {pick(.95):.2f} s, slowest {times[-1]:.2f} s")
for result, count in Counter(r for _, r in rows).most_common():
    print(f"{count:4d}  {result}")
