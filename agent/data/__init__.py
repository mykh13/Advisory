"""In-memory seeded data store — the data seam for the agent tools.

Everything the tools read/write (client memory, advisor licences, partner
catalogue, collaboration history, courses, CPD records, need→requirement map,
briefing items, referrals) lives here as seeded Python data. This is a stand-in
for the shared Postgres tables (agents.md §7); when ``backend/app/db`` exists,
swap ``SeedStore`` for an asyncpg-backed store implementing the same methods.

Keeping the tools behind this seam means the ReAct loop, routing engine, and
extraction all work end-to-end today, with zero database dependency.
"""

from agent.data.seed import SeedStore, get_store

__all__ = ["SeedStore", "get_store"]
