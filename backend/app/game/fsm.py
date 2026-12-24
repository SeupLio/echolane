from __future__ import annotations

import random
import uuid
from typing import Any

from sqlalchemy import select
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
from app.llm.prompts import build_game_claim_prompt, build_game_vote_prompt
from app.schemas import GameClaimDecision, GameVoteDecision
from app.services.graph_service import apply_edge_delta, get_or_create_edge

FAKE_CARD_POOL = [
    "林姨昨晚偷偷报了一个摇滚电吉他夜校班，准备在公告栏路演",
    "阿哲其实根本不爱喝咖啡，每次打烊后都会偷泡一大杯三合一速溶",
    "老周杂货铺里那台复古胶片放映机其实是上周拼多多九块九买的模型",
    "小满的速写本里其实全是美食菜谱，她从来没画过街坊八卦",
    "回声里老街下个月要改建成全天候海底捞旗舰广场",
]


async def _build_rumor_deck(session: AsyncSession, max_rounds: int) -> list[dict[str, Any]]:
    facts = (await session.execute(select(Fact))).scalars().all()
    knows = (await session.execute(select(ActorKnowledge))).scalars().all()

    deck: list[dict[str, Any]] = []
    # Real facts (prefer gossip & secrets)
    real_candidates = [f for f in facts if f.is_true and f.sensitivity in ("gossip", "secret")]
    random.shuffle(real_candidates)
    for f in real_candidates[:2]:
        deck.append({"card_id": f"card_{uuid.uuid4().hex[:6]}", "text": f.content, "is_true": True, "source_fact_id": f.id})

    # Distorted rumors if any exist
    fact_map = {f.id: f for f in facts}
    distorted = [
        ak for ak in knows if ak.fact_id in fact_map and ak.perceived_text != fact_map[ak.fact_id].content
    ]
    if distorted:
        ak = random.choice(distorted)
        deck.append(
            {
                "card_id": f"card_{uuid.uuid4().hex[:6]}",
                "text": ak.perceived_text,
                "is_true": False,  # Distorted exaggerated rumor counts as false!
                "source_fact_id": ak.fact_id,
            }
        )

    # Fill remainder with fake cards
    fakes = list(FAKE_CARD_POOL)
    random.shuffle(fakes)
    for fake_text in fakes:
        if len(deck) >= max_rounds + 2:
            break
        deck.append({"card_id": f"card_{uuid.uuid4().hex[:6]}", "text": fake_text, "is_true": False, "source_fact_id": None})

    random.shuffle(deck)
    return deck[:max_rounds]


def _public_game_view(gs: GameSession, viewer_id: str | None = None) -> dict[str, Any]:
    participants = jload(gs.participants_json, [])
    state = jload(gs.state_json, {})
    current_card = state.get("current_card")
    claimer_id = state.get("claimer_id")

    # Hide ground-truth `is_true` from non-claimers until REVEAL/SETTLEMENT!
    sanitized_card = None
    if current_card:
        show_truth = gs.stage in ("REVEAL", "SETTLEMENT") or (viewer_id and viewer_id == claimer_id)
        sanitized_card = {
            "card_id": current_card["card_id"],
            "text": current_card["text"],
            "is_true": current_card["is_true"] if show_truth else None,
        }

    # Filter whispers so viewer only sees their own sent/received whispers
    whispers = [
        w
        for w in state.get("whispers", [])
        if viewer_id in (w["from_id"], w["to_id"]) or gs.stage == "SETTLEMENT"
    ]

    votes = state.get("votes", {})
    visible_votes = (
        votes
        if gs.stage in ("REVEAL", "SETTLEMENT")
        else {k: {"locked": True} for k in votes.keys()}
    )

    return {
        "session_id": gs.id,
        "game_type": gs.game_type,
        "stage": gs.stage,
        "round_no": gs.round_no,
        "max_rounds": gs.max_rounds,
        "participants": participants,
        "claimer_id": claimer_id,
        "current_card": sanitized_card,
        "claimed_truth": state.get("claimed_truth"),
        "claim_speech": state.get("claim_speech"),
        "discussions": state.get("discussions", []),
        "whispers": whispers,
        "snitch_alerts": state.get("snitch_alerts", []),
        "votes": visible_votes,
        "last_round_result": state.get("last_round_result"),
        "aftermath": state.get("aftermath"),
    }


