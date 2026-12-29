import hashlib
import json
import random
from pathlib import Path
from typing import Annotated, Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, TypeAdapter

Name = Annotated[str, Field(pattern=r"^[a-zA-Z0-9_.-]{1,80}$")]


class Base(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    version: str = Field(pattern=r"^1\.\d+$")
    tenant: Name
    source: Literal["aws", "k8s", "tf"]
    account: Name
    region: Name
    id: Name
    revision: int = Field(gt=0, lt=2**63, strict=True)
    observed: AwareDatetime
    event: Name
    owner: Name | None
    kind: Literal["storage", "role", "service", "namespace"]


class Snapshot(Base):
    type: Literal["snapshot"]
    data: dict[str, bool | int | str | None]


class Relationship(Base):
    type: Literal["relationship"]
    relation: Literal["depends_on", "owned_by", "deployed_in"]
    target: Name
    expires: AwareDatetime | None = None


class Tombstone(Base):
    type: Literal["delete"]


class Change(Snapshot):
    type: Literal["change"]


adapter = TypeAdapter(
    Annotated[Snapshot | Relationship | Tombstone | Change, Field(discriminator="type")]
)
fields = {
    "encrypted",
    "retention",
    "limits",
    "classification",
    "critical",
    "computed",
    "depends_on",
    "deployed_in",
}


def parse(raw):
    try:
        item = adapter.validate_python(raw)
        if hasattr(item, "data"):
            item.data = {k: v for k, v in item.data.items() if k in fields}
            for key, v in item.data.items():
                if v is None:
                    continue
                if key in ("critical", "encrypted", "limits") and type(v) is not bool:
                    return None
                if key == "retention" and type(v) is not int:
                    return None
                if key == "classification" and v not in (
                    "private",
                    "public",
                    "internal",
                ):
                    return None
                if key in ("depends_on", "deployed_in") and not TypeAdapter(
                    Name
                ).validate_python(v):
                    return None
            item.data.pop("computed", None)
        return item
    except (ValueError, TypeError):
        return None


def digest(obj):
    return hashlib.sha256(
        json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def generate(seed=42):
    rng = random.Random(seed)
    return [
        dict(
            version="1.0",
            tenant=t,
            account="demo",
            region="local",
            source=s,
            id=i,
            event=f"e{rng.getrandbits(64)}",
            revision=1,
            kind=k,
            type="snapshot",
            owner="team",
            observed="2025-01-01T00:00:00Z",
            data=d,
        )
        for t in ("north", "south")
        for s, i, k, d in [
            (
                "aws",
                "archive",
                "storage",
                dict(
                    encrypted=True,
                    retention=30,
                    classification="private",
                    critical=True,
                ),
            ),
            ("aws", "team", "role", {}),
            (
                "k8s",
                "billing",
                "service",
                dict(limits=True, depends_on="archive", deployed_in="production"),
            ),
            ("k8s", "production", "namespace", {}),
        ]
    ]


def manifest():
    return {
        t: dict(count=len(rows), sha256=digest(rows))
        for t in ("north", "south")
        for rows in [[e for e in generate() if e["tenant"] == t]]
    }


if __name__ == "__main__":
    for name, obj in [("manifest", manifest()), ("schema-v1", adapter.json_schema())]:
        Path(name + ".json").write_text(json.dumps(obj, indent=2) + "\n")
