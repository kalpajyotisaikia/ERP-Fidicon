#!/usr/bin/env python3
"""Kill any process occupying the target port."""
import os
import re
import signal
import subprocess
import sys
import time

PORT = int(os.environ.get("PORT", 8080))

def kill_on_port():
    killed = []
    # Method 1: ss
    try:
        r = subprocess.run(["ss", "-tlnp", f"sport=:{PORT}"], capture_output=True, text=True, timeout=5)
        for pid in re.findall(r"pid=(\d+)", r.stdout):
            try:
                os.kill(int(pid), signal.SIGKILL)
                killed.append(pid)
            except Exception:
                pass
    except Exception:
        pass

    # Method 2: fuser
    if not killed:
        try:
            r = subprocess.run(["fuser", f"{PORT}/tcp"], capture_output=True, text=True, timeout=5)
            for pid in r.stdout.split():
                try:
                    os.kill(int(pid), signal.SIGKILL)
                    killed.append(pid)
                except Exception:
                    pass
        except Exception:
            pass

    # Method 3: /proc/net
    if not killed:
        try:
            hex_port = format(PORT, "04X")
            for netfile in ["/proc/net/tcp6", "/proc/net/tcp"]:
                try:
                    with open(netfile) as f:
                        for line in f.readlines()[1:]:
                            parts = line.split()
                            if len(parts) < 10:
                                continue
                            lport = int(parts[1].split(":")[1], 16)
                            if lport != PORT:
                                continue
                            inode = parts[9]
                            for d in os.listdir("/proc"):
                                if not d.isdigit():
                                    continue
                                try:
                                    fd_dir = f"/proc/{d}/fd"
                                    for fd in os.listdir(fd_dir):
                                        link = os.readlink(f"{fd_dir}/{fd}")
                                        if f"socket:[{inode}]" in link:
                                            os.kill(int(d), signal.SIGKILL)
                                            killed.append(d)
                                except Exception:
                                    pass
                except Exception:
                    pass
        except Exception:
            pass

    if killed:
        print(f"Killed pids {killed} on port {PORT}")
        time.sleep(2)
    else:
        print(f"No process found on port {PORT}")

if __name__ == "__main__":
    kill_on_port()
