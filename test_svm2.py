import numpy as np
from sklearn.svm import OneClassSVM
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline

X_train = np.random.randn(5, 800) * 0.1 + 5.0  

model = make_pipeline(StandardScaler(), OneClassSVM(nu=0.01, kernel="rbf", gamma=0.001))
model.fit(X_train)

X_test_same = X_train[0] + np.random.randn(800) * 0.05
score_same = model.decision_function([X_test_same])[0]

X_test_diff = np.random.randn(800) * 0.1 + 2.0
score_diff = model.decision_function([X_test_diff])[0]

print(f"Same: {score_same:.4f}, Diff: {score_diff:.4f}")
