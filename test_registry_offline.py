"""Run with python -m unittest test_registry_offline. No live services needed."""

from unittest import IsolatedAsyncioTestCase

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from registry_service.models import AgentDB, Base, CapabilityDB
from registry_service.service import deregister_agent, discover_agents_by_capability


class RegistryTests(IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        engine = create_async_engine("sqlite+aiosqlite:///:memory:")
        self.addAsyncCleanup(engine.dispose)
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
        self.db = AsyncSession(engine, expire_on_commit=False)
        self.addAsyncCleanup(self.db.close)

    async def register(self, name, *skills, status="HEALTHY"):
        agent = AgentDB(
            name=name,
            url=f"https://{name}.example.org",
            agent_card="{}",
            status=status,
            capabilities=[CapabilityDB(capability=skill) for skill in skills],
        )
        self.db.add(agent)
        await self.db.commit()
        return agent

    async def test_only_healthy_matches_are_discovered(self):
        expected = await self.register("online", "weather")
        await self.register("offline", "weather", status="UNHEALTHY")
        await self.register("other", "coding")
        matches = await discover_agents_by_capability("weather", self.db)
        self.assertEqual(matches, [expected])

    async def test_repeated_capability_returns_each_agent_once(self):
        first = await self.register("first", "coding", "coding")
        second = await self.register("second", "coding")
        matches = await discover_agents_by_capability("coding", self.db)
        self.assertCountEqual(matches, [first, second])

    async def test_removal_cleans_up_only_the_target_capabilities(self):
        target = await self.register("target", "coding", "weather")
        survivor = await self.register("survivor", "coding")
        self.assertTrue(await deregister_agent(target.id, self.db))
        self.assertFalse(await deregister_agent(target.id, self.db))
        owners = await self.db.scalars(select(CapabilityDB.agent_id))
        self.assertEqual(owners.all(), [survivor.id])
