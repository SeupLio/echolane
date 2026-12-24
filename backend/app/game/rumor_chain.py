from __future__ import annotations

import random
import uuid
from typing import Any

from pydantic import BaseModel
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.ws_hub import ws_hub
from app.config import settings
from app.db.models import (
    Actor,
    ActorKnowledge,
    Fact,
    GameSession,
    Memory,
    RippleLog,
    WorldState,
    jdump,
    jload,
    utc_now_iso,
)
from app.llm.client import llm_gateway
from app.services.graph_service import apply_edge_delta

RUMOR_SEED_PROMPTS: list[str] = [
    "阿哲昨晚打烊后在咖啡馆后门，悄悄给一只流浪橘猫倒了一杯温牛奶",
    "林姨今天清晨在公告栏边练太极，手里的大钥匙串不小心飞进了喷泉池",
    "小满在旧物铺挑了一支褪色钢笔，顺手给老周的茶杯画了只偷笑的小猫",
    "老周昨晚把复古放映机搬到广场试映，放出来的竟然是一段十年前的老街夜市录像",
]


class RumorRewriteLLM(BaseModel):
    rewritten_text: str
    bias_note: str = "按个人性格添油加醋了一番"


def _sanitize_rumor_view(gs: GameSession, viewer_id: str | None = None) -> dict[str, Any]:
    state = jload(gs.state_json, {})
    participants = jload(gs.participants_json, [])
    steps = state.get("steps", [])
    revealed = gs.stage == "REVEAL"

    if revealed:
        visible_steps = steps
    else:
        # Before REVEAL: show only step 0 (original seed) and the final twisted rumor (hide who distorted what!)
        visible_steps = []
        if steps:
            visible_steps.append(steps[0])
        if gs.stage == "GUESSING" and len(steps) > 1:
            visible_steps.append(
                {
                    "step_no": len(steps) - 1,
                    "actor_id": "mystery",
                    "actor_name": "终极传话版本",
                    "text": steps[-1]["text"],
                    "bias_note": "",
                }
            )

    current_relay_actor = None
    if gs.stage == "RELAY":
        idx = state.get("next_relay_idx", 1)
        if idx < len(participants):
            current_relay_actor = participants[idx]

    # If a human is currently relaying, let them see ONLY the immediately preceding text!
    incoming_for_viewer = None
    if (
        gs.stage == "RELAY"
        and current_relay_actor
        and viewer_id == current_relay_actor["actor_id"]
        and steps
    ):
        incoming_for_viewer = steps[-1]["text"]

    return {
        "session_id": gs.id,
        "game_type": "rumor_chain",
        "stage": gs.stage,  # RELAY | GUESSING | REVEAL
        "participants": participants,
        "seed_text": state.get("seed_text", ""),
        "final_text": steps[-1]["text"] if len(steps) > 1 else state.get("seed_text", ""),
        "steps": visible_steps,
        "total_relays": len(participants) - 1,
        "completed_relays": max(0, len(steps) - 1),
        "current_relay_actor": current_relay_actor,
        "incoming_for_viewer": incoming_for_viewer,
        "culprit_id": state.get("culprit_id") if revealed else None,
        "culprit_name": state.get("culprit_name") if revealed else None,
        "votes": state.get("votes", {}),
        "aftermath": state.get("aftermath") if revealed else None,
    }


async def _broadcast_rumor(gs: GameSession) -> None:
    participants = jload(gs.participants_json, [])
    human_ids = [p["actor_id"] for p in participants if p["type"] == "human"]
    for hid in human_ids:
        await ws_hub.send_to_player(hid, "rumor:state_sync", _sanitize_rumor_view(gs, viewer_id=hid))
    for oid in set(ws_hub.online_player_ids()) - set(human_ids):
        await ws_hub.send_to_player(oid, "rumor:state_sync", _sanitize_rumor_view(gs, viewer_id=oid))


