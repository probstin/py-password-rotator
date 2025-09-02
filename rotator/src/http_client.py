from typing import Iterable
import requests


def request(
    method: str,
    url: str,
    *,
    headers=None,
    cert=None,
    verify=None,
    json_body=None,
    data=None,
    expected: Iterable[int] = (200, 201, 204),
    timeout=30,
):
    r = requests.request(
        method,
        url,
        headers=headers,
        json=json_body,
        data=data,
        cert=cert,
        verify=verify,
        timeout=timeout,
    )
    if r.status_code not in expected:
        raise RuntimeError(f"{method} {url} -> {r.status_code}: {r.text}")
    return r
