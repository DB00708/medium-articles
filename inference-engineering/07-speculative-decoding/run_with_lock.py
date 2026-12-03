"""Take the shared GPU lock (repo/.gpu.lock), run the benchmark, always release the lock.

Usage:
    python run_with_lock.py --runs 5 --out results/run.json
"""

import os
import subprocess
import sys
import time

LOCK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".gpu.lock")


def take_lock():
    while True:
        try:
            fd = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, f"07-speculative-decoding pid={os.getpid()}\n".encode())
            os.close(fd)
            return
        except FileExistsError:
            print("GPU lock busy, retrying in 30 s", flush=True)
            time.sleep(30)


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    take_lock()
    try:
        code = subprocess.call([sys.executable, os.path.join(here, "bench_spec_decode.py"), *sys.argv[1:]], cwd=here)
    finally:
        os.remove(LOCK)
    sys.exit(code)
