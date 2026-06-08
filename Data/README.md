# Datasets

These datasets back the original research experiments in [`../research/`](../research/). They
are **not committed** (they're large and freely available); download them here if you want to
re-run the research scripts. Aura's runtime product does **not** require them — it uses a
ready-trained text model and the bundled demo.

## text_datasets/go_emotions_dataset.csv
GoEmotions — 58k Reddit comments labeled with 27 emotions + neutral.
- Source: https://github.com/google-research/google-research/tree/master/goemotions
- Place the CSV at `Data/text_datasets/go_emotions_dataset.csv`.

## Audio_datasets/ (RAVDESS)
Ryerson Audio-Visual Database of Emotional Speech and Song (speech, `.wav`).
- Source: https://zenodo.org/record/1188976
- Extract the `Actor_01` … `Actor_24` folders under `Data/Audio_datasets/`.
- Emotion is encoded in the 3rd field of each filename (see
  `aura/emotion/voice_model.py::RAVDESS_EMOTIONS`).
