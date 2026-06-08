import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report

# Load the dataset
data_path = "C:/Users/rosha/Documents/M.Tech/Mahindra University/Projects/AI_for_Emotional_Well_being/Data/text_datasets/go_emotions_dataset.csv"  # Update path if needed
data = pd.read_csv(data_path)

# Filter rows with exactly one emotion
emotion_columns = data.columns[3:]  # All emotion columns start from index 3
data['emotion_count'] = data[emotion_columns].sum(axis=1)
filtered_data = data[data['emotion_count'] == 1].copy()

# Map emotions to a single label
filtered_data['emotion'] = filtered_data[emotion_columns].idxmax(axis=1)

# Preprocess text (lowercase and remove special characters)
filtered_data['cleaned_text'] = filtered_data['text'].str.replace(r"[^a-zA-Z0-9\s]", "", regex=True).str.lower()

# Reduce dataset size for faster training (optional)
filtered_data = filtered_data.sample(n=5000, random_state=42)  # Use 5,000 samples for training

# Split the data into train and test sets
train_texts, test_texts, train_labels, test_labels = train_test_split(
    filtered_data['cleaned_text'], filtered_data['emotion'], test_size=0.2, random_state=42
)

# Vectorize text data using TF-IDF
vectorizer = TfidfVectorizer(max_features=5000)  # Limit to 5,000 features for speed
X_train = vectorizer.fit_transform(train_texts)
X_test = vectorizer.transform(test_texts)

# Train a Logistic Regression model
model = LogisticRegression(max_iter=1000)  # Increase max_iter for convergence
model.fit(X_train, train_labels)

# Evaluate the model
predictions = model.predict(X_test)
print(classification_report(test_labels, predictions))

# Test the model with an example
def predict_emotion(text):
    text_vectorized = vectorizer.transform([text])
    predicted_emotion = model.predict(text_vectorized)[0]
    return predicted_emotion

# Example test
test_text = "I am so happy and excited about my new project!"
print("Predicted Emotion:", predict_emotion(test_text))
