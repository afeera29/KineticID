import numpy as np

# Simulate 2 people: same pure shape, slightly different constant geometry
# P1 rests at 165 knee angle, P2 rests at 155 knee angle
p1_base = np.sin(np.linspace(0, 10, 100)).reshape(-1, 1) + 165
p2_base = np.sin(np.linspace(0, 10, 100)).reshape(-1, 1) + 155

train_v = p1_base + np.random.randn(100, 1) * 1.5   # Adding natural walking noise
test_p1 = p1_base + np.random.randn(100, 1) * 1.5   # P1 walks again
test_p2 = p2_base + np.random.randn(100, 1) * 1.5   # P2 attempts to fake P1

mean_train = np.mean(train_v, axis=0)
std_train = np.std(train_v, axis=0) + 1e-6

# OLD BAD WAY (Normalizing test to its OWN mean)
z_train_old = (train_v - np.mean(train_v, axis=0)) / (np.std(train_v, axis=0) + 1e-6)
z_test_old_p2 = (test_p2 - np.mean(test_p2, axis=0)) / (np.std(test_p2, axis=0) + 1e-6)
mae_old = np.mean(np.abs(z_train_old - z_test_old_p2))
print("Old MAE for IMPOSER (Pure Shape):", mae_old)

# NEW CORRECT WAY (Standardizing test using Enrolled Profile)
z_train = (train_v - mean_train) / std_train
z_test_p1 = (test_p1 - mean_train) / std_train
z_test_p2 = (test_p2 - mean_train) / std_train

mae_new_p1 = np.mean(np.abs(z_train - z_test_p1))
mae_new_p2 = np.mean(np.abs(z_train - z_test_p2))

print("New MAE for SAME PERSON:", mae_new_p1)
print("New MAE for IMPOSER (with Geometry constraint):", mae_new_p2)
