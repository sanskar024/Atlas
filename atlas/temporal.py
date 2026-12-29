import asyncio
from datetime import timedelta

from temporalio import activity, workflow
from temporalio.common import RetryPolicy


@activity.defn
async def advance(args: list[str]) -> str:
    from atlas.worker import tick

    return await asyncio.to_thread(tick, *args)


@workflow.defn
class Rehearsal:
    def __init__(self):
        self.ready = False

    @workflow.signal
    def approved(self):
        self.ready = True

    @workflow.run
    async def run(self, args: list[str]) -> str:
        async def once(action):
            return await workflow.execute_activity(
                advance,
                [*args, action],
                start_to_close_timeout=timedelta(seconds=15),
                retry_policy=RetryPolicy(maximum_attempts=3),
            )

        try:
            await workflow.wait_condition(
                lambda: self.ready, timeout=timedelta(minutes=15)
            )
            if await once("apply") != "applied_to_sandbox":
                return "approval required"
            return await once("verify")
        except Exception:
            await once("rollback")
            raise


async def main(command="serve", tenant="", key=""):
    from temporalio.client import Client
    from temporalio.worker import Worker

    client = await asyncio.wait_for(Client.connect("127.0.0.1:7233"), 5)
    name = f"atlas-{tenant}-{key}"
    if command == "serve":
        async with Worker(
            client,
            task_queue="atlas",
            workflows=[Rehearsal],
            activities=[advance],
            max_concurrent_activities=2,
        ):
            await asyncio.Event().wait()
    elif command == "start":
        await asyncio.wait_for(
            client.start_workflow(
                Rehearsal.run, [tenant, key], id=name, task_queue="atlas"
            ),
            5,
        )
    elif command == "signal":
        await asyncio.wait_for(
            client.get_workflow_handle(name).signal(Rehearsal.approved), 5
        )


if __name__ == "__main__":
    import sys

    asyncio.run(main(*sys.argv[1:]))
