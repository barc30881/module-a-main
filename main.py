from fastapi import FastAPI

app = FastAPI(title="Module A")

@app.get("/")
def read_root():
    """
    Root endpoint to confirm the service is running.
    """
    return {"message": "Welcome to Module A. The environment is running correctly."}
