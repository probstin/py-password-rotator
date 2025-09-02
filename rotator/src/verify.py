#!/usr/bin/env python3
import argparse, sys
from .config import env
from .vault_kv import get_secret
from .oracle_client import alter_password  # we'll re-use a connect to prove the creds
import oracledb


def connect_only(username: str, password: str, dsn: str):
    conn = oracledb.connect(user=username, password=password, dsn=dsn)
    cur = conn.cursor()
    cur.execute("select 1 from dual")
    cur.fetchall()
    cur.close()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--kv-path", required=False, help='kv path like "acme/my-svc/prod"'
    )
    parser.add_argument("--app", required=False)
    parser.add_argument("--env", required=False, dest="env_name")
    args = parser.parse_args()

    kv_mount = env("KV_MOUNT", "kv")
    secret_name = env("SECRET_NAME", "my_db_password")

    # Resolve KV path: prefer explicit --kv-path; otherwise use mock Exp API just like main.py
    kv_path = args.kv_path
    if not kv_path:
        from .main import get_oauth_token, get_app_meta

        if not (args.app and args.env_name):
            raise SystemExit("Provide --kv-path OR both --app and --env")
        tok = get_oauth_token()
        meta = get_app_meta(tok, args.app, args.env_name)
        kv_path = meta["kv_file_path"]

    data, _ = get_secret(kv_mount, kv_path)
    username = data.get("username")
    password = data.get(secret_name)
    dsn = data.get("connect") or env("ORACLE_DSN", "")
    if not all([username, password, dsn]):
        raise RuntimeError(
            f"Vault {kv_mount}/{kv_path} missing one of: username, {secret_name}, connect/ORACLE_DSN"
        )

    print(
        f"[verify] Testing login for user={username} dsn={dsn} using password from {kv_mount}/{kv_path}:{secret_name}"
    )
    connect_only(username, password, dsn)
    print("✅ DB login succeeded with password stored in Vault.")


if __name__ == "__main__":
    sys.exit(main())
