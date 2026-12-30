"""Promote an existing, verified Key-Bridge user using an operator DB connection."""
import argparse
import os

from dotenv import dotenv_values
import psycopg2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("email", help="Email of an existing verified and active account")
    args = parser.parse_args()
    dsn = os.environ.get("DB_URL") or dotenv_values(os.getenv("ENV_FILE", ".env")).get("DB_URL")
    if not dsn:
        parser.error("DB_URL is required")
    with psycopg2.connect(dsn) as connection, connection.cursor() as cursor:
        cursor.execute(
            """UPDATE users SET role = 'ADMIN' WHERE email = %s AND email_verified AND is_active
               RETURNING id""", (args.email.strip().lower(),),
        )
        person = cursor.fetchone()
        if not person:
            parser.exit(1, "No active verified account matched.\n")
        cursor.execute("UPDATE refresh_tokens SET revoked = TRUE WHERE user_id = %s", person)
    print("Administrator role assigned. Sign in again to use it.")


if __name__ == "__main__":
    main()
