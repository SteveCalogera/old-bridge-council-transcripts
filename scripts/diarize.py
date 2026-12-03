"""Detect who-spoke-when in a 16 kHz mono WAV using sherpa-onnx.

Usage: python diarize.py AUDIO.wav OUT.json [threshold] [num_speakers]
  threshold    clustering distance (higher = fewer speakers), default 0.6
  num_speakers fixed speaker count if known; -1 = decide from threshold
"""
import json
import sys
import time
from pathlib import Path

import numpy as np
import sherpa_onnx
import soundfile as sf

ROOT = Path(__file__).resolve().parent.parent
SEG_MODEL = ROOT / "models/diarization/sherpa-onnx-pyannote-segmentation-3-0/model.onnx"
EMB_MODEL = ROOT / "models/diarization/nemo_en_titanet_large.onnx"


def main():
    audio_path, out_path = sys.argv[1], sys.argv[2]
    threshold = float(sys.argv[3]) if len(sys.argv) > 3 else 0.6
    num_speakers = int(sys.argv[4]) if len(sys.argv) > 4 else -1

    config = sherpa_onnx.OfflineSpeakerDiarizationConfig(
        segmentation=sherpa_onnx.OfflineSpeakerSegmentationModelConfig(
            pyannote=sherpa_onnx.OfflineSpeakerSegmentationPyannoteModelConfig(
                model=str(SEG_MODEL)
            ),
            num_threads=4,
        ),
        embedding=sherpa_onnx.SpeakerEmbeddingExtractorConfig(
            model=str(EMB_MODEL), num_threads=4
        ),
        clustering=sherpa_onnx.FastClusteringConfig(
            num_clusters=num_speakers, threshold=threshold
        ),
        min_duration_on=0.3,
        min_duration_off=0.5,
    )
    if not config.validate():
        sys.exit("Invalid diarization config (check model paths)")
    sd = sherpa_onnx.OfflineSpeakerDiarization(config)

    samples, sr = sf.read(audio_path, dtype="float32", always_2d=False)
    if samples.ndim > 1:
        samples = samples.mean(axis=1)
    if sr != sd.sample_rate:
        sys.exit(f"Expected {sd.sample_rate} Hz audio, got {sr}")

    last = [0.0]

    def progress(done, total):
        pct = 100.0 * done / total
        if pct - last[0] >= 5 or done == total:
            last[0] = pct
            print(f"progress {pct:.0f}%", flush=True)
        return 0

    t0 = time.time()
    result = sd.process(np.ascontiguousarray(samples), callback=progress).sort_by_start_time()
    segments = [
        {"start": round(r.start, 2), "end": round(r.end, 2), "speaker": int(r.speaker)}
        for r in result
    ]
    Path(out_path).write_text(json.dumps(segments, indent=1))

    totals = {}
    for s in segments:
        totals[s["speaker"]] = totals.get(s["speaker"], 0) + s["end"] - s["start"]
    print(f"done in {time.time() - t0:.0f}s: {len(segments)} segments, {len(totals)} speakers")
    for spk, secs in sorted(totals.items(), key=lambda kv: -kv[1]):
        print(f"  speaker {spk}: {secs / 60:.1f} min")


if __name__ == "__main__":
    main()
