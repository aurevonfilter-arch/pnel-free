import secrets
import sys

from app.security import generate_encryption_key


def main(argv: list[str]) -> int:
    if len(argv) == 2 and argv[1] == "gen-key":
        print("ENCRYPTION_KEY=" + generate_encryption_key())
        return 0
    if len(argv) == 2 and argv[1] == "gen-secret":
        print("SECRET_KEY=" + secrets.token_urlsafe(48))
        return 0
    print("usage: python -m app.cli [gen-key|gen-secret]")
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
