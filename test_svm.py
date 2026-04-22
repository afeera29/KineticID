import numpy as np
from sklearn.svm import OneClassSVM
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline

# 5 samples of 800 features (100 frames * 8 features)
X_train = np.random.randn(5, 800) * 0.1 + 5.0  # Mean 5.0, small variance

# Train
model = make_pipeline(StandardScaler(), OneClassSVM(nu=0.1, kernel="rbf", gamma="scale"))
model.fit(X_train)

# Test with slightly different sample
X_test = X_train[0] + np.random.randn(800) * 0.05
score = model.decision_function([X_test])[0]

print("RBF scale score:", score)

# Test with gamma=0.01
model2 = make_pipeline(StandardScaler(), OneClassSVM(nu=0.5, kernel="rbf", gamma=0.001))
model2.fit(X_train)
score2 = model2.decision_function([X_test])[0]
print("RBF 0.001 score:", score2)

# linear kernel
model3 = make_pipeline(StandardScaler(), OneClassSVM(nu=0.1, kernel="linear"))
model3.fit(X_train)
score3 = model3.decision_function([X_test])[0]
print("Linear score:", score3)
