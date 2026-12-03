#!/bin/bash
# One-time setup for council meeting transcription (macOS, Apple Silicon).
# Safe to re-run: it skips anything already installed.
set -euo pipefail
cd "$(dirname "$0")"

say() { printf "\n==> %s\n" "$*"; }

command -v brew >/dev/null || { echo "Homebrew is required: https://brew.sh"; exit 1; }

say "Homebrew packages (ffmpeg, whisper.cpp)"
for pkg in ffmpeg whisper-cpp; do
  brew list --formula "$pkg" >/dev/null 2>&1 && echo "$pkg already installed" || brew install "$pkg"
done

say "Python environment"
[ -x .venv/bin/python ] || python3 -m venv .venv
.venv/bin/pip install -q --upgrade pip
.venv/bin/pip install -q sherpa-onnx numpy soundfile scipy
echo "ok"

say "Models"
mkdir -p models/diarization
fetch() {  # url dest
  if [ -s "$2" ]; then echo "have $(basename "$2")"; else
    echo "downloading $(basename "$2")"; curl -fL --progress-bar -o "$2.part" "$1" && mv "$2.part" "$2"; fi
}
fetch "https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-large-v3-turbo.bin" \
      models/ggml-large-v3-turbo.bin
fetch "https://github.com/k2-fsa/sherpa-onnx/releases/download/speaker-recongition-models/nemo_en_titanet_large.onnx" \
      models/diarization/nemo_en_titanet_large.onnx
SEG=models/diarization/sherpa-onnx-pyannote-segmentation-3-0
if [ -s "$SEG/model.onnx" ]; then echo "have speaker segmentation model"; else
  echo "downloading speaker segmentation model"
  curl -fsSL "https://github.com/k2-fsa/sherpa-onnx/releases/download/speaker-segmentation-models/sherpa-onnx-pyannote-segmentation-3-0.tar.bz2" \
    | tar xjf - -C models/diarization
fi

chmod +x transcribe.sh
say "Setup complete. Run:  ./transcribe.sh \"/path/to/meeting video.mp4\""
