import numpy as np

person1_baseline = np.array([160.0, 45.0, 10.0, 0.5, 0.2] * 160)
person2_baseline = np.array([150.0, 50.0, 15.0, 0.6, 0.3] * 160)

walk1 = person1_baseline + np.random.randn(800) * 2.0
walk1_again = person1_baseline + np.random.randn(800) * 2.0
walk2 = person2_baseline + np.random.randn(800) * 2.0

d_same = np.linalg.norm(walk1 - walk1_again) / 800
d_diff = np.linalg.norm(walk1 - walk2) / 800

print(f"Norm Dist Same: {d_same:.4f}")
print(f"Norm Dist Diff: {d_diff:.4f}")

mae_same = np.mean(np.abs(walk1 - walk1_again))
mae_diff = np.mean(np.abs(walk1 - walk2))
print(f"MAE Same: {mae_same:.4f}")
print(f"MAE Diff: {mae_diff:.4f}")