async def _advance_npc_relays(session: AsyncSession, gs: GameSession) -> None:
    """Runs all consecutive NPC relays automatically until a human relay seat or GUESSING."""
    participants = jload(gs.participants_json, [])
    state = jload(gs.state_json, {})
    culprit_id = state["culprit_id"]

    while state["next_relay_idx"] < len(participants):
        seat = participants[state["next_relay_idx"]]
        if seat["type"] == "human":
            gs.stage = "RELAY"
            gs.state_json = jdump(state)
            await session.commit()
            return

        npc = await session.get(Actor, seat["actor_id"])
        assert npc is not None
        prev_text = state["steps"][-1]["text"]
        is_culprit = npc.id == culprit_id
        npc_dict = {"id": npc.id, "name": npc.name, "persona": npc.persona}

        if settings.is_live_llm:
            role_hint = (
                "你是本局【最大造谣王】，请大胆发挥你的性格偏见，把这句话彻底歪曲成一句爆笑离谱但带街区梗的新谣言（45字内）！"
                if is_culprit
                else "请轻微按你的口癖转述这句话，保留大部分原意，只加一点点主观色彩（40字内）。"
            )
            prompt = (
                f"你在《回声里》桌游吧玩《偏见传话筒》，扮演【{npc.name}】（{npc.persona.get('persona_summary')}）。\n"
                f"上一棒传给你的话是：「{prev_text}」\n{role_hint}\n"
                f'严格输出 JSON：{{"rewritten_text": "改写后的传话", "bias_note": "15字以内搞笑点评你改偏了哪里"}}'
            )
            fb_text, fb_note = await llm_gateway.mock.rewrite_rumor_step(npc_dict, prev_text, is_culprit)
            res = await llm_gateway.generate_structured(
                prompt,
                RumorRewriteLLM,
                fallback=RumorRewriteLLM(rewritten_text=fb_text, bias_note=fb_note),
                tier="fast",
            )
            new_text, bias_note = res.rewritten_text, res.bias_note
        else:
            new_text, bias_note = await llm_gateway.mock.rewrite_rumor_step(npc_dict, prev_text, is_culprit)

        state["steps"].append(
            {
                "step_no": state["next_relay_idx"],
                "actor_id": npc.id,
                "actor_name": npc.name,
                "avatar_key": npc.avatar_key,
                "text": new_text.strip(),
                "bias_note": bias_note,
                "is_culprit": is_culprit,
            }
        )
        state["next_relay_idx"] += 1

    gs.stage = "GUESSING"
    gs.state_json = jdump(state)
    await session.commit()


async def create_rumor_game(
    session: AsyncSession,
    host_id: str,
    seed_text: str,
) -> dict[str, Any]:
    host = await session.get(Actor, host_id)
    if not host:
        raise ValueError("Host actor not found")

    all_actors = (await session.execute(select(Actor))).scalars().all()
    actor_map = {a.id: a for a in all_actors}

    relay_ids: list[str] = [host_id]
    # Add other online human if present so they can join the relay!
    for pid in ws_hub.online_player_ids():
        if pid in actor_map and pid not in relay_ids and len(relay_ids) < 2:
            relay_ids.append(pid)

    npc_pool = ["npc_xiaoman", "npc_linyi", "npc_azhe", "npc_laozhou"]
    random.shuffle(npc_pool)
    for nid in npc_pool:
        if nid in actor_map and len(relay_ids) < 4:
            relay_ids.append(nid)

    participants = [
        {
            "seat": idx,
            "actor_id": aid,
            "name": actor_map[aid].name,
            "type": actor_map[aid].type,
            "avatar_key": actor_map[aid].avatar_key,
        }
        for idx, aid in enumerate(relay_ids)
    ]

    # Pick one NPC in the relay chain to be the secret "最大造谣王" culprit!
    npc_relayers = [p for p in participants[1:] if p["type"] == "npc"]
    culprit = random.choice(npc_relayers) if npc_relayers else participants[-1]

    clean_seed = seed_text.strip() or random.choice(RUMOR_SEED_PROMPTS)
    state = {
        "seed_text": clean_seed,
        "culprit_id": culprit["actor_id"],
        "culprit_name": culprit["name"],
        "next_relay_idx": 1,
        "steps": [
            {
                "step_no": 0,
                "actor_id": host.id,
                "actor_name": host.name,
                "avatar_key": host.avatar_key,
                "text": clean_seed,
                "bias_note": "原始街区见闻（第 0 棒源头）",
                "is_culprit": False,
            }
        ],
        "votes": {},
        "aftermath": None,
    }

    gs = GameSession(
        id=f"rumor_{uuid.uuid4().hex[:8]}",
        game_type="rumor_chain",
        stage="RELAY",
        round_no=1,
        max_rounds=1,
        participants_json=jdump(participants),
        state_json=jdump(state),
        created_at=utc_now_iso(),
    )
    session.add(gs)
    await session.commit()

    await _advance_npc_relays(session, gs)
    await _broadcast_rumor(gs)
    return _sanitize_rumor_view(gs, viewer_id=host_id)


