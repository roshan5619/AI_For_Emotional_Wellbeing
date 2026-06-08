# Research — where Aura started

These are the original emotion-classification experiments that seeded the project. They're kept
for provenance and reproducibility; the production app in [`../aura/`](../aura/) supersedes them.

| Script | Approach |
| --- | --- |
| `text_emotion.py` | Fine-tunes DistilBERT on GoEmotions (transformers `Trainer`) |
| `text_emotion_simplified.py` | TF-IDF + Logistic Regression baseline on GoEmotions |
| `voice_emotion.py` | librosa MFCC features + RandomForest on RAVDESS audio |

To run them, download the datasets per [`../Data/README.md`](../Data/README.md). The reusable
parts (voice feature extraction) now live in `aura/emotion/voice_model.py`; the text path was
replaced by a ready-trained model so no per-run training is needed at runtime.
