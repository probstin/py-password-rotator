from typing import Tuple
from .config import env
from .http_client import request as http


def _headers():
    h = {"X-Vault-Token": env("VAULT_TOKEN", required=True)}
    ns = env("VAULT_NAMESPACE", "")
    if ns:
        h["X-Vault-Namespace"] = ns
    return h


def _base() -> str:
    return env("VAULT_ADDR", required=True).rstrip("/")


def _verify():
    ca = env("VAULT_CA_BUNDLE", "")
    return ca or True


def kv2_data_path(mount: str, spath: str) -> str:
    return f"/v1/{mount}/data/{spath}"


def kv2_meta_path(mount: str, spath: str) -> str:
    return f"/v1/{mount}/metadata/{spath}"


def get_secret(mount: str, path: str) -> Tuple[dict, dict]:
    url = _base() + kv2_data_path(mount, path)
    r = http("GET", url, headers=_headers(), verify=_verify(), expected=(200,))
    body = r.json()
    return body["data"]["data"], body["data"]["metadata"]


def put_secret(mount: str, path: str, data: dict):
    url = _base() + kv2_data_path(mount, path)
    http("POST", url, headers=_headers(), verify=_verify(), json_body={"data": data})


def patch_metadata(mount: str, path: str, custom_metadata: dict):
    url = _base() + kv2_meta_path(mount, path)
    http(
        "POST",
        url,
        headers=_headers(),
        verify=_verify(),
        json_body={"custom_metadata": custom_metadata},
    )