async def submit_human_relay(
    session: AsyncSession,
    session_id: str,
    actor_id: str,
    rewritten_text: str,
) -> dict[str, Any]:
    gs = await session.get(GameSession, session_id)
    if not gs or gs.game_type != "rumor_chain" or gs.stage != "RELAY":
        raise ValueError("Rumor game not in RELAY stage")
    participants = jload(gs.participants_json, [])
    state = jload(gs.state_json, {})
    idx = state["next_relay_idx"]
    if idx >= len(participants) or participants[idx]["actor_id"] != actor_id:
        raise ValueError("Not your relay turn")

    actor = participants[idx]
    state["steps"].append(
        {
            "step_no": idx,
            "actor_id": actor_id,
            "actor_name": actor["name"],
            "avatar_key": actor["avatar_key"],
            "text": rewritten_text.strip(),
            "bias_note": "真人玩家的灵魂再创作！",
            "is_culprit": False,
        }
    )
    state["next_relay_idx"] = idx + 1
    gs.state_json = jdump(state)
    await session.commit()

    await _advance_npc_relays(session, gs)
    await _broadcast_rumor(gs)
    return _sanitize_rumor_view(gs, viewer_id=actor_id)


async def submit_rumor_vote(
    session: AsyncSession,
    session_id: str,
    voter_id: str,
    suspect_actor_id: str,
) -> dict[str, Any]:
    gs = await session.get(GameSession, session_id)
    if not gs or gs.game_type != "rumor_chain" or gs.stage != "GUESSING":
        raise ValueError("Rumor game not in GUESSING stage")

    participants = jload(gs.participants_json, [])
    state = jload(gs.state_json, {})
    state["votes"][voter_id] = suspect_actor_id

    culprit_id = state["culprit_id"]
    culprit_name = state["culprit_name"]
    final_rumor = state["steps"][-1]["text"]
    world = await session.get(WorldState, 1)
    now = utc_now_iso()

    human_ids = [p["actor_id"] for p in participants if p["type"] == "human"]
    guessed_right = suspect_actor_id == culprit_id

    # Write final ridiculous rumor into world Facts so it feeds 《谁在说谎》 & 《回声早报》!
    new_fact_id = f"fact_rm_{uuid.uuid4().hex[:6]}"
    session.add(
        Fact(
            id=new_fact_id,
            content=final_rumor,
            is_true=False,
            sensitivity="gossip",
            about_actor_id=culprit_id,
            origin_actor_id=culprit_id,
            created_day=world.day if world else 1,
            created_at=now,
        )
    )
    await session.flush()

    for p in participants:
        session.add(
            ActorKnowledge(
                actor_id=p["actor_id"],
                fact_id=new_fact_id,
                heard_from=culprit_id,
                perceived_text=final_rumor,
                believed=False,
                hop_count=1,
                shared_to_json="[]",
                learned_at=now,
            )
        )

    deltas = []
    # Culprit NPC laughs/reacts and updates relationship with voter
    d_culprit = await apply_edge_delta(
        session,
        source_id=culprit_id,
        target_id=voter_id,
        d_affinity=9 if guessed_right else 5,
        d_trust=6 if guessed_right else 2,
        d_tension=4 if guessed_right else -3,
        new_tag="一眼看穿我的损友" if guessed_right else "被我忽悠乐了的街坊",
        add_leverage=["偏见传话筒抓包" if guessed_right else "偏见传话筒造谣成功"],
        reason=f"在《偏见传话筒》被抓包是最大造谣王" if guessed_right else "成功靠离谱改写蒙混过关",
        apply_decay=False,
        reveal_to=human_ids,
    )
    deltas.append(d_culprit)

    if len(human_ids) >= 2:
        d_h1 = await apply_edge_delta(
            session,
            human_ids[0],
            human_ids[1],
            d_affinity=10,
            d_trust=8,
            d_tension=-4,
            new_tag="爆笑吃瓜搭档",
            reason="一起玩《偏见传话筒》笑翻全场",
            apply_decay=False,
            reveal_to=human_ids,
        )
        deltas.append(d_h1)

    session.add(
        Memory(
            id=f"mem_{uuid.uuid4().hex[:10]}",
            owner_id=culprit_id,
            kind="game_aftermath",
            summary=f"在《偏见传话筒》里我把原话改偏成了「{final_rumor[:36]}」，全桌都笑疯了！",
            involved_ids_json=jdump(human_ids),
            importance=7,
            day=world.day if world else 1,
            phase=world.phase if world else "night",
            created_at=now,
        )
    )
    session.add(
        RippleLog(
            id=f"rip_{uuid.uuid4().hex[:10]}",
            day=world.day if world else 1,
            phase=world.phase if world else "night",
            event_type="game_end",
            from_actor_id=culprit_id,
            to_actor_id=voter_id,
            headline_snippet=f"桌游吧《偏见传话筒》诞生新谣言：「{final_rumor[:34]}」，幕后造谣王竟是{culprit_name}！",
            payload_json=jdump({"culprit": culprit_name, "final_rumor": final_rumor}),
            created_at=now,
        )
    )

    state["aftermath"] = {
        "guessed_right": guessed_right,
        "culprit_id": culprit_id,
        "culprit_name": culprit_name,
        "new_fact_id": new_fact_id,
        "final_rumor": final_rumor,
        "summary": (
            f"🎯 猜中了！最大造谣王正是【{culprit_name}】！这条离谱新谣言已正式流入街区传闻库！"
            if guessed_right
            else f"😂 猜错啦！真正的最大造谣王是【{culprit_name}】！这条爆笑谣言已正式流入街区传闻库！"
        ),
        "graph_deltas": deltas,
    }
    gs.stage = "REVEAL"
    gs.finished_at = now
    gs.state_json = jdump(state)
    await session.commit()

    await _broadcast_rumor(gs)
    await ws_hub.broadcast("graph:delta", {"deltas": deltas})
    await ws_hub.broadcast(
        "ripple:pulse",
        {
            "from_id": culprit_id,
            "to_id": voter_id,
            "fact_summary": f"📢 新谣言入库：{final_rumor[:34]}",
            "sentiment": "drama",
        },
    )
    return _sanitize_rumor_view(gs, viewer_id=voter_id)


async def get_latest_rumor_game(session: AsyncSession, viewer_id: str | None = None) -> dict[str, Any] | None:
    gs = (
        await session.execute(
            select(GameSession)
            .where(GameSession.game_type == "rumor_chain", GameSession.stage != "REVEAL")
            .order_by(desc(GameSession.created_at))
            .limit(1)
        )
    ).scalar_one_or_none()
    if not gs:
        return None
    return _sanitize_rumor_view(gs, viewer_id=viewer_id)
