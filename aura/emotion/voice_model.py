"""Voice emotion check-in.

Refactored from the original ``research/voice_emotion.py`` (librosa MFCC features +
RandomForest on the RAVDESS dataset). Here the feature extraction is reusable and a tiny
in-memory model can be trained on demand from a RAVDESS folder. librosa is imported lazily so
the rest of Aura runs without audio dependencies installed.
"""
from __future__ import annotations

import os
from dataclasses import dataclass

# RAVDESS encodes the emotion as the 3rd field of the filename.
RAVDESS_EMOTIONS = {
    "01": "neutral", "02": "neutral", "03": "joy", "04": "sadness",
    "05": "anger", "06": "fear", "07": "disgust", "08": "surprise",
}


@dataclass
class VoiceResult:
    label: str
    score: float

    def as_dict(self) -> dict:
        return {"label": self.label, "score": round(self.score, 4)}


def extract_features(audio_path: str):
    """Return a 40-dim mean-MFCC vector for a wav file (lifted from the research script)."""
    import librosa
    import numpy as np

    y, sr = librosa.load(audio_path, sr=None)
    mfccs = np.mean(librosa.feature.mfcc(y=y, sr=sr, n_mfcc=40).T, axis=0)
    return mfccs


def train_from_ravdess(data_dir: str):
    """Train a RandomForest voice-emotion classifier from a directory of RAVDESS wavs.

    Returns the fitted model, or raises if no audio is found.
    """
    import numpy as np
    from sklearn.ensemble import RandomForestClassifier

    features, labels = [], []
    for root, _dirs, files in os.walk(data_dir):
        for file in files:
            if not file.endswith(".wav"):
                continue
            code = file.split("-")[2] if len(file.split("-")) > 2 else None
            if code not in RAVDESS_EMOTIONS:
                continue
            features.append(extract_features(os.path.join(root, file)))
            labels.append(RAVDESS_EMOTIONS[code])

    if not features:
        raise FileNotFoundError(f"No RAVDESS .wav files found under {data_dir!r}")

    model = RandomForestClassifier(n_estimators=100, random_state=42)
    model.fit(np.array(features), np.array(labels))
    return model


def predict(model, audio_path: str) -> VoiceResult:
    """Predict an emotion for a single wav file using a trained model."""
    feats = extract_features(audio_path).reshape(1, -1)
    label = str(model.predict(feats)[0])
    score = 1.0
    if hasattr(model, "predict_proba"):
        proba = model.predict_proba(feats)[0]
        score = float(max(proba))
    return VoiceResult(label=label, score=score)
