"""Generate local deployment secrets once. Share the data key only with trusted workers."""

import base64
import os
import secrets
from pathlib import Path


def main():
    path = Path(__file__).with_name(".env")
    try:
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        raise SystemExit("Existing .env preserved. Use the access key from that file.")
    with os.fdopen(fd, "w") as f:
        f.write("POSTGRES_PASSWORD=" + secrets.token_hex(24) + "\n")
        f.write(
            "MATCHER_DATA_KEY="
            + base64.urlsafe_b64encode(os.urandom(32)).decode()
            + "\n"
        )
        f.write("HIRELENS_API_KEY=" + secrets.token_hex(32) + "\n")
    print(
        "Created .env. Keep it private. Open .env to copy HIRELENS_API_KEY for login."
    )


if __name__ == "__main__":
    main()
