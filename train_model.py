import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
import pickle

# Load dataset
df = pd.read_csv("dataset/halls.csv")

# Convert columns to numeric if needed
df['rating'] = pd.to_numeric(df['rating'], errors='coerce')
df['capacity'] = pd.to_numeric(df['capacity'], errors='coerce')
df['budget'] = pd.to_numeric(df['budget'], errors='coerce')

# Remove null values
df = df.dropna()

# Features
X = df[['capacity','ac','parking','budget']]

# Target (Classification: Good Hall or Not)
y = (df['rating'] >= 4).astype(int)

# Split data
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

# Train model
model = LogisticRegression(max_iter=1000)
model.fit(X_train, y_train)

# Save model
with open("models/model.pkl", "wb") as f:
    pickle.dump(model, f)

print("Model trained successfully")