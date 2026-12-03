"""Compute one voice embedding per speech segment.

Usage: python embed.py AUDIO.wav SEGMENTS.json OUT.npz
Segments shorter than MIN_SEC get no embedding (marked invalid).
"""
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import sherpa_onnx
import soundfile as sf

ROOT = Path(__file__).resolve().parent.parent
EMB_MODEL = ROOT / "models/diarization/nemo_en_titanet_large.onnx"
MIN_SEC = 0.8
MAX_SEC = 20.0  # long segments: embed a centred 20 s window


def main():
    audio_path, seg_path, out_path = sys.argv[1:4]
    segs = json.loads(Path(seg_path).read_text())
    samples, sr = sf.read(audio_path, dtype="float32")
    ext = sherpa_onnx.SpeakerEmbeddingExtractor(
        sherpa_onnx.SpeakerEmbeddingExtractorConfig(model=str(EMB_MODEL), num_threads=2)
    )

    def embed(seg):
        dur = seg["end"] - seg["start"]
        if dur < MIN_SEC:
            return None
        mid = (seg["start"] + seg["end"]) / 2
        half = min(dur, MAX_SEC) / 2
        a, b = int((mid - half) * sr), int((mid + half) * sr)
        stream = ext.create_stream()
        stream.accept_waveform(sr, samples[a:b])
        stream.input_finished()
        return np.array(ext.compute(stream), dtype=np.float32)

    with ThreadPoolExecutor(max_workers=4) as pool:
        embs = list(pool.map(embed, segs))

    dim = next(e.shape[0] for e in embs if e is not None)
    valid = np.array([e is not None for e in embs])
    mat = np.stack([e if e is not None else np.zeros(dim, np.float32) for e in embs])
    np.savez(out_path, emb=mat, valid=valid)
    print(f"{valid.sum()} of {len(segs)} segments embedded (dim {dim})")


if __name__ == "__main__":
    main()
