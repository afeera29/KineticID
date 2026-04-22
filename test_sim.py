import numpy as np

# Simulate 5 trained cycles (100 frames, 8 features)
base_movement = np.sin(np.linspace(0, 10, 800))
X_train = np.array([base_movement + np.random.randn(800) * 0.1 for _ in range(5)])

mean_vec = np.mean(X_train, axis=0)

# Simulate current walk of same person
vec_same = base_movement + np.random.randn(800) * 0.1
cos_sim_same = np.dot(mean_vec, vec_same) / (np.linalg.norm(mean_vec) * np.linalg.norm(vec_same) + 1e-6)

# Simulate different person
diff_movement = np.cos(np.linspace(0, 10, 800))
vec_diff = diff_movement + np.random.randn(800) * 0.1
cos_sim_diff = np.dot(mean_vec, vec_diff) / (np.linalg.norm(mean_vec) * np.linalg.norm(vec_diff) + 1e-6)

print(f"Cosine Sim SAME: {cos_sim_same:.4f}")
print(f"Cosine Sim DIFF: {cos_sim_diff:.4f}")
