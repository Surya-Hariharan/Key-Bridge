"""
Generate secure Argon2id password hashes for seed data
Run this to create proper hashes for default users
"""

from argon2 import PasswordHasher

# Initialize with same parameters as production
ph = PasswordHasher(
    time_cost=3,
    memory_cost=65536,
    parallelism=4,
    hash_len=32,
    salt_len=16
)

# Generate hashes for default passwords
admin_password = "Admin@KeyBridge2025"
user_password = "TestUser@2025"

admin_hash = ph.hash(admin_password)
user_hash = ph.hash(user_password)

print("=" * 80)
print("SEED DATA PASSWORD HASHES")
print("=" * 80)
print()
print("Admin User (admin@keybridge.local):")
print(f"  Password: {admin_password}")
print(f"  Hash: {admin_hash}")
print()
print("Test User (testuser@gmail.com):")
print(f"  Password: {user_password}")
print(f"  Hash: {user_hash}")
print()
print("=" * 80)
print("Copy these hashes to sql/schema/09_seed_data.sql")
print("=" * 80)
