import getpass
import html
import os
import platform
import socket
import subprocess
import time

import requests

STIKKED_BASE = input("Stikked server URL (e.g. http://localhost): ").strip().rstrip("/")
LISTENER_ID  = input("Listener paste ID: ").strip()
POLL_INTERVAL = int(input("Poll interval in seconds: ").strip())

ACK_TITLE = "ACK: " + LISTENER_ID
SEEN_FILE = os.path.expanduser("~/.bongo_seen_" + LISTENER_ID)

def get_url(path):
    return STIKKED_BASE + "/" + path.lstrip("/")

def get_listener_name():
    resp = requests.get(get_url("/api/paste/" + LISTENER_ID))
    resp.raise_for_status()
    return resp.json().get("title", "")

def load_seen():
    seen = set()
    try:
        with open(SEEN_FILE, "rt") as f:
            for line in f:
                line = line.strip()
                if line:
                    seen.add(line)
    except FileNotFoundError:
        pass
    return seen

def save_seen(seen):
    try:
        with open(SEEN_FILE, "wt") as f:
            for pid in sorted(seen):
                f.write(pid + "\n")
    except OSError:
        pass

def post_paste(text, title, reply_to=None):
    payload = [
        ("name", socket.gethostname()),
        ("title", title),
        ("text", text),
    ]
    if reply_to is not None:
        payload.append(("reply", str(reply_to)))
    try:
        requests.post(get_url("/api/create"), data=payload)
    except Exception:
        pass

def check_in(listener_name):
    info = (
        "type: check-in\n"
        "host: " + socket.gethostname() + "\n"
        "user: " + getpass.getuser() + "\n"
        "os: " + platform.system() + " " + platform.release() + "\n"
        "python: " + platform.python_version()
    )
    post_paste(info, "ACK: " + listener_name, reply_to=LISTENER_ID)

def get_reply_ids(listener_name):
    resp = requests.get(get_url("/api/recent"))
    resp.raise_for_status()
    expected_title = "RE: " + listener_name
    return [p["pid"] for p in resp.json() if p.get("title") == expected_title]

def get_paste_raw(pid):
    resp = requests.get(get_url("/api/paste/" + pid))
    resp.raise_for_status()
    return html.unescape(resp.json().get("raw", ""))

def run_commands(pid, raw_text):
    out = ["CMD: " + pid, "---"]
    for line in raw_text.splitlines():
        line = line.strip()
        if not line:
            continue
        proc = subprocess.run(line, shell=True, capture_output=True, text=True)
        out.append("$ " + line)
        if proc.stdout:
            out.append(proc.stdout.rstrip())
        if proc.stderr:
            out.append(proc.stderr.rstrip())
        out.append("exit: " + str(proc.returncode))
    listener_name = get_listener_name()
    post_paste("\n".join(out), "ACK: " + listener_name, reply_to=pid)

listener_name = get_listener_name()
check_in(listener_name)
seen_pids = load_seen()

while True:
    try:
        for pid in get_reply_ids(listener_name):
            if pid not in seen_pids:
                seen_pids.add(pid)
                save_seen(seen_pids)
                run_commands(pid, get_paste_raw(pid))
    except Exception as e:
        print(f"Error: {e}")
    time.sleep(POLL_INTERVAL)
