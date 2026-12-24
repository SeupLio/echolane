from __future__ import annotations

import asyncio
import random
from collections.abc import AsyncGenerator
from typing import Any

from app.schemas import (
    EdgeDeltaLLM,
    EncounterLine,
    EncounterOutcome,
    ExtractedFactLLM,
    GameClaimDecision,
    GameVoteDecision,
    MatchmakerDecision,
    NamedEdgeDeltaLLM,
    NewspaperDraft,
    PostTurnJudgment,
    RippleIntentLLM,
    TransferredFactLLM,
)


class MockLLMEngine:
    """Rich persona-aware offline simulator for zero-API-key dev, demos, and automated tests."""

    async def stream_chat(
        self,
        npc: dict[str, Any],
        speaker: dict[str, Any],
        edge: dict[str, Any],
        user_msg: str,
        known_facts: list[dict[str, Any]],
    ) -> AsyncGenerator[str, None]:
        reply = self._compose_reply(npc, speaker, edge, user_msg, known_facts)
        # Simulate responsive streaming chunks
        chunk_size = 3
        for idx in range(0, len(reply), chunk_size):
            yield reply[idx : idx + chunk_size]
            await asyncio.sleep(0.025)

    def _compose_reply(
        self,
        npc: dict[str, Any],
        speaker: dict[str, Any],
        edge: dict[str, Any],
        user_msg: str,
        known_facts: list[dict[str, Any]],
    ) -> str:
        npc_id = npc["id"]
        trust = edge.get("trust", 40)
        tension = edge.get("tension", 10)
        msg = user_msg.strip()

        if npc_id == "npc_azhe":
            if any(k in msg for k in ["房租", "亏损", "倒闭", "奶茶", "钱"]):
                if trust >= 70:
                    return f"行吧，也就对你松个口——房租确实紧，但别到处嚷嚷，晚上去桌游吧帮我撑个场子。"
                return f"打听我账本干嘛？{speaker['name']}，我这叫预约制夜咖转型，别拿外行眼光看我店里审美。"
            if any(k in msg for k in ["提拉米苏", "甜品", "偷吃"]):
                return "咳……那叫质检！绝对不是小满乱画的那样，她画风太夸张了！"
            if any(k in msg for k in ["咖啡", "好喝", "厉害", "电影", "放映机", "帮"]):
                return f"算你有点品味，{speaker['name']}。等我拿下老周那台旧放映机，头一场深夜电影给你留前排。"
            if tension >= 60 or trust < 30:
                return f"美式不加糖，爱喝不喝。{speaker['name']}，你今天眼神有点像林姨派来查岗的。"
            return f"刚搬来回声里吧，{speaker['name']}？坐角落那张桌子，晚上有空去桌游吧凑一局。"

        if npc_id == "npc_linyi":
            if any(k in msg for k in ["房租", "阿哲", "咖啡", "亏损"]):
                return "哎哟我说句不该说的啊，你可千万别往外传！阿哲那臭小子最近账面紧着呢，我就等他亲自服个软！"
            if any(k in msg for k in ["秘密", "八卦", "听说", "小满", "老周"]):
                return f"真的假的？！{speaker['name']}你这消息可太劲爆了，我保证谁也不告诉——哎我正好去咖啡馆转一圈！"
            if any(k in msg for k in ["朋友", "邻居", "电影", "游戏", "桌游", "认识"]):
                return f"小年轻别老闷在屋里！我看街区新来的几个住户都挺聊得来，晚上我拉你们去桌游吧开局《谁在说谎》！"
            return f"哎哟{speaker['name']}来啦！刚搬来缺啥跟林姨说，这条街上谁家有点风吹草动我都门儿清！"

        if npc_id == "npc_xiaoman":
            if any(k in msg for k in ["夜猫子", "漫画", "公告栏", "画手"]):
                if trust >= 65:
                    return "嘘……小声点！老周天天拿这事压我修画，你可千万帮我保密，今晚牌局我站你这边。"
                return "嗯……你说公告栏的画？我不清楚啊，大概是路过的学生画的吧……"
            if any(k in msg for k in ["老周", "把柄", "烦"]):
                return "嗯，老周说话总留半句……我记在本子上了，你在牌桌上千万别轻信他的话。"
            if trust >= 65:
                return f"悄悄跟你说，{speaker['name']}，我刚才看阿哲和林姨眼神都不对劲，晚上牌局肯定有好戏看。"
            if trust < 35:
                return "嗯……你好。我在整理桌游牌，没什么事的话我先戴耳机了。"
            return f"嗯……{speaker['name']}，你说话比老周诚恳多了。晚上来桌游吧的话，我发牌时会留意你的。"

        if npc_id == "npc_laozhou":
            if any(k in msg for k in ["放映机", "胶片", "档案", "记者", "拆迁"]):
                if trust >= 70:
                    return "你小子倒是有耐心。三年前老街改造的旧档案我确实留着，改天泡壶好茶慢慢聊。"
                return "这事儿嘛，得看你拿什么来换。免费的消息往往最贵，先告诉我你打听到谁的料了？"
            if any(k in msg for k in ["夜猫子", "小满", "林姨", "阿哲", "秘密", "八卦"]):
                return f"有意思……{speaker['name']}，这条线索我收下了。晚上牌桌开局记得别急着站队，好戏才刚开始。"
            if tension >= 60:
                return "话不投机半句多，这单买卖咱就不做了。"
            return f"欢迎光临旧物铺，{speaker['name']}。这屋里每件旧货都有故事，每条八卦也都有价码。"

        return f"你好啊，{speaker['name']}，回声里今晚挺热闹的。"

    async def judge_turn(
        self,
        npc: dict[str, Any],
        speaker: dict[str, Any],
        edge: dict[str, Any],
        user_msg: str,
        npc_reply: str,
    ) -> PostTurnJudgment:
        npc_id = npc["id"]
        msg = user_msg.strip()
        d_aff, d_trust, d_ten = 2, 2, 0
        mood = "calm"
        mood_delta = 3
        new_tag: str | None = None
        reason = "日常街坊闲聊拉近了距离"
        facts: list[ExtractedFactLLM] = []
        ripple = RippleIntentLLM()
        memory_worthy = False
        memory_summary = ""
        importance = 4

        # Positive triggers
        if any(k in msg for k in ["帮忙", "好喝", "喜欢", "厉害", "请客", "电影", "支持", "好看", "合作", "夸"]):
            d_aff, d_trust, d_ten = 10, 9, -5
            mood = "happy"
            mood_delta = 12
            reason = f"{speaker['name']}的真诚夸奖与善意让{npc['name']}好感大增"
            memory_worthy = True
            memory_summary = f"{speaker['name']}跟我聊得很投机，还很懂我的喜好"
            importance = 6
            if edge["trust"] + d_trust >= 65:
                new_tag = "靠谱新挚友"

        # Sensitive probing / provocative triggers
        if npc_id == "npc_azhe" and any(k in msg for k in ["房租", "亏损", "倒闭", "交不起"]):
            d_aff, d_trust, d_ten = -6, -14, 18
            mood = "annoyed"
            mood_delta = -15
            new_tag = "怀疑在打探底细"
            reason = "戳到了阿哲死要面子的房租痛点"
            memory_worthy = True
            memory_summary = f"{speaker['name']}居然来打听咖啡馆房租的事，让我很警惕"
            importance = 8
            facts.append(
                ExtractedFactLLM(
                    content=f"{speaker['name']}在咖啡馆打听阿哲房租周转困难的事",
                    about_actor_id="npc_azhe",
                    sensitivity="gossip",
                    is_true=True,
                )
            )
            ripple = RippleIntentLLM(
                should_trigger=True,
                action="SPREAD_GOSSIP",
                target_actor_id="npc_linyi",
                topic=f"质问林姨是不是把房租的事漏给{speaker['name']}了",
            )

        elif npc_id == "npc_linyi" and any(k in msg for k in ["房租", "阿哲", "秘密", "八卦", "小满", "老周", "听说"]):
            d_aff, d_trust, d_ten = 8, 5, 0
            mood = "excited"
            mood_delta = 15
            new_tag = "头号吃瓜搭子"
            reason = "林姨最爱听新鲜八卦，立刻按捺不住传话冲动"
            memory_worthy = True
            memory_summary = f"{speaker['name']}跟我分享了一条街区猛料：{msg[:28]}"
            importance = 8
            about_id = (
                "npc_azhe"
                if "阿哲" in msg or "房租" in msg
                else ("npc_xiaoman" if "小满" in msg or "夜猫子" in msg else "npc_laozhou")
            )
            facts.append(
                ExtractedFactLLM(
                    content=f"{speaker['name']}向林姨透露：{msg[:48]}",
                    about_actor_id=about_id,
                    sensitivity="gossip",
                    is_true=True,
                )
            )
            ripple = RippleIntentLLM(
                should_trigger=True,
                action="SPREAD_GOSSIP",
                target_actor_id=about_id if about_id != "npc_linyi" else "npc_azhe",
                topic=f"把{speaker['name']}刚说的新八卦添油加醋传出去",
            )

        elif npc_id == "npc_xiaoman" and any(k in msg for k in ["夜猫子", "漫画", "暴露", "揭穿"]):
            if edge["trust"] < 60:
                d_aff, d_trust, d_ten = -5, -12, 16
                mood = "suspicious"
                mood_delta = -12
                new_tag = "警惕对方拆穿马甲"
                reason = "还没建立信任就被试探匿名画手身份"
                memory_worthy = True
                memory_summary = f"{speaker['name']}突然试探我关于「夜猫子」漫画的事，得小心"
                importance = 8
            else:
                d_aff, d_trust, d_ten = 8, 10, -4
                mood = "happy"
                new_tag = "共同守密的挚友"
                reason = "高信任状态下默契分享了画手秘密"
                memory_worthy = True
                memory_summary = f"我把「夜猫子」的秘密悄悄向{speaker['name']}松了口"
                importance = 9

        elif any(k in msg for k in ["骗子", "讨厌", "闭嘴", "蠢", "差劲", "滚"]):
            d_aff, d_trust, d_ten = -14, -15, 18
            mood = "annoyed"
            mood_delta = -18
            new_tag = "心生芥蒂"
            reason = "言辞冲撞引发明显不满"
            memory_worthy = True
            memory_summary = f"{speaker['name']}说话太难听了，我记着这笔账"
            importance = 7

        return PostTurnJudgment(
            mood_after=mood,
            mood_delta=mood_delta,
            edge_delta=EdgeDeltaLLM(
                d_affinity=d_aff,
                d_trust=d_trust,
                d_tension=d_ten,
                new_relation_tag=new_tag,
                reason=reason,
            ),
            memory_worthy=memory_worthy,
            memory_summary=memory_summary,
            memory_importance=importance,
            extracted_facts=facts,
            ripple_intent=ripple,
        )

    async def generate_encounter(
        self,
        npc_a: dict[str, Any],
        npc_b: dict[str, Any],
        location_name: str,
        facts_a_only: list[dict[str, Any]],
        facts_b_only: list[dict[str, Any]],
        human_actors: list[dict[str, Any]],
    ) -> EncounterOutcome:
        a_id, b_id = npc_a["id"], npc_b["id"]
        a_name, b_name = npc_a["name"], npc_b["name"]
        target_human = human_actors[0] if human_actors else None

        transferred: list[TransferredFactLLM] = []
        deltas: list[NamedEdgeDeltaLLM] = []

        if facts_a_only:
            fact = facts_a_only[0]
            orig = fact["perceived_text"]
            if a_id == "npc_linyi":
                distorted = f"听说{orig}——我估摸着事情比传的还要严重十倍！"
            elif a_id == "npc_laozhou":
                distorted = f"有人放风说「{orig}」，这背后怕是有人在做局。"
            else:
                distorted = f"我刚听见风声，说是{orig}"

            transferred.append(
                TransferredFactLLM(
                    fact_id=fact["fact_id"],
                    from_id=a_id,
                    to_id=b_id,
                    distorted_text=distorted,
                    believed=True,
                )
            )
            dialogue = [
                EncounterLine(speaker=a_id, text=f"{b_name}，跟你说个事别往外传——{distorted[:34]}！"),
                EncounterLine(speaker=b_id, text=f"真的假的？难怪我觉得今天气氛不太对劲……"),
                EncounterLine(speaker=a_id, text="晚上桌游吧见分晓，咱俩可得留个心眼！"),
            ]
            # If the fact involves a human player, ripple back to the human!
            if target_human and (target_human["name"] in orig or fact.get("about_actor_id") == b_id):
                deltas.append(
                    NamedEdgeDeltaLLM(
                        source=b_id,
                        target=target_human["id"],
                        d_affinity=-8,
                        d_trust=-16,
                        d_tension=18,
                        new_tag="听闻流言·暗中提防",
                        reason=f"{b_name}听了{a_name}添油加醋的传话，对{target_human['name']}产生怀疑",
                    )
                )
            else:
                deltas.append(
                    NamedEdgeDeltaLLM(
                        source=b_id,
                        target=a_id,
                        d_affinity=5,
                        d_trust=4,
                        d_tension=4,
                        new_tag="交换过秘密的街坊",
                        reason=f"在{location_name}私下交换了街区风声",
                    )
                )
            hint = f"{a_name}在{location_name}凑近{b_name}嘀咕了一阵，八卦迅速扩散！"
        else:
            dialogue = [
                EncounterLine(speaker=a_id, text=f"{b_name}，今天街区来了新面孔，你搭过话没？"),
                EncounterLine(speaker=b_id, text="碰见了，感觉挺有意思，晚上桌游吧试探试探。"),
                EncounterLine(speaker=a_id, text="行，今晚《谁在说谎》可别手下留情！"),
            ]
            deltas.append(
                NamedEdgeDeltaLLM(
                    source=a_id,
                    target=b_id,
                    d_affinity=4,
                    d_trust=3,
                    d_tension=-2,
                    reason=f"在{location_name}寒暄约局",
                )
            )
            hint = f"{a_name}与{b_name}在{location_name}聊得火热，约好了今晚牌局。"

        return EncounterOutcome(
            dialogue=dialogue,
            transferred_facts=transferred,
            graph_deltas=deltas,
            public_bubble_hint=hint,
        )

    async def decide_matchmaking(
        self,
        players: list[dict[str, Any]],
    ) -> MatchmakerDecision:
        if len(players) < 2:
            return MatchmakerDecision(should_create_group=False)
        pa, pb = players[0], players[1]
        shared = list(set(pa.get("bio_tags", [])) & set(pb.get("bio_tags", [])))
        reason = f"都喜欢「{shared[0]}」且刚搬来回声里" if shared else "都在街区聊得正热，适合桌游破冰"
        title = f"回声里·{shared[0]}小聚群" if shared else "林姨牵线·街坊破冰群"
        icebreaker = (
            f"哎哟@{pa['name']} @{pb['name']}！我刚听你们俩聊的兴趣简直一拍即合（{reason}），"
            f"别一个人闷着啦，先在群里认个脸，今晚咱去老街桌游吧拼一桌《谁在说谎》！"
        )
        return MatchmakerDecision(
            should_create_group=True,
            host_npc_id="npc_linyi",
            player_a_id=pa["id"],
            player_b_id=pb["id"],
            group_title=title,
            context_reason=reason,
            icebreaker_message=icebreaker,
        )

    async def decide_game_claim(
        self,
        npc: dict[str, Any],
        card_text: str,
        card_is_true: bool,
    ) -> GameClaimDecision:
        chaos = npc.get("persona", {}).get("chaos_drive", 0.4)
        bluff = random.random() < chaos
        claimed = (not card_is_true) if bluff else card_is_true
        if claimed:
            speech = f"这条消息千真万确！我在回声里待了这么久，这点眼力见还能有假？"
        else:
            speech = f"纯属瞎编！谁这么缺德传这种假八卦，我第一个不信！"
        return GameClaimDecision(claimed_truth=claimed, speech=speech)

    async def decide_game_vote(
        self,
        npc: dict[str, Any],
        claimer_name: str,
        edge_to_claimer: dict[str, Any],
        whispers_to_me: list[dict[str, Any]],
        whisper_edges: dict[str, dict[str, Any]],
    ) -> GameVoteDecision:
        npc_id = npc["id"]
        trust = edge_to_claimer.get("trust", 40)
        tension = edge_to_claimer.get("tension", 15)

        snitch = False
        snitch_speech = ""
        whisper_override: str | None = None

        for w in whispers_to_me:
            sender_id = w["from_id"]
            sender_name = w["from_name"]
            w_trust = whisper_edges.get(sender_id, {}).get("trust", 40)
            if npc_id == "npc_linyi" or w_trust < 45:
                snitch = True
                snitch_speech = (
                    f"哈哈哈大家快听！刚才{sender_name}偷偷给我发悄悄话说「{w['content'][:22]}」，"
                    f"想拉我演戏呢，这局肯定有猫腻！"
                )
                whisper_override = "doubt"
            elif w_trust >= 65:
                whisper_override = "believe"

        if whisper_override:
            choice = whisper_override
        elif trust >= 65 and tension < 50:
            choice = "believe"
        elif tension >= 55 or trust <= 32:
            choice = "doubt"
        else:
            choice = random.choice(["believe", "doubt"])

        if choice == "believe":
            speech = (
                f"我站{claimer_name}这边，我相信他这次没瞎扯。"
                if trust >= 60
                else f"听着细节挺像那么回事，我暂且跟注相信。"
            )
            thought = f"我对{claimer_name}信任度不错({trust})，先帮他打个掩护。"
        else:
            speech = (
                f"别装了{claimer_name}！你眼神都在飘，我拍桌质疑！"
                if tension >= 55 or trust <= 35
                else f"总觉得哪儿不对劲，这回我选择拍桌质疑！"
            )
            thought = f"我跟{claimer_name}摩擦不小(tension={tension})，趁机拆他台！"

        return GameVoteDecision(
            choice=choice,
            public_speech=speech,
            snitch_whisper=snitch,
            snitch_speech=snitch_speech,
            internal_thought=thought,
        )

    async def generate_diary(self, npc: dict[str, Any], day: int, recent_memories: list[str]) -> str:
        latest = recent_memories[0] if recent_memories else "街区今天来了新面孔，气氛热闹了不少"
        styles = {
            "npc_azhe": f"第{day}天记：今天又折腾了一天，{latest}。哼，不管别人怎么看，失眠咖啡馆绝不会轻易关门。",
            "npc_linyi": f"第{day}天记：哎哟今天可太精彩了！{latest}。明天还得继续撮合这帮年轻人去桌游吧联络感情。",
            "npc_xiaoman": f"第{day}天记：合上速写本，记下一笔——{latest}。希望明天没人发现我的匿名画手马甲。",
            "npc_laozhou": f"第{day}天记：喝完最后一口茶，盘算了一下今天的账：{latest}。这条街上的好戏才刚刚开始。",
        }
        return styles.get(npc["id"], f"第{day}天记：{latest}。")

    async def generate_newspaper(
        self, day: int, highlights: list[str], player_names: list[str]
    ) -> NewspaperDraft:
        p_str = "、".join(player_names) if player_names else "神秘新住户"
        top_event = highlights[0] if highlights else f"{p_str}在失眠咖啡馆与老街坊们打成一片"
        second_event = highlights[1] if len(highlights) > 1 else "林姨在公告栏附近再次发起深夜桌游召集令"
        return NewspaperDraft(
            headline=f"第{day}期头条：{p_str}掀起回声里风云，街坊关系暗流涌动！",
            lead_story=(
                f"本报讯：昨日回声里可谓看点拉满！围绕住户 {p_str} 的一系列互动迅速在街区发酵：{top_event}。"
                f"多位目击者表示，老街桌游吧与失眠咖啡馆的气氛明显升温，新的牌桌同盟与欢喜冤家正在悄然成型。"
            ),
            gossip_corner=[
                second_event[:48],
                "匿名画手「夜猫子」深夜疑似再次出没，公告栏明日或将更新全新街区讽刺连载！",
            ],
            daily_hot_topic=f"你觉得经过昨天的交锋，{p_str}目前在回声里最值得信任的盟友是谁？",
        )
