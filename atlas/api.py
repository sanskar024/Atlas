from fastapi import FastAPI

app = FastAPI(title="Atlas")


@app.get("/smoke")
def smoke():
    from atlas.contract import generate

    resources = [e for e in generate() if e["tenant"] == "north"]
    return {"tenant": "north", "resources": len(resources)}


if __name__ == "__main__":
    print(smoke())
