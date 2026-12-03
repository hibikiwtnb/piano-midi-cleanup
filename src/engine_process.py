"""Run an external transcription engine with panel logging and cancellation."""

import os
import subprocess
import threading


def run_engine(command, cancel, env=None):
    if env is None:
        env = os.environ.copy()
    env['PYTHONIOENCODING'] = 'utf-8'
    with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          text=True, encoding='utf-8', errors='replace', env=env,
                          creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0) as process:
        def forward_output():
            for line in process.stdout:
                print(line, end='')

        reader = threading.Thread(target=forward_output)
        reader.start()
        try:
            while process.poll() is None:
                if cancel.wait(0.2):
                    process.kill()
                    break
        finally:
            process.wait()
            reader.join()
        if cancel.is_set():
            return False
        if process.returncode:
            raise subprocess.CalledProcessError(process.returncode, command)
        return True
