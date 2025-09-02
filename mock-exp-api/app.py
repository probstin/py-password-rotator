from fastapi import FastAPI, Header, HTTPException, Form

app = FastAPI()


# silly token endpoint for local-only use
@app.post("/oauth2/token")
async def token(
    grant_type: str = Form(...),
    client_id: str = Form(None),
    client_secret: str = Form(None),
    scope: str = Form(None),
):
    if grant_type != "client_credentials":
        raise HTTPException(status_code=400, detail="unsupported_grant_type")
    # no real validation; local-only mock
    return {"access_token": "mock-token", "token_type": "bearer", "expires_in": 3600}


# returns KV path + CF org/space for discovery
@app.get("/v1/apps/{app}/envs/{env}/vault-metadata")
async def vault_meta(app: str, env: str, authorization: str = Header(None)):
    if not authorization:
        raise HTTPException(status_code=401, detail="Missing Authorization")
    return {
        "kv_file_path": f"acme/{app}/{env}",
        "secret_name": "my_db_password",
        "cf_org": "acme",
        "cf_space": env,
    }
