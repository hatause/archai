from fastapi import FastAPI

app = FastAPI(title="ArchMentor AI")

@app.get("/api/v1/health")
def health() -> dict[str, bool]:
    return {"ok": True}