async def _broadcast_game_state(gs: GameSession) -> None:
    participants = jload(gs.participants_json, [])
    human_ids = [p["actor_id"] for p in participants if p["type"] == "human"]
    for hid in human_ids:
        await ws_hub.send_to_player(hid, "game:state_sync", _public_game_view(gs, viewer_id=hid))
    # Also broadcast spectator view to anyone else online
    online = set(ws_hub.online_player_ids()) - set(human_ids)
    for oid in online:
        await ws_hub.send_to_player(oid, "game:state_sync", _public_game_view(gs, viewer_id=oid))


async def get_active_game(session: AsyncSession, viewer_id: str | None = None) -> dict[str, Any] | None:
    world = await session.get(WorldState, 1)
    if not world or not world.active_game_id:
        return None
    gs = await session.get(GameSession, world.active_game_id)
    if not gs:
        return None
    return _public_game_view(gs, viewer_id=viewer_id)


async def create_game(
    session: AsyncSession,
    host_id: str,
    invited_actor_ids: list[str] | None = None,
) -> dict[str, Any]:
    host = await session.get(Actor, host_id)
    world = await session.get(WorldState, 1)
    if not host or not world:
        raise ValueError("Host actor not found")

    all_actors = (await session.execute(select(Actor))).scalars().all()
    actor_map = {a.id: a for a in all_actors}

    chosen_ids: list[str] = [host_id]
    # Include invited actors or other online humans first
    for aid in invited_actor_ids or []:
        if aid in actor_map and aid not in chosen_ids and len(chosen_ids) < 4:
            chosen_ids.append(aid)
    for pid in ws_hub.online_player_ids():
        if pid in actor_map and pid not in chosen_ids and len(chosen_ids) < 4:
            chosen_ids.append(pid)
    # Fill remaining seats up to 4 with core NPCs
    for npc_id in ["npc_azhe", "npc_linyi", "npc_xiaoman", "npc_laozhou"]:
        if npc_id in actor_map and npc_id not in chosen_ids and len(chosen_ids) < 4:
            chosen_ids.append(npc_id)

    participants = [
        {
            "seat": idx,
            "actor_id": aid,
            "name": actor_map[aid].name,
            "type": actor_map[aid].type,
            "avatar_key": actor_map[aid].avatar_key,
            "score": 0,
        }
        for idx, aid in enumerate(chosen_ids)
    ]

    max_rounds = 3
    deck = await _build_rumor_deck(session, max_rounds)
    first_card = deck[0]
    claimer_id = participants[0]["actor_id"]  # Host human claims Round 1 for instant engagement!

    state = {
        "deck": deck,
        "claimer_id": claimer_id,
        "current_card": first_card,
        "claimed_truth": None,
        "claim_speech": None,
        "discussions": [
            {
                "id": f"d_{uuid.uuid4().hex[:6]}",
                "sender_id": "system",
                "sender_name": "桌游吧荷官",
                "content": f"第 1/{max_rounds} 轮开始！请【{actor_map[claimer_id].name}】查看秘密传闻卡并宣称真假。",
                "kind": "system",
            }
        ],
        "whispers": [],
        "snitch_alerts": [],
        "votes": {},
        "round_history": [],
        "last_round_result": None,
        "aftermath": None,
    }

    gs = GameSession(
        id=f"game_{uuid.uuid4().hex[:8]}",
        game_type="whos_lying",
        stage="CLAIMING",
        round_no=1,
        max_rounds=max_rounds,
        participants_json=jdump(participants),
        state_json=jdump(state),
        created_at=utc_now_iso(),
    )
    session.add(gs)
    world.active_game_id = gs.id
    await session.commit()

    await _broadcast_game_state(gs)
    return _public_game_view(gs, viewer_id=host_id)


