import oracledb


def alter_password(username: str, old_password: str, new_password: str, dsn: str):
    conn = oracledb.connect(user=username, password=old_password, dsn=dsn)
    cur = conn.cursor()
    cur.execute(f'ALTER USER "{username}" IDENTIFIED BY "{new_password}"')
    conn.commit()
    cur.close()
    conn.close()
