from fastapi import FastAPI

app = FastAPI()


@app.get("/actuator/health")
def health():
    return {"status": "UP"}