async def submit_claim(
    session: AsyncSession,
    session_id: str,
    actor_id: str,
    claimed_truth: bool,
    speech: str,
) -> dict[str, Any]:
    gs = await session.get(GameSession, session_id)
    if not gs or gs.stage != "CLAIMING":
        raise ValueError("Game not in CLAIMING stage")

    state = jload(gs.state_json, {})
    if state.get("claimer_id") != actor_id:
        raise ValueError("Not the current claimer")

    actor = await session.get(Actor, actor_id)
    actor_name = actor.name if actor else actor_id
    state["claimed_truth"] = claimed_truth
    state["claim_speech"] = speech.strip() or ("绝对是真的！" if claimed_truth else "纯属瞎编！")
    state["discussions"].append(
        {
            "id": f"d_{uuid.uuid4().hex[:6]}",
            "sender_id": actor_id,
            "sender_name": actor_name,
            "content": f"【宣称：{'真事' if claimed_truth else '假谣言'}】{state['claim_speech']}",
            "kind": "claim",
        }
    )

    # Have 1-2 AI NPCs drop an immediate table banter reaction in DISCUSSION
    participants = jload(gs.participants_json, [])
    for p in participants:
        if p["type"] == "npc" and p["actor_id"] != actor_id:
            edge = await get_or_create_edge(session, p["actor_id"], actor_id)
            if edge.tension >= 55 or edge.trust <= 32:
                banter = f"哟，{actor_name}你可别睁眼说瞎话，我怎么越听越像在演戏？"
            elif edge.trust >= 65:
                banter = f"我信{actor_name}的人品，这事听起来挺像真的。"
            else:
                banter = f"嗯……有意思，大家先聊聊再决定要不要拍桌质疑吧。"
            state["discussions"].append(
                {
                    "id": f"d_{uuid.uuid4().hex[:6]}",
                    "sender_id": p["actor_id"],
                    "sender_name": p["name"],
                    "content": banter,
                    "kind": "chat",
                }
            )

    gs.stage = "DISCUSSION"
    gs.state_json = jdump(state)
    await session.commit()
    await _broadcast_game_state(gs)
    return _public_game_view(gs, viewer_id=actor_id)


async def send_discussion(session: AsyncSession, session_id: str, actor_id: str, content: str) -> dict[str, Any]:
    gs = await session.get(GameSession, session_id)
    if not gs or gs.stage not in ("DISCUSSION", "VOTING"):
        raise ValueError("Cannot discuss in current stage")
    actor = await session.get(Actor, actor_id)
    state = jload(gs.state_json, {})
    state["discussions"].append(
        {
            "id": f"d_{uuid.uuid4().hex[:6]}",
            "sender_id": actor_id,
            "sender_name": actor.name if actor else actor_id,
            "content": content.strip(),
            "kind": "chat",
        }
    )
    gs.state_json = jdump(state)
    await session.commit()
    await _broadcast_game_state(gs)
    return _public_game_view(gs, viewer_id=actor_id)


async def send_whisper(
    session: AsyncSession,
    session_id: str,
    from_id: str,
    to_id: str,
    content: str,
) -> dict[str, Any]:
    gs = await session.get(GameSession, session_id)
    if not gs or gs.stage not in ("DISCUSSION", "VOTING"):
        raise ValueError("Cannot whisper in current stage")
    sender = await session.get(Actor, from_id)
    receiver = await session.get(Actor, to_id)
    if not sender or not receiver:
        raise ValueError("Invalid whisper target")

    state = jload(gs.state_json, {})
    whisper = {
        "id": f"w_{uuid.uuid4().hex[:6]}",
        "from_id": from_id,
        "from_name": sender.name,
        "to_id": to_id,
        "to_name": receiver.name,
        "content": content.strip(),
    }
    state["whispers"].append(whisper)
    gs.state_json = jdump(state)
    await session.commit()
    await _broadcast_game_state(gs)
    return _public_game_view(gs, viewer_id=from_id)


