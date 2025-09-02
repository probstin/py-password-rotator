import subprocess, time
from .config import env, bool_env


def _sh(cmd: list[str], check=True) -> str:
    res = subprocess.run(
        cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True
    )
    if check and res.returncode != 0:
        raise RuntimeError(f"Command failed: {' '.join(cmd)}\n{res.stdout}")
    return res.stdout


def stop_start_cycle(app: str, *, timeout: int = 300):
    if bool_env("CF_SKIP", False):
        print("[cf] Skipping stop/start (CF_SKIP=true)")
        return

    api = env("CF_API", required=True)
    org = env("CF_ORG", required=True)
    space = env("CF_SPACE", required=True)

    _sh(["cf", "api", api], check=False)  # no-op locally
    _sh(["cf", "target", "-o", org, "-s", space], check=False)
    _sh(["cf", "stop", app], check=False)
    _sh(["cf", "start", app], check=False)

    deadline = time.time() + timeout
    while time.time() < deadline:
        out = _sh(["cf", "app", app], check=False).lower()
        if "running" in out and "0 of 0" not in out:
            return
        time.sleep(5)
    raise RuntimeError(f"App {app} failed to reach running state within {timeout}s")
