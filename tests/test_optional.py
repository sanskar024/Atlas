import pytest

from atlas.worker import summary


def test_graph_summary():
    pytest.importorskip("langgraph")
    assert summary({"records": []}, ["fabrication"], True) == "No matching evidence."


def test_temporal():
    pytest.importorskip("temporalio")
    import asyncio

    from temporalio.worker.workflow_sandbox import SandboxedWorkflowRunner
    from temporalio.workflow import _Definition

    from atlas.temporal import Rehearsal

    async def prepare():
        SandboxedWorkflowRunner().prepare_workflow(
            _Definition.must_from_class(Rehearsal)
        )

    asyncio.run(prepare())
