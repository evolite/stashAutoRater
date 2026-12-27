"""Collects changes and rates them once nothing has changed for a while."""

import contextlib
import fcntl
import json
import os
import subprocess
import sys
import time

FOLDER = os.path.dirname(os.path.abspath(__file__))
PENDING = os.path.join(FOLDER, "pending.json")
GUARD = os.path.join(FOLDER, "pending.lock")
WAITER = os.path.join(FOLDER, "waiter.lock")
TASK = "Rate Changed"


@contextlib.contextmanager
def guard():
    with open(GUARD, "a") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        yield


def _read():
    try:
        with open(PENDING) as handle:
            return json.load(handle)
    except (OSError, ValueError):
        return {"last": 0, "delay": 0, "items": []}


def _write(state):
    with open(PENDING + ".new", "w") as handle:
        json.dump(state, handle)
    os.replace(PENDING + ".new", PENDING)


def add(items, delay):
    """Remember changed items and restart the quiet period."""
    with guard():
        state = _read()
        known = {tuple(x) for x in state["items"]}
        state["items"] += [list(x) for x in items if tuple(x) not in known]
        state.update(last=time.time(), delay=delay)
        _write(state)


def take():
    """Return and forget everything waiting."""
    with guard():
        state = _read()
        items = [tuple(x) for x in state["items"]]
        state["items"] = []
        _write(state)
    return items


def start_waiter(connection):
    """Start the background timer. It exits at once if one is already running."""
    process = subprocess.Popen(
        [sys.executable, os.path.abspath(__file__)],
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )
    process.stdin.write(json.dumps(connection).encode())
    process.stdin.close()


def wait(run):
    with open(WAITER, "a") as own:
        try:
            fcntl.flock(own, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            return
        while True:
            with guard():
                state = _read()
                left = state["last"] + state["delay"] - time.time()
                if left <= 0:
                    # Released under the guard: any later change starts a new waiter.
                    fcntl.flock(own, fcntl.LOCK_UN)
                    break
            time.sleep(min(left, 30))
    if state["items"]:
        run()


def main():
    from stashapi.stashapp import StashInterface

    stash = StashInterface(json.load(sys.stdin))
    wait(lambda: stash.call_GQL(
        "mutation($task: String!) { runPluginTask(plugin_id: \"stashAutoRater\", task_name: $task) }",
        {"task": TASK},
    ))


if __name__ == "__main__":
    main()
