import os
import signal
import subprocess
import sys


def signal_handler(signum, frame, child_proc=None):
    """Handle signals and ensure child process is terminated properly."""
    print(f"\nReceived signal {signum}, terminating child process...")
    sys.exit(0)


if __name__ == "__main__":
    # Start the child process
    child_process = subprocess.Popen(
        [sys.executable, "run.py"],
        cwd=os.getcwd(),
        # Removed start_new_session=True to allow proper signal propagation
    )

    # Set up signal handlers
    def handler(signum, frame):
        signal_handler(signum, frame, child_process)

    signal.signal(signal.SIGINT, handler)
    signal.signal(signal.SIGTERM, handler)

    try:
        # Wait for child process
        child_process.wait()
    except KeyboardInterrupt:
        # Handle Ctrl-C gracefully
        handler(signal.SIGINT, None)
    finally:
        # Ensure child process is terminated
        if child_process.poll() is None:
            child_process.terminate()
            child_process.wait()
