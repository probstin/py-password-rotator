#!/usr/bin/env python3
import argparse, datetime, time, requests
from .config import env
from .http_client import request as http
from .passwords import generate_password
from .vault_kv import get_secret, put_secret, patch_metadata
from .oracle_client import alter_password
from . import cf_cli


def get_oauth_token() -> str:
    token_url = env("EXP_TOKEN_URL", required=True)
    cid = env("EXP_CLIENT_ID", required=True)
    csec = env("EXP_CLIENT_SECRET", required=True)
    scope = env("EXP_OAUTH_SCOPE", "")
    cert = (
        (env("EXP_CLIENT_CERT"), env("EXP_CLIENT_KEY"))
        if env("EXP_CLIENT_CERT") and env("EXP_CLIENT_KEY")
        else None
    )
    verify = env("EXP_CA_BUNDLE") or True
    data = {"grant_type": "client_credentials", "client_id": cid, "client_secret": csec}
    if scope:
        data["scope"] = scope
    r = http(
        "POST",
        token_url,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        cert=cert,
        verify=verify,
        data=data,
        expected=(200,),
    )
    return r.json()["access_token"]


def get_app_meta(access_token: str, app: str, env_name: str) -> dict:
    base = env("EXP_API_BASE", required=True).rstrip("/")
    cert = (
        (env("EXP_CLIENT_CERT"), env("EXP_CLIENT_KEY"))
        if env("EXP_CLIENT_CERT") and env("EXP_CLIENT_KEY")
        else None
    )
    verify = env("EXP_CA_BUNDLE") or True
    url = f"{base}/v1/apps/{app}/envs/{env_name}/vault-metadata"
    r = http(
        "GET",
        url,
        headers={"Authorization": f"Bearer {access_token}"},
        cert=cert,
        verify=verify,
        expected=(200,),
    )
    return r.json()


def healthcheck():
    url = env("APP_HEALTHCHECK_URL", "")
    if not url:
        return
    for _ in range(40):
        try:
            if requests.get(url, timeout=5).status_code == 200:
                return
        except Exception:
            pass
        time.sleep(3)
    raise RuntimeError("Health check never returned 200 OK")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--app", required=True)
    parser.add_argument("--env", required=True, dest="env_name")
    parser.add_argument("--kv-path", required=False)
    args = parser.parse_args()

    kv_mount = env("KV_MOUNT", "kv")
    secret_name = env("SECRET_NAME", "my_db_password")

    if not args.kv_path:
        tok = get_oauth_token()
        meta = get_app_meta(tok, args.app, args.env_name)
        kv_path = meta["kv_file_path"]  # e.g. org/app/env
        # CF org/space returned by mock meta; cf_cli reads from env for real use
    else:
        kv_path = args.kv_path

    # Pull DB creds from Vault
    data, _ = get_secret(kv_mount, kv_path)
    username = data.get("username")
    old_password = data.get(secret_name)
    dsn = data.get("connect") or env("ORACLE_DSN", "")
    if not all([username, old_password, dsn]):
        raise RuntimeError(
            f"Vault {kv_mount}/{kv_path} missing one of: username, {secret_name}, connect/ORACLE_DSN"
        )

    # Generate new password + expiration tag
    new_password = generate_password(16)
    expiry_days = int(env("EXPIRY_DAYS", "90"))
    expiry_fmt = env("EXPIRY_FORMAT", "%m/%d/%Y")
    exp_tag_key = f"{secret_name}-exp"
    exp_tag_val = (
        datetime.datetime.utcnow() + datetime.timedelta(days=expiry_days)
    ).strftime(expiry_fmt)

    # Stop / start (skipped locally)
    cf_cli.stop_start_cycle(args.app)

    # Rotate in Oracle
    alter_password(username, old_password, new_password, dsn)

    # Update Vault: data + custom metadata
    new_data = data.copy()
    new_data[secret_name] = new_password
    put_secret(kv_mount, kv_path, new_data)
    patch_metadata(kv_mount, kv_path, {exp_tag_key: exp_tag_val})

    # Post-start health check (mock)
    healthcheck()
    print(
        f"✅ Rotation complete. Updated {kv_mount}/{kv_path} key '{secret_name}', tagged {exp_tag_key}={exp_tag_val}"
    )


if __name__ == "__main__":
    main()
