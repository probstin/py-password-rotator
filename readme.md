# Password Rotator

## Run

```bash
cp .env.example .env
```

```bash
docker compose up -d --build
```

```bash
docker exec -e VAULT_TOKEN=root vault sh -lc '
  export VAULT_ADDR=http://127.0.0.1:8200
  vault secrets enable -version=2 -path=kv kv || true
  vault kv put kv/acme/my-svc/prod username=APPUSER my_db_password=OldPassw0rd\! connect="oracle:1521/FREEPDB1"
  vault kv metadata put -custom-metadata="my_db_password-exp=01/01/2026" kv/acme/my-svc/prod
'
```

```bash
docker compose run --rm rotator python -m src.main --app my-svc --env prod
```

## Verify

### Read PW from Vault

```bash
# show the whole secret (human-readable)
docker exec -e VAULT_TOKEN=root vault sh -lc '
  export VAULT_ADDR=http://127.0.0.1:8200
  vault kv get kv/acme/my-svc/prod
'

# print only the password value (without jq)
docker exec -e VAULT_TOKEN=root vault sh -lc '
  export VAULT_ADDR=http://127.0.0.1:8200
  vault kv get -format=json kv/acme/my-svc/prod | python - <<PY
import sys, json
print(json.load(sys.stdin)["data"]["data"]["my_db_password"])
PY
'
```

### Prove PW Works in Oracle

```bash
# Replace NEWPASS with the value you just read from Vault if you want to test manually
# Or copy/paste the value into the command below.
docker exec oracle bash -lc \
  "echo 'select 1 from dual;' | sqlplus -s APPUSER/NEWPASS@localhost:1521/FREEPDB1"
```

#### Check User Status

```bash
docker exec oracle bash -lc \
  "echo \"select username, account_status from dba_users where username='APPUSER';\" \
   | sqlplus -s sys/Admin12345@localhost:1521/FREEPDB1 as sysdba"
```

```bash
# verify using Expiration API discovery (same as rotator)
docker compose run --rm rotator python -m src.verify --app my-svc --env prod

# or verify with an explicit KV path
docker compose run --rm rotator python -m src.verify --kv-path acme/my-svc/prod
```