async def enter_voting_phase(session: AsyncSession, session_id: str, requester_id: str | None = None) -> dict[str, Any]:
    """Transitions DISCUSSION -> VOTING and runs all AI NPC strategic votes & whisper snitches."""
    gs = await session.get(GameSession, session_id)
    if not gs:
        raise ValueError("Game not found")
    if gs.stage == "VOTING":
        return _public_game_view(gs, viewer_id=requester_id)
    if gs.stage != "DISCUSSION":
        raise ValueError("Game must be in DISCUSSION stage")

    participants = jload(gs.participants_json, [])
    state = jload(gs.state_json, {})
    claimer_id = state["claimer_id"]
    claimer = await session.get(Actor, claimer_id)
    claimer_name = claimer.name if claimer else claimer_id

    for p in participants:
        if p["type"] != "npc" or p["actor_id"] == claimer_id:
            continue
        npc = await session.get(Actor, p["actor_id"])
        if not npc:
            continue
        edge = await get_or_create_edge(session, npc.id, claimer_id)
        whispers_to_me = [w for w in state.get("whispers", []) if w["to_id"] == npc.id]
        whisper_edges: dict[str, dict] = {}
        for w in whispers_to_me:
            we = await get_or_create_edge(session, npc.id, w["from_id"])
            whisper_edges[w["from_id"]] = {"affinity": we.affinity, "trust": we.trust, "tension": we.tension}

        # Relevant facts known by this NPC
        knows = (
            await session.execute(select(ActorKnowledge).where(ActorKnowledge.actor_id == npc.id))
        ).scalars().all()
        rel_facts = [ak.perceived_text for ak in knows[:4]]

        npc_dict = {"id": npc.id, "name": npc.name, "persona": npc.persona}
        edge_dict = {
            "affinity": edge.affinity,
            "trust": edge.trust,
            "tension": edge.tension,
            "relation_tag": edge.relation_tag,
        }

        if settings.is_live_llm:
            prompt = build_game_vote_prompt(
                npc_dict,
                claimer_name,
                edge_dict,
                state["current_card"]["text"],
                bool(state["claimed_truth"]),
                state.get("claim_speech", ""),
                [f"{d['sender_name']}：{d['content']}" for d in state["discussions"]],
                whispers_to_me,
                rel_facts,
            )
            fallback = await llm_gateway.mock.decide_game_vote(
                npc_dict, claimer_name, edge_dict, whispers_to_me, whisper_edges
            )
            decision = await llm_gateway.generate_structured(
                prompt, GameVoteDecision, fallback=fallback, tier="smart"
            )
        else:
            decision = await llm_gateway.mock.decide_game_vote(
                npc_dict, claimer_name, edge_dict, whispers_to_me, whisper_edges
            )

        state["votes"][npc.id] = {
            "choice": decision.choice,
            "speech": decision.public_speech,
            "thought": decision.internal_thought,
        }
        state["discussions"].append(
            {
                "id": f"d_{uuid.uuid4().hex[:6]}",
                "sender_id": npc.id,
                "sender_name": npc.name,
                "content": decision.public_speech,
                "kind": "vote_speech",
            }
        )
        if decision.snitch_whisper and whispers_to_me:
            alert = {
                "snitch_id": npc.id,
                "snitch_name": npc.name,
                "victim_id": whispers_to_me[0]["from_id"],
                "victim_name": whispers_to_me[0]["from_name"],
                "speech": decision.snitch_speech
                or f"哈哈大家快看！{whispers_to_me[0]['from_name']}刚才偷偷找我演戏呢！",
            }
            state["snitch_alerts"].append(alert)
            state["discussions"].append(
                {
                    "id": f"d_{uuid.uuid4().hex[:6]}",
                    "sender_id": npc.id,
                    "sender_name": npc.name,
                    "content": f"📢【悄悄话被当场抖出！】{alert['speech']}",
                    "kind": "snitch",
                }
            )

    gs.stage = "VOTING"
    gs.state_json = jdump(state)
    await session.commit()

    # Check if all human voters already voted (e.g., only 1 human who is the claimer!)
    human_voters = [p["actor_id"] for p in participants if p["type"] == "human" and p["actor_id"] != claimer_id]
    if not human_voters:
        await _reveal_round(session, gs)
    else:
        await _broadcast_game_state(gs)
    return _public_game_view(gs, viewer_id=requester_id)


async def submit_vote(session: AsyncSession, session_id: str, actor_id: str, choice: str) -> dict[str, Any]:
    gs = await session.get(GameSession, session_id)
    if not gs or gs.stage != "VOTING":
        raise ValueError("Game not in VOTING stage")
    if choice not in ("believe", "doubt"):
        raise ValueError("Invalid vote choice")

    participants = jload(gs.participants_json, [])
    state = jload(gs.state_json, {})
    claimer_id = state["claimer_id"]
    if actor_id == claimer_id:
        raise ValueError("Claimer does not vote")

    state["votes"][actor_id] = {"choice": choice, "speech": "", "thought": ""}
    gs.state_json = jdump(state)
    await session.commit()

    required_voters = [p["actor_id"] for p in participants if p["actor_id"] != claimer_id]
    if all(vid in state["votes"] for vid in required_voters):
        await _reveal_round(session, gs)
    else:
        await _broadcast_game_state(gs)
    return _public_game_view(gs, viewer_id=actor_id)


