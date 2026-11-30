"""Wait for a Windows PID to exit, then print a signal line (for notify hooks).
Usage: python tools/wait_pid.py <pid> [max_hours=4]
"""
import subprocess, sys, time

pid = sys.argv[1]
max_hours = float(sys.argv[2]) if len(sys.argv) > 2 else 4.0
start = time.time()

while True:
    if time.time() - start > max_hours * 3600:
        print(f"wait_pid: TIMEOUT after {max_hours}h, pid {pid} still running")
        sys.exit(2)
    out = subprocess.run(['tasklist', '/FI', f'PID eq {pid}'],
                         capture_output=True, text=True).stdout
    if pid not in out:
        break
    time.sleep(30)

print(f"wait_pid: pid {pid} has exited")
