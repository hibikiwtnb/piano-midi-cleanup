"""Locate Transkun V2 and run it with the Python installation that owns its model."""

import importlib.util
import os
import sys
from dataclasses import dataclass
from pathlib import Path

from engine_process import run_engine


@dataclass(frozen=True)
class Installation:
    python: Path
    package: Path
    folder: Path | None = None

    def missing_file(self):
        for path in (self.python, self.package / 'transcribe.py',
                     self.package / 'pretrained/2.0.pt', self.package / 'pretrained/2.0.conf'):
            if not path.is_file() or not path.stat().st_size:
                return path
        return None


def locate(folder=''):
    if folder:
        root = Path(folder)
        venv = root / '.venv'
        if os.name == 'nt':
            return Installation(venv / 'Scripts/python.exe', venv / 'Lib/site-packages/transkun', root)
        for package in venv.glob('lib/python*/site-packages/transkun'):
            return Installation(venv / 'bin/python', package, root)
        return None
    spec = importlib.util.find_spec('transkun')
    if spec and spec.origin:
        return Installation(Path(sys.executable), Path(spec.origin).parent)
    return None


def transcribe(installation, audio, output, device, cancel):
    env = os.environ.copy()
    # Keep the portable installation's temp files and caches beside its launcher.
    if installation.folder and (installation.folder / 'transcribe.cmd').is_file():
        root = installation.folder
        env.update(TEMP=str(root / 'tmp'), TMP=str(root / 'tmp'),
                   MPLCONFIGDIR=str(root / 'cache/matplotlib'), TORCH_HOME=str(root / 'cache/torch'),
                   PYTHONPYCACHEPREFIX=str(root / 'cache/pycache'))
    command = [str(installation.python), '-u', __file__, audio, output, device,
               str(installation.package / 'pretrained')]
    return run_engine(command, cancel, env)


if __name__ == '__main__':
    import torch
    from transkun.transcribe import main

    audio, output, device, pretrained = sys.argv[1:]
    if device == 'auto':
        device = 'cuda' if torch.cuda.is_available() else 'cpu'
    sys.argv[1:] = [audio, output, '--device', device, '--weight', str(Path(pretrained) / '2.0.pt'),
                    '--conf', str(Path(pretrained) / '2.0.conf')]
    main()
