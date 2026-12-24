from __future__ import annotations

from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient

from app.config import settings
from app.db.database import create_tables, get_session_maker, init_engine
from app.db.seed_world import seed_world_if_empty
from app.main import app


@pytest.fixture
async def client(tmp_path: Path):
    settings.llm_mode = "mock"
    settings.auto_sim_interval_seconds = 0
    db_file = tmp_path / "test_echolane.db"
    init_engine(db_file)
    await create_tables()
    async with get_session_maker()() as session:
        await seed_world_if_empty(session)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


async def test_full_echolane_lifecycle(client: AsyncClient):
    # 1. Health & initial seeded world
    res = await client.get("/api/world/state")
    assert res.status_code == 200
    world = res.json()
    assert world["day"] == 1
    assert world["phase"] == "morning"
    assert len(world["actors"]) == 4

    # Verify epistemic isolation: Azhe should NOT know Lin Yi's secret refusal of milk-tea shop
    insp_azhe = (await client.get("/api/npcs/npc_azhe/inspector")).json()
    azhe_fact_ids = {f["fact_id"] for f in insp_azhe["known_facts"]}
    assert "fact_001" in azhe_fact_ids
    assert "fact_002" not in azhe_fact_ids

    # 2. Two human players join
    pa = (
        await client.post(
            "/api/auth/join",
            json={"nickname": "小林", "avatar_key": "player_amber", "bio_tags": ["复古电影", "桌游"]},
        )
    ).json()["player"]
    pb = (
        await client.post(
            "/api/auth/join",
            json={"nickname": "阿宇", "avatar_key": "player_teal", "bio_tags": ["复古电影", "手冲咖啡"]},
        )
    ).json()["player"]
    assert pa["id"].startswith("player_")
    assert pb["id"].startswith("player_")

    # Verify Lin Yi sent welcome message
    rooms_a = (await client.get(f"/api/rooms?player_id={pa['id']}")).json()["rooms"]
    assert len(rooms_a) >= 1

    # 3. Player A probes Azhe about rent -> trust drops & tension rises & fact extracted
    dm_res = (
        await client.post("/api/rooms/dm", json={"player_id": pa["id"], "target_id": "npc_azhe"})
    ).json()
    dm_room_id = dm_res["room"]["id"]

    chat_res = (
        await client.post(
            f"/api/rooms/{dm_room_id}/messages",
            json={
                "sender_id": pa["id"],
                "content": "听说你咖啡馆亏损交不起房租了？",
                "run_judge_inline": True,
            },
        )
    ).json()
    assert len(chat_res["npc_replies"]) == 1
    delta = chat_res["judge_results"][0]["delta"]
    assert delta["d_trust"] < 0
    assert delta["d_tension"] > 0

    # 4. Player A tells Lin Yi gossip, then trigger encounter Lin Yi -> Azhe
    dm_ly = (
        await client.post("/api/rooms/dm", json={"player_id": pa["id"], "target_id": "npc_linyi"})
    ).json()["room"]["id"]
    await client.post(
        f"/api/rooms/{dm_ly}/messages",
        json={
            "sender_id": pa["id"],
            "content": "林姨，我听说阿哲下周房租悬了！",
            "run_judge_inline": True,
        },
    )
    enc = (
        await client.post(
            "/api/debug/trigger-encounter",
            json={"npc_a": "npc_linyi", "npc_b": "npc_azhe", "location": "cafe"},
        )
    ).json()
    assert len(enc["dialogue"]) >= 2
    assert len(enc["transferred_facts"]) >= 1

    # 5. Trigger AI Matchmaking for 2 humans -> 3-person group created!
    match_res = (await client.post("/api/debug/trigger-matchmaking")).json()
    assert match_res["room"]["type"] == "ai_group"
    assert pa["id"] in match_res["room"]["member_ids"]
    assert pb["id"] in match_res["room"]["member_ids"]

    # 6. Full 3-round Who's Lying mini-game (2 humans + 2 NPCs) with whisper snitch + aftermath
    game = (
        await client.post(
            "/api/game/create",
            json={"host_id": pa["id"], "invited_actor_ids": [pb["id"], "npc_linyi", "npc_azhe"]},
        )
    ).json()["game"]
    gid = game["session_id"]
    assert game["stage"] == "CLAIMING"
    assert game["round_no"] == 1

    # Round 1: PA claims -> PA whispers to Lin Yi (should trigger snitch!) -> Voting -> PB votes -> Reveal
    g = (
        await client.post(
            f"/api/game/{gid}/claim",
            json={"actor_id": pa["id"], "claimed_truth": True, "speech": "我亲眼看见的！"},
        )
    ).json()["game"]
    assert g["stage"] == "DISCUSSION"

    await client.post(
        f"/api/game/{gid}/whisper",
        json={"from_id": pa["id"], "to_id": "npc_linyi", "content": "林姨帮我演一出戏坑阿哲！"},
    )
    g = (await client.post(f"/api/game/{gid}/start-voting", json={"actor_id": pa["id"]})).json()["game"]
    assert g["stage"] == "VOTING"
    assert len(g["snitch_alerts"]) >= 1  # Lin Yi snitched the whisper!

    g = (
        await client.post(f"/api/game/{gid}/vote", json={"actor_id": pb["id"], "choice": "doubt"})
    ).json()["game"]
    assert g["stage"] == "REVEAL"

    # Round 2 (PB claims) & Round 3 (NPC auto-claims)
    g = (await client.post(f"/api/game/{gid}/next", json={"actor_id": pa["id"]})).json()["game"]
    assert g["round_no"] == 2
    if g["stage"] == "CLAIMING":
        claimer = g["claimer_id"]
        g = (
            await client.post(
                f"/api/game/{gid}/claim",
                json={"actor_id": claimer, "claimed_truth": False, "speech": "纯属瞎编！"},
            )
        ).json()["game"]
    g = (await client.post(f"/api/game/{gid}/start-voting", json={"actor_id": pa["id"]})).json()["game"]
    if g["stage"] == "VOTING":
        for pid in (pa["id"], pb["id"]):
            if pid != g["claimer_id"]:
                g = (
                    await client.post(f"/api/game/{gid}/vote", json={"actor_id": pid, "choice": "believe"})
                ).json()["game"]
    assert g["stage"] == "REVEAL"

    # Round 3 (NPC claimer auto-transitions to DISCUSSION)
    g = (await client.post(f"/api/game/{gid}/next", json={"actor_id": pa["id"]})).json()["game"]
    assert g["round_no"] == 3
    assert g["stage"] == "DISCUSSION"
    g = (await client.post(f"/api/game/{gid}/start-voting", json={"actor_id": pa["id"]})).json()["game"]
    for pid in (pa["id"], pb["id"]):
        if pid != g["claimer_id"] and g["stage"] == "VOTING":
            g = (
                await client.post(f"/api/game/{gid}/vote", json={"actor_id": pid, "choice": "doubt"})
            ).json()["game"]
    assert g["stage"] == "REVEAL"

    # Settle -> verify aftermath & graph writeback
    settled = (await client.post(f"/api/game/{gid}/next", json={"actor_id": pa["id"]})).json()["game"]
    assert settled["stage"] == "SETTLEMENT"
    assert settled["aftermath"] is not None
    assert len(settled["aftermath"]["unlocked_badges"]) >= 1

    # 7. Advance phases to Day 2 morning -> verify Day 2 newspaper generated
    await client.post("/api/debug/advance-phase")  # evening
    await client.post("/api/debug/advance-phase")  # night (diaries)
    await client.post("/api/debug/advance-phase")  # day 2 morning (newspaper)
    paper = (await client.get("/api/newspaper/latest")).json()
    assert paper["day"] == 2
    assert "小林" in paper["lead_story"] or "阿宇" in paper["lead_story"]

    # 8. Mini-game #2: 《偏见传话筒》 full relay + culprit vote + world Fact writeback
    seeds = (await client.get("/api/game/rumor/seeds")).json()["seeds"]
    assert len(seeds) >= 4
    rm = (
        await client.post(
            "/api/game/rumor/create",
            json={"host_id": pa["id"], "seed_text": seeds[0]},
        )
    ).json()["rumor_game"]
    assert rm["stage"] == "GUESSING"
    assert rm["final_text"] != rm["seed_text"]

    npc_suspect = next(p["actor_id"] for p in rm["participants"] if p["type"] == "npc")
    rm_reveal = (
        await client.post(
            f"/api/game/rumor/{rm['session_id']}/vote",
            json={"voter_id": pa["id"], "suspect_actor_id": npc_suspect},
        )
    ).json()["rumor_game"]
    assert rm_reveal["stage"] == "REVEAL"
    assert rm_reveal["culprit_id"] is not None
    assert len(rm_reveal["steps"]) == 4
    assert rm_reveal["aftermath"]["new_fact_id"].startswith("fact_rm_")

    # 9. Reset world cleanly
    rst = await client.post("/api/debug/reset-world")
    assert rst.status_code == 200
    w2 = (await client.get("/api/world/state")).json()
    assert w2["day"] == 1
    assert len(w2["actors"]) == 4
