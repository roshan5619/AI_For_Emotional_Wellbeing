import os
import librosa
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report

# Define emotion labels
emotion_map = {
    '01': 'neutral', '02': 'calm', '03': 'happy', '04': 'sad',
    '05': 'angry', '06': 'fearful', '07': 'disgust', '08': 'surprised'
}

# Load the RAVDESS dataset (update path to dataset folder)
def load_data(data_path):
    features = []
    labels = []
    for file in os.listdir(data_path):
        if file.endswith(".wav"):
            # Extract emotion from file name
            emotion = emotion_map[file.split("-")[2]]
            file_path = os.path.join(data_path, file)
            # Load audio file
            y, sr = librosa.load(file_path, sr=None)
            # Extract features
            mfccs = np.mean(librosa.feature.mfcc(y=y, sr=sr, n_mfcc=40).T, axis=0)
            features.append(mfccs)
            labels.append(emotion)
    return np.array(features), np.array(labels)

# Load dataset
data_path = "Data/Audio_datasets/Actor_01"  # Update this path
features, labels = load_data(data_path)

# Split into training and testing sets
X_train, X_test, y_train, y_test = train_test_split(features, labels, test_size=0.2, random_state=42)

# Train a Random Forest Classifier
model = RandomForestClassifier(n_estimators=100, random_state=42)
model.fit(X_train, y_train)

# Evaluate the model
y_pred = model.predict(X_test)
print(classification_report(y_test, y_pred))

# Test the model with a sample audio file
def predict_emotion(audio_file):
    y, sr = librosa.load(audio_file, sr=None)
    mfccs = np.mean(librosa.feature.mfcc(y=y, sr=sr, n_mfcc=40).T, axis=0)
    prediction = model.predict([mfccs])[0]
    return prediction

# Example test
test_audio = "Data/Audio_datasets/Actor_22/03-01-01-01-01-01-22.wav"  # Update this path
print("Predicted Emotion:", predict_emotion(test_audio))
