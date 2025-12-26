"""Start the Alpha Arena agent and capture initial output"""
import subprocess
import sys
import time

print("🚀 Starting Alpha Arena with new fixes...")
print("=" * 70)

# Start the orchestrator
process = subprocess.Popen(
    [sys.executable, "-m", "src.alpha_arena.core.orchestrator"],
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
    text=True,
    bufsize=1
)

print(f"✓ Process started with PID: {process.pid}\n")

# Read output for 30 seconds or until first cycle completes
start_time = time.time()
timeout = 30
lines_captured = 0

try:
    while time.time() - start_time < timeout:
        line = process.stdout.readline()
        if line:
            print(line.rstrip())
            lines_captured += 1

            # Stop after first trading cycle completes
            if "Cycle #" in line and "completed" in line:
                print("\n" + "=" * 70)
                print("✓ First cycle completed! Agent is running successfully.")
                print("=" * 70)
                break
        else:
            # Process ended
            if process.poll() is not None:
                print(f"\n⚠️  Process ended with exit code: {process.returncode}")
                break
            time.sleep(0.1)

except KeyboardInterrupt:
    print("\n\nInterrupted by user")

if process.poll() is None:
    print(f"\n✓ Agent is running in background (PID: {process.pid})")
    print("✓ Check logs/alpha_arena.log for continued monitoring")
    print("\nTo stop: pkill -f orchestrator")
else:
    print(f"\n✗ Agent stopped (exit code: {process.returncode})")

print(f"\nCaptured {lines_captured} log lines")
