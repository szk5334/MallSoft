#!/bin/sh
# downloads the Kokoro-82M model (int8) and its voices into models/
set -e
cd "$(dirname "$0")"; mkdir -p models
U=https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
for f in kokoro-v1.0.int8.onnx voices-v1.0.bin; do
  [ -s "models/$f" ] || curl -L -o "models/$f" "$U/$f"
done
ls -l models
