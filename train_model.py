import pandas as pd
import pickle

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

# DATA LOAD
data = pd.read_csv("data.csv")

# INPUT + OUTPUT
X = data["text"]
y = data["label"]

# TEXT TO NUMBER CONVERSION
vectorizer = TfidfVectorizer()

X_vector = vectorizer.fit_transform(X)

# MODEL CREATE
model = LogisticRegression()

# TRAIN MODEL
model.fit(X_vector, y)

# SAVE MODEL
pickle.dump(model, open("fake_news_model.pkl", "wb"))

# SAVE VECTORIZER
pickle.dump(vectorizer, open("vectorizer.pkl", "wb"))

print("Model Trained Successfully")