async def _reveal_round(session: AsyncSession, gs: GameSession) -> None:
    participants = jload(gs.participants_json, [])
    state = jload(gs.state_json, {})
    claimer_id = state["claimer_id"]
    card = state["current_card"]
    claimed_truth = bool(state["claimed_truth"])
    claimer_was_honest = claimed_truth == bool(card["is_true"])

    fooled_ids: list[str] = []
    caught_by_ids: list[str] = []
    score_changes: dict[str, int] = {p["actor_id"]: 0 for p in participants}

    for voter_id, vdata in state["votes"].items():
        chose_believe = vdata["choice"] == "believe"
        voter_correct = (chose_believe and claimer_was_honest) or ((not chose_believe) and (not claimer_was_honest))
        if voter_correct:
            score_changes[voter_id] = score_changes.get(voter_id, 0) + 2
            if not claimer_was_honest:
                caught_by_ids.append(voter_id)
        else:
            score_changes[voter_id] = score_changes.get(voter_id, 0) - 1
            score_changes[claimer_id] = score_changes.get(claimer_id, 0) + 1
            fooled_ids.append(voter_id)

    if not fooled_ids and state["votes"]:
        score_changes[claimer_id] = score_changes.get(claimer_id, 0) - 1

    for p in participants:
        p["score"] += score_changes.get(p["actor_id"], 0)

    round_result = {
        "round_no": gs.round_no,
        "claimer_id": claimer_id,
        "card_text": card["text"],
        "actual_truth": bool(card["is_true"]),
        "claimed_truth": claimed_truth,
        "claimer_was_honest": claimer_was_honest,
        "fooled_ids": fooled_ids,
        "caught_by_ids": caught_by_ids,
        "snitch_alerts": state.get("snitch_alerts", []),
        "whispers": state.get("whispers", []),
        "score_changes": score_changes,
    }
    state["last_round_result"] = round_result
    state["round_history"].append(round_result)

    gs.stage = "REVEAL"
    gs.participants_json = jdump(participants)
    gs.state_json = jdump(state)
    await session.commit()
    await _broadcast_game_state(gs)


async def advance_round_or_settle(session: AsyncSession, session_id: str, requester_id: str | None = None) -> dict[str, Any]:
    gs = await session.get(GameSession, session_id)
    if not gs or gs.stage != "REVEAL":
        raise ValueError("Game must be in REVEAL stage")

    participants = jload(gs.participants_json, [])
    state = jload(gs.state_json, {})

    if gs.round_no < gs.max_rounds:
        gs.round_no += 1
        next_claimer = participants[(gs.round_no - 1) % len(participants)]
        next_card = state["deck"][gs.round_no - 1]
        state["claimer_id"] = next_claimer["actor_id"]
        state["current_card"] = next_card
        state["claimed_truth"] = None
        state["claim_speech"] = None
        state["whispers"] = []
        state["snitch_alerts"] = []
        state["votes"] = {}
        state["last_round_result"] = None
        state["discussions"] = [
            {
                "id": f"d_{uuid.uuid4().hex[:6]}",
                "sender_id": "system",
                "sender_name": "桌游吧荷官",
                "content": f"第 {gs.round_no}/{gs.max_rounds} 轮开始！本轮由【{next_claimer['name']}】出题。",
                "kind": "system",
            }
        ]
        gs.stage = "CLAIMING"
        gs.state_json = jdump(state)
        await session.commit()

        # If next claimer is an AI NPC, immediately perform AI claim and enter DISCUSSION!
        if next_claimer["type"] == "npc":
            npc = await session.get(Actor, next_claimer["actor_id"])
            assert npc is not None
            npc_dict = {"id": npc.id, "name": npc.name, "persona": npc.persona}
            if settings.is_live_llm:
                fallback = await llm_gateway.mock.decide_game_claim(
                    npc_dict, next_card["text"], bool(next_card["is_true"])
                )
                cdec = await llm_gateway.generate_structured(
                    build_game_claim_prompt(npc_dict, next_card["text"], bool(next_card["is_true"]), gs.round_no),
                    GameClaimDecision,
                    fallback=fallback,
                    tier="smart",
                )
            else:
                cdec = await llm_gateway.mock.decide_game_claim(
                    npc_dict, next_card["text"], bool(next_card["is_true"])
                )
            return await submit_claim(session, gs.id, npc.id, cdec.claimed_truth, cdec.speech)

        await _broadcast_game_state(gs)
        return _public_game_view(gs, viewer_id=requester_id)

    # Final SETTLEMENT + writeback to world graph & memories!
    return await _settle_game(session, gs, requester_id)


