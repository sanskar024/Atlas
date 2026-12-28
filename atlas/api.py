from fastapi import FastAPI

app = FastAPI(title="Atlas")


@app.get("/smoke")
def smoke():
    resources = ["archive", "billing", "team", "production"]
    return {"tenant": "north", "resources": len(resources)}


if __name__ == "__main__":
    print(smoke())
