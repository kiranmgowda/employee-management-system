import numpy as np
import pandas as pd

# Load all CSVs
df0 = pd.read_csv('emg-4/0.csv', header=None)
df1 = pd.read_csv('emg-4/1.csv', header=None)
df2 = pd.read_csv('emg-4/2.csv', header=None)
df3 = pd.read_csv('emg-4/3.csv', header=None)

# Concatenate into a single dataframe
df = pd.concat([df0, df1, df2, df3], axis=0)

# Features and labels
x = df.loc[:, 0:63]
y = df[64]

# Split into train and test
from sklearn.model_selection import train_test_split
x_train, x_test, y_train, y_test = train_test_split(
    x, y, test_size=0.2, random_state=42, stratify=y
)

# Build & optimize RandomForest using GridSearchCV
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import GridSearchCV

param_grid = {
    'max_depth': [2, 4, 8, 16, 32, 64, 128],
    'criterion': ['entropy', 'gini']
}

clf = RandomForestClassifier(
    n_estimators=100, max_features='sqrt', random_state=42
)
gs = GridSearchCV(
    estimator=clf,
    param_grid=param_grid,
    cv=10
)
gs.fit(x_train, y_train)

# Predict and evaluate
y_pred = gs.predict(x_test)
print('Best Parameters:', gs.best_params_)

from sklearn.metrics import classification_report, confusion_matrix
print('Classification Report:\n', classification_report(y_test, y_pred))
print('Confusion Matrix:\n', confusion_matrix(y_test, y_pred))