async def _settle_game(session: AsyncSession, gs: GameSession, requester_id: str | None = None) -> dict[str, Any]:
    participants = jload(gs.participants_json, [])
    state = jload(gs.state_json, {})
    world = await session.get(WorldState, 1)
    now = utc_now_iso()

    sorted_p = sorted(participants, key=lambda x: x["score"], reverse=True)
    top_score = sorted_p[0]["score"]
    winners = [p for p in sorted_p if p["score"] == top_score]
    name_map = {p["actor_id"]: p["name"] for p in participants}
    human_ids = [p["actor_id"] for p in participants if p["type"] == "human"]

    applied_deltas: list[dict[str, Any]] = []
    unlocked_badges: list[str] = []

    for r in state.get("round_history", []):
        cid = r["claimer_id"]
        # Fooled players lose trust in claimer
        for fid in r.get("fooled_ids", []):
            d = await apply_edge_delta(
                session,
                source_id=fid,
                target_id=cid,
                d_affinity=-4,
                d_trust=-10,
                d_tension=9,
                new_tag="牌桌被坑·记小本本",
                add_leverage=[f"第{r['round_no']}轮被骗筹码"],
                reason=f"在《谁在说谎》被{name_map.get(cid, cid)}成功忽悠",
                apply_decay=False,
                reveal_to=human_ids,
            )
            applied_deltas.append(d)

        # Snitched whispers create hilarious grudge!
        for sn in r.get("snitch_alerts", []):
            d = await apply_edge_delta(
                session,
                source_id=sn["victim_id"],
                target_id=sn["snitch_id"],
                d_affinity=-10,
                d_trust=-18,
                d_tension=18,
                new_tag="牌桌反水死对头",
                add_leverage=["公屏抖出悄悄话"],
                reason=f"{sn['snitch_name']}把悄悄话当场念了出来",
                apply_decay=False,
                reveal_to=human_ids,
            )
            applied_deltas.append(d)

    # Human-human camaraderie bonus if >= 2 humans played together!
    if len(human_ids) >= 2:
        ha, hb = human_ids[0], human_ids[1]
        d1 = await apply_edge_delta(
            session,
            ha,
            hb,
            d_affinity=14,
            d_trust=12,
            d_tension=-6,
            new_tag="牌桌同盟",
            add_leverage=["同桌博弈战友"],
            reason="在老街桌游吧同桌完成《谁在说谎》破冰局",
            apply_decay=False,
            reveal_to=human_ids,
        )
        d2 = await apply_edge_delta(
            session,
            hb,
            ha,
            d_affinity=14,
            d_trust=12,
            d_tension=-6,
            new_tag="牌桌同盟",
            add_leverage=["同桌博弈战友"],
            reason="在老街桌游吧同桌完成《谁在说谎》破冰局",
            apply_decay=False,
            reveal_to=human_ids,
        )
        applied_deltas.extend([d1, d2])
        unlocked_badges.append(f"🏆 {name_map[ha]} × {name_map[hb]} 解锁「牌桌同盟」")

    winner_names = "、".join(w["name"] for w in winners)
    mvp_summary = f"老街桌游吧《谁在说谎》散场！{winner_names}以 {top_score} 分拔得头筹，牌桌恩怨已刻进每位街坊的记忆。"

    # Write game aftermath memories for all NPC participants
    for p in participants:
        if p["type"] == "npc":
            session.add(
                Memory(
                    id=f"mem_{uuid.uuid4().hex[:10]}",
                    owner_id=p["actor_id"],
                    kind="game_aftermath",
                    summary=f"在老街桌游吧和{'、'.join(name_map.values())}玩了《谁在说谎》，{winner_names}赢了，这笔账我记着呢。",
                    involved_ids_json=jdump([x["actor_id"] for x in participants if x["actor_id"] != p["actor_id"]]),
                    importance=9,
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
            from_actor_id=winners[0]["actor_id"],
            to_actor_id=None,
            headline_snippet=mvp_summary,
            payload_json=jdump({"winners": [w["name"] for w in winners], "deltas": applied_deltas[:6]}),
            created_at=now,
        )
    )

    aftermath = {
        "winner_ids": [w["actor_id"] for w in winners],
        "winner_names": [w["name"] for w in winners],
        "mvp_summary": mvp_summary,
        "graph_deltas": applied_deltas,
        "unlocked_badges": unlocked_badges,
    }
    state["aftermath"] = aftermath
    gs.stage = "SETTLEMENT"
    gs.finished_at = now
    gs.state_json = jdump(state)
    if world and world.active_game_id == gs.id:
        world.active_game_id = None
    await session.commit()

    await _broadcast_game_state(gs)
    if applied_deltas:
        await ws_hub.broadcast("graph:delta", {"deltas": applied_deltas})
    await ws_hub.broadcast("game:aftermath", aftermath)
    return _public_game_view(gs, viewer_id=requester_id)
