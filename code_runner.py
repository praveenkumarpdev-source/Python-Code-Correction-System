
import subprocess
import tempfile
import os
import uuid
import threading
import time


DOCKER_IMAGE = "codefix-python-runner:1.0"

EXECUTION_TIMEOUT = 5
MAX_OUTPUT_SIZE = 10000


def run_python_code(code):

    container_name = f"codefix-runner-{uuid.uuid4().hex[:12]}"

    with tempfile.TemporaryDirectory() as temp_dir:

        code_file = os.path.join(temp_dir, "student_code.py")

        with open(code_file, "w", encoding="utf-8") as file:
            file.write(code)

        command = [
            "docker", "run",
            "--name", container_name,
            "--network", "none",
            "--memory", "256m",
            "--memory-swap", "256m",
            "--cpus", "0.5",
            "--pids-limit", "64",
            "--read-only",
            "--cap-drop", "ALL",
            "--security-opt", "no-new-privileges",
            "--user", "10001:10001",
            "--mount",
            f"type=bind,source={code_file},target=/input/student_code.py,readonly",
            "--tmpfs", "/tmp:rw,noexec,nosuid,size=16m",
            "--tmpfs", "/workspace:rw,noexec,nosuid,size=32m",
            "--workdir", "/workspace",
            DOCKER_IMAGE,
            "python", "-I", "/input/student_code.py"
        ]

        process = None
        stdout_data = bytearray()
        stderr_data = bytearray()

        def collect_output(pipe, storage):

            while True:
                chunk = pipe.read(4096)

                if not chunk:
                    break

                remaining = MAX_OUTPUT_SIZE - len(storage)

                if remaining > 0:
                    storage.extend(chunk[:remaining])

        try:

            process = subprocess.Popen(
                command,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE
            )

            stdout_thread = threading.Thread(
                target=collect_output,
                args=(process.stdout, stdout_data)
            )

            stderr_thread = threading.Thread(
                target=collect_output,
                args=(process.stderr, stderr_data)
            )

            stdout_thread.start()
            stderr_thread.start()

            try:
                process.wait(timeout=EXECUTION_TIMEOUT)

            except subprocess.TimeoutExpired:
                subprocess.run(
                    ["docker", "rm", "-f", container_name],
                    capture_output=True,
                    timeout=3
                )

                process.kill()
                process.wait()

                return {
                    "output": "",
                    "error": "Execution time limit exceeded (5 seconds).",
                    "status": "timeout"
                }

            stdout_thread.join(timeout=2)
            stderr_thread.join(timeout=2)

            output = stdout_data.decode("utf-8", errors="replace")
            error = stderr_data.decode("utf-8", errors="replace")

            return {
                "output": output,
                "error": error,
                "status": "success" if process.returncode == 0 else "error"
            }

        except Exception:

            if process and process.poll() is None:
                process.kill()
                process.wait()

            return {
                "output": "",
                "error": "Code execution service is unavailable.",
                "status": "error"
            }

        finally:

            subprocess.run(
                ["docker", "rm", "-f", container_name],
                capture_output=True,
                timeout=5
            )
