import numpy as np
from scipy.stats import pearsonr

# Simulate human pose vectors
# Most values are large constants (e.g. knee angle ~ 160) + small walking variance
person1_baseline = np.array([160.0, 45.0, 10.0, 0.5, 0.2] * 160) # 800 features
person2_baseline = np.array([150.0, 50.0, 15.0, 0.6, 0.3] * 160)

walk1 = person1_baseline + np.random.randn(800) * 2.0
walk1_again = person1_baseline + np.random.randn(800) * 2.0
walk2 = person2_baseline + np.random.randn(800) * 2.0

def cos_sim(v1, v2):
    return np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2))

def pearson(v1, v2):
    v1_c = v1 - np.mean(v1)
    v2_c = v2 - np.mean(v2)
    return np.dot(v1_c, v2_c) / (np.linalg.norm(v1_c) * np.linalg.norm(v2_c))

print("Raw Cosine Sim:")
print("Same:", cos_sim(walk1, walk1_again))
print("Diff:", cos_sim(walk1, walk2))

print("\nPearson Correlation:")
print("Same:", pearson(walk1, walk1_again))
print("Diff:", pearson(walk1, walk2))
