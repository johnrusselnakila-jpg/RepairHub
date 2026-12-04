
from pathlib import Path
import base64
import secrets

env_path = Path(".env")

if not env_path.exists():
    raise FileNotFoundError(".env file was not found.")

content = env_path.read_text(encoding="utf-8")

if any(
    line.strip().startswith("SERIAL_ENCRYPTION_KEY=")
    for line in content.splitlines()
):
    print("SERIAL_ENCRYPTION_KEY already exists. No changes made.")
else:
    key = base64.urlsafe_b64encode(
        secrets.token_bytes(32)
    ).decode("ascii")

    with env_path.open("a", encoding="utf-8") as file:
        file.write("\nSERIAL_ENCRYPTION_KEY=" + key + "\n")

    print("AES-256 encryption key successfully added to .env.")
    print("Keep your .env file private. Do not share its contents.")
