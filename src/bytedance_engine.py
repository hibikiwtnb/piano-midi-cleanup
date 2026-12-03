"""Run ByteDance transcription in the panel or in a selected Python environment."""

import os
import sys
from pathlib import Path


def installation_python(folder):
    root = Path(folder)
    executables = ('Scripts/python.exe', 'python.exe') if os.name == 'nt' else ('bin/python', 'bin/python3')
    for env in (root, root / '.venv', root / 'venv'):
        for relative in executables:
            python = env / relative
            if python.is_file():
                return python
    return None


def transcribe(audio_path, output, device, checkpoint):
    import librosa
    import torch
    from piano_transcription_inference import PianoTranscription, sample_rate

    use_cuda = device != 'cpu' and torch.cuda.is_available()
    transcriptor = PianoTranscription(device=torch.device('cuda' if use_cuda else 'cpu'),
                                      checkpoint_path=str(checkpoint))
    audio, _ = librosa.load(audio_path, sr=sample_rate, mono=True)
    transcriptor.transcribe(audio, output)


if __name__ == '__main__':
    transcribe(*sys.argv[1:])
