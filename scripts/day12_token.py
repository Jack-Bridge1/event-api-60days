
import argparse
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

import jwt


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--scope",
        default="reports:read",
        help="Space-separated permission scopes",
    )
    args = parser.parse_args()

    path = Path(
        os.environ["DAY12_JWT_SECRET_FILE"]
    )
    secret = path.read_text(
        encoding="utf-8"
    ).strip()

    now = datetime.now(timezone.utc)

    claims = {
        "sub": "day12-student",
        "iss": "event-api-study",
        "aud": "event-api",
        "scope": args.scope,
        "iat": now,
        "exp": now + timedelta(minutes=15),
    }

    token = jwt.encode(
        claims,
        secret,
        algorithm="HS256",
    )

    print(token)


if __name__ == "__main__":
    main()
