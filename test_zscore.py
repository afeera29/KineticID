import numpy as np

# simulate 2 different people 100 frames, 8 features
p1_base = np.sin(np.linspace(0, 10, 100)).reshape(-1, 1) * np.arange(1, 9) + [0.5, 0.3, 5.0, 160.0, 0.1, 0.2, 0.1, 0.8]
p2_base = np.cos(np.linspace(0, 10, 100)).reshape(-1, 1) * np.arange(1, 9) + [0.6, 0.4, 10.0, 150.0, 0.2, 0.3, 0.2, 0.9]

train_c = p1_base + np.random.randn(100, 8) * 0.1
test_same = p1_base + np.random.randn(100, 8) * 0.5
test_diff = p2_base + np.random.randn(100, 8) * 0.5

def z_score_mae_sim(v1, v2):
    v1_reshaped = v1.reshape(100, 8)
    v2_reshaped = v2.reshape(100, 8)
    
    # Standardize each feature over time
    z1 = (v1_reshaped - np.mean(v1_reshaped, axis=0)) / (np.std(v1_reshaped, axis=0) + 1e-6)
    z2 = (v2_reshaped - np.mean(v2_reshaped, axis=0)) / (np.std(v2_reshaped, axis=0) + 1e-6)
    
    mae = np.mean(np.abs(z1 - z2))
    # Map to 0-1
    return np.exp(-mae), mae

conf_same, mae_same = z_score_mae_sim(train_c.flatten(), test_same.flatten())
conf_diff, mae_diff = z_score_mae_sim(train_c.flatten(), test_diff.flatten())

print(f"SAME: conf={conf_same:.4f}, mae={mae_same:.4f}")
print(f"DIFF: conf={conf_diff:.4f}, mae={mae_diff:.4f}")
