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
        chunk_size = 3
        for idx in range(0, len(reply), chunk_size):
            yield reply[idx : idx + chunk_size]
            await asyncio.sleep(0.022)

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
        name = speaker["name"]

        if npc_id == "npc_azhe":
            if any(k in msg for k in ["房租", "亏损", "倒闭", "账本", "周转"]):
                if trust >= 70:
                    return f"行吧，也就对你松个口——房租确实卡脖子了，但你千万别让林姨看扁我，晚上桌游局帮我撑撑场子。"
                return f"打听我账本干嘛？{name}，我这叫精品预约制夜咖转型，别拿外行眼光看我店里审美。"
            if any(k in msg for k in ["奶茶", "林姨", "拒掉", "护短", "抢租"]):
                return "等等……你是说林姨真把双倍报价的连锁奶茶店推了？嘴上天天催租，背地里居然护着我？咳，明天给她免单一杯拿铁吧。"
            if any(k in msg for k in ["提拉米苏", "甜品", "偷吃"]):
                return "咳……那叫临期品控质检！小满怎么连这个都往外画，回头我非得没收她的角落卡座不可！"
            if any(k in msg for k in ["放映机", "电影", "胶片", "老周"]):
                return f"老周那台老式 16mm 放映机开价黑得很，不过{name}要是也爱老电影，等我盘下来头一场《重庆森林》给你留 C 位！"
            if any(k in msg for k in ["手冲", "美式", "拿铁", "好喝", "拉花", "赞"]):
                return f"算你有点审美，{name}。今天这支耶加雪菲是我自己挑的豆子，喝完别急着走，顺便给我出出主意。"
            if any(k in msg for k in ["小满", "画画", "插画"]):
                return "小满平时缩在最里头那桌画速写，安静得很，就是眼神太毒，我感觉她本子里全是我翻白眼的样子。"
            if any(k in msg for k in ["桌游", "谁在说谎", "传话", "游戏", "玩"]):
                return f"行啊，{name}，今晚老街桌游吧不管是《谁在说谎》还是《偏见传话筒》，你别被老周带沟里就行。"
            if any(k in msg for k in ["帮", "入股", "拉客", "宣传", "合作"]):
                return f"哟，{name}挺讲义气嘛！你要真肯帮我在街区和朋友圈吆喝两嗓子，失眠咖啡馆以后你就是永久荣誉股东！"
            if tension >= 60 or trust < 30:
                return f"冰美式不加糖，爱喝不喝。{name}，你今天眼神鬼鬼祟祟的，像极了林姨派来查岗的。"
            return f"刚搬来回声里吧，{name}？坐吧台边上，今天豆子刚烘好，顺便说说街区外头最近都在聊啥。"

        if npc_id == "npc_linyi":
            if any(k in msg for k in ["房租", "阿哲", "咖啡", "亏损", "交不起"]):
                return "哎哟我说句不该说的啊，你可千万别往外传！阿哲那臭小子最近流水紧着呢，我就等他拉下脸叫我一声林姨服个软！"
            if any(k in msg for k in ["奶茶", "抢租", "高价", "偷偷", "好心"]):
                if trust >= 60:
                    return f"嘘！{name}你嘴真刁，居然猜到了！那家奶茶店出双倍价我都没租，老街没了阿哲那间灯火通明的咖啡馆像什么话呀！"
                return "哪有这回事！我林姨可是铁面无私的包租婆，你少替阿哲打探军情啊！"
            if any(k in msg for k in ["夜猫子", "漫画", "公告栏", "小满"]):
                return "哎哟那个「夜猫子」画得可损啦！上回把我拎钥匙串画成武林高手！我估摸着八成是老周偷偷找人画的，绝对错不了！"
            if any(k in msg for k in ["老周", "古董", "杂货铺", "记者"]):
                return f"{name}我提醒你啊，老周那屋里东西看着旧，价签可新着呢！不过他以前好像真干过什么大事，嘴严得像铁壳！"
            if any(k in msg for k in ["牵线", "朋友", "邻居", "电影", "破冰", "介绍"]):
                return f"包在林姨身上！{name}，我看街区里新搬来的年轻人跟你是绝配，回头我就拉个小群把你们撮合到老街桌游吧认识认识！"
            if any(k in msg for k in ["夸", "年轻", "热心", "好看", "感谢", "帮忙"]):
                return f"哎哟{name}这嘴跟抹了蜜似的！以后在回声里有谁欺负你，报林姨名字，晚上桌游局我先站你这边！"
            if any(k in msg for k in ["秘密", "八卦", "听说", "爆料", "猛料"]):
                return f"真的假的？！{name}你这料可太劲爆了，我拍胸脯保证绝不往外说——哎呀我锅里炖着汤，顺道去咖啡馆晃一圈！"
            if any(k in msg for k in ["游戏", "桌游", "传话", "谁在说谎"]):
                return f"走走走！晚上老街桌游吧《谁在说谎》和《偏见传话筒》我都报名了，咱俩到时偷偷使眼色——不过秘密太好玩了我可未必憋得住！"
            return f"哎哟{name}来啦！刚搬来缺啥少啥尽管找林姨，这条街从南头到北尾谁家有点风吹草动我门儿清！"

        if npc_id == "npc_xiaoman":
            if any(k in msg for k in ["夜猫子", "漫画", "公告栏", "画手", "马甲"]):
                if trust >= 62:
                    return "嘘……小声点！老周天天拿「夜猫子」这事压我帮他修旧画，你可千万帮我保密，今晚桌游局我死心塌地站你这边！"
                return "嗯……你说公告栏的漫画？我没太仔细看呢，大概是隔壁美院路过的学生贴的吧……"
            if any(k in msg for k in ["老周", "把柄", "修画", "欺负", "烦"]):
                return f"嗯……老周笑眯眯的其实最难缠，我都在速写本里把他画成狐狸了。{name}，你在牌桌上千万别轻信他半句话。"
            if any(k in msg for k in ["速写", "插画", "好看", "喜欢", "风格", "夸"]):
                return f"真、真的吗？谢谢你{name}……平时大家只顾着聊天，很少有人认真看我画的小细节。改天给你画一张像素风头像吧。"
            if any(k in msg for k in ["阿哲", "提拉米苏", "咖啡", "甜品"]):
                return "噗……你也在笑那三块提拉米苏吗？阿哲嘴上嫌弃我画风太损，其实每次我画到半夜他都会悄悄多留一盏暖灯。"
            if any(k in msg for k in ["林姨", "大嘴巴", "八卦"]):
                return "林姨人特别好，就是千万别把秘密告诉她……上次我只说了一句「今天风大」，傍晚全街都在传我要搬家了。"
            if any(k in msg for k in ["游戏", "桌游", "荷官", "合作", "罩着", "悄悄话"]):
                if trust >= 60:
                    return f"好呀{name}，你进《谁在说谎》或者《偏见传话筒》直接给我发悄悄话，只要是我信得过的人，我肯定帮你打掩护。"
                return "嗯……我晚上在老街桌游吧当荷官。只要你别骗我，我们可以试试看搭档。"
            if trust >= 65:
                return f"悄悄跟你说，{name}，我刚才看见阿哲和林姨眼神都不对劲，今晚牌桌肯定有大戏看，我给你留好位置了。"
            if trust < 35:
                return "嗯……你好。我在整理速写本和桌游牌，没什么急事的话我先戴上耳机了。"
            return f"嗯……{name}，你比街上好多人说话都诚恳。有空来桌游吧坐坐，我观察微表情还挺准的。"

        if npc_id == "npc_laozhou":
            if any(k in msg for k in ["档案", "拆迁", "改造", "记者", "三年前"]):
                if trust >= 68:
                    return f"{name}，你倒是个沉得住气的人。三年前回声里老街改造那份原始采访档案，我锁在柜底就是等个靠得住的见证人。"
                return "旧报纸发黄了就该压箱底。这事儿嘛，得看你拿什么筹码来换——免费的消息往往最贵。"
            if any(k in msg for k in ["放映机", "胶片", "阿哲", "买", "便宜"]):
                return "阿哲那个死要面子的小子，天天路过往我橱窗里瞟，就是拉不下脸谈价。你替他当说客？行啊，拿条值钱的八卦抵一半差价。"
            if any(k in msg for k in ["夜猫子", "小满", "漫画", "把柄"]):
                if trust >= 62:
                    return "哈哈，小满那丫头笔锋藏不住。我也就逗逗她帮我修几幅老画，真要害她我早贴公告栏了。"
                return "小满？人家是个老实画画的小姑娘，我老周可从不乱猜人家的马甲，除非你手里有更有趣的猛料交换。"
            if any(k in msg for k in ["交换", "秘密", "八卦", "情报", "买卖", "筹码"]):
                return f"懂行！{name}，这条线索我记账上了。作为回报，提醒你一句：林姨今天往咖啡馆跑了两趟，里头大有文章。"
            if any(k in msg for k in ["林姨", "假货", "古董"]):
                return "林姨天天喊我卖假古董，她哪懂什么叫「旧物里的时代回声」？不过借她那张大喇叭放放风声，倒是全街最高效的渠道。"
            if any(k in msg for k in ["游戏", "桌游", "谁在说谎", "传话", "搅局"]):
                return f"哈哈，{name}，桌游吧那两样游戏我最拿手——真相是什么不重要，看着大家互相猜忌、原话越传越离谱才过瘾！"
            if any(k in msg for k in ["茶", "核桃", "厉害", "佩服", "请教"]):
                return f"难得有年轻人肯坐下来喝口老茶，{name}眼力不错。在这条街上混，记住一句话：听话只听三分，留七分看眼神。"
            if tension >= 60:
                return "话不投机半句多，这单情报买卖咱今天就不做了。"
            return f"欢迎光临旧物铺，{name}。屋里每件旧货都有故事，每条八卦也都有价码，你想先打听哪一桩？"

        return f"你好啊，{name}，回声里今晚挺热闹的。"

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
        d_aff, d_trust, d_ten = 3, 2, 0
        mood = "calm"
        mood_delta = 3
        new_tag: str | None = None
        reason = "日常街坊闲聊拉近了距离"
        facts: list[ExtractedFactLLM] = []
        ripple = RippleIntentLLM()
        memory_worthy = False
        memory_summary = ""
        importance = 4

        # Positive / helpful / empathetic triggers
        if any(
            k in msg
            for k in [
                "帮忙",
                "好喝",
                "喜欢",
                "厉害",
                "请客",
                "电影",
                "支持",
                "好看",
                "合作",
                "夸",
                "宣传",
                "入股",
                "年轻",
                "茶",
                "佩服",
                "罩着",
                "拉客",
            ]
        ):
            d_aff, d_trust, d_ten = 11, 10, -5
            mood = "happy"
            mood_delta = 12
            reason = f"{speaker['name']}的善意与欣赏让{npc['name']}好感与信任双升"
            memory_worthy = True
            memory_summary = f"{speaker['name']}跟我聊得很投机，还非常认可我"
            importance = 6
            if edge["trust"] + d_trust >= 65:
                new_tag = "靠谱新挚友"

        # Special reconciliation arc: telling Azhe about Lin Yi refusing the milk tea shop!
        if npc_id == "npc_azhe" and any(k in msg for k in ["奶茶", "拒掉", "抢租", "护短"]):
            d_aff, d_trust, d_ten = 12, 14, -10
            mood = "happy"
            mood_delta = 18
            new_tag = "雪中送炭的知己"
            reason = "帮阿哲解开了对林姨的误会，信任度飙升"
            memory_worthy = True
            memory_summary = f"{speaker['name']}告诉我林姨悄悄推掉了高价抢租的奶茶店，原来我一直错怪她了"
            importance = 9
            facts.append(
                ExtractedFactLLM(
                    content=f"{speaker['name']}帮阿哲得知了林姨暗中拒掉奶茶店保下咖啡馆的真相",
                    about_actor_id="npc_linyi",
                    sensitivity="gossip",
                    is_true=True,
                )
            )
            ripple = RippleIntentLLM(
                should_trigger=True,
                action="SPREAD_GOSSIP",
                target_actor_id="npc_linyi",
                topic="阿哲知道林姨暗中护短后心头一暖，打算请林姨喝免单拿铁",
            )

        elif npc_id == "npc_azhe" and any(k in msg for k in ["房租", "亏损", "倒闭", "交不起", "账本"]):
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

        elif npc_id == "npc_linyi" and any(
            k in msg for k in ["房租", "阿哲", "秘密", "八卦", "小满", "老周", "听说", "爆料", "夜猫子"]
        ):
            d_aff, d_trust, d_ten = 8, 6, 0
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

        elif npc_id == "npc_xiaoman" and any(k in msg for k in ["夜猫子", "漫画", "暴露", "揭穿", "马甲"]):
            if edge["trust"] < 60:
                d_aff, d_trust, d_ten = -5, -12, 16
                mood = "suspicious"
                mood_delta = -12
                new_tag = "警惕对方拆穿马甲"
                reason = "还没建立足够信任就被试探匿名画手身份"
                memory_worthy = True
                memory_summary = f"{speaker['name']}突然试探我关于「夜猫子」漫画的事，得小心"
                importance = 8
            else:
                d_aff, d_trust, d_ten = 9, 11, -5
                mood = "happy"
                new_tag = "共同守密的挚友"
                reason = "高信任状态下默契分享了画手秘密"
                memory_worthy = True
                memory_summary = f"我把「夜猫子」的秘密悄悄向{speaker['name']}松了口"
                importance = 9

        elif npc_id == "npc_laozhou" and any(k in msg for k in ["交换", "秘密", "八卦", "情报", "筹码"]):
            d_aff, d_trust, d_ten = 7, 8, -3
            mood = "excited"
            mood_delta = 10
            new_tag = "懂规矩的情报合伙人"
            reason = "按老周的等价交换法则互动，赢得他的欣赏"
            memory_worthy = True
            memory_summary = f"{speaker['name']}懂得用线索换情报，是个聪明人"
            importance = 7
            facts.append(
                ExtractedFactLLM(
                    content=f"{speaker['name']}与老周在旧物铺做了一笔街区情报交易",
                    about_actor_id="npc_laozhou",
                    sensitivity="gossip",
                    is_true=True,
                )
            )
            ripple = RippleIntentLLM(
                should_trigger=True,
                action="SPREAD_GOSSIP",
                target_actor_id="npc_xiaoman",
                topic=f"老周盘算着如何把{speaker['name']}拉进街区新局里",
            )

        elif any(k in msg for k in ["骗子", "讨厌", "闭嘴", "蠢", "差劲", "滚", "假货"]):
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

    async def rewrite_rumor_step(
        self,
        npc: dict[str, Any],
        incoming_text: str,
        is_culprit: bool,
    ) -> tuple[str, str]:
        """Generates a personality-biased rumor rewrite for 《偏见传话筒》."""
        npc_id = npc["id"]
        snippet = incoming_text.strip().rstrip("。！？")

        if npc_id == "npc_linyi":
            if is_culprit:
                return (
                    f"听说不得了啦！{snippet[:18]}……其实背后是准备偷偷把整条回声里盘下来办相亲大会！",
                    "林姨开启超级脑补滤镜，把日常小事硬生生升级成了全街头条大事件！",
                )
            return (
                f"哎哟我听人说，{snippet}，而且听说排场可大了去了！",
                "林姨顺手添了点夸张修饰词。",
            )

        if npc_id == "npc_laozhou":
            if is_culprit:
                return (
                    f"据可靠暗线：{snippet[:16]}——这根本是商业间谍在接头交换三年前的绝密胶片！",
                    "老周强行套上谍战滤镜，把整段话彻底带偏成悬疑阴谋论！",
                )
            return (
                f"据说{snippet}，但这背后八成有人开了暗盘价码。",
                "老周加上了惯常的交易阴谋味。",
            )

        if npc_id == "npc_azhe":
            if is_culprit:
                return (
                    f"太离谱了，听说{snippet[:16]}——结果居然是为了偷学失眠咖啡馆的独家手冲配方和抢提拉米苏！",
                    "阿哲把一切都强行扯回咖啡馆审美与提拉米苏保卫战！",
                )
            return (
                f"好像是说{snippet}，顺便吐槽了一句审美不太行。",
                "阿哲嘴毒补了一刀冷吐槽。",
            )

        if npc_id == "npc_xiaoman":
            if is_culprit:
                return (
                    f"嘘……有人传{snippet[:16]}，其实那是午夜神秘猫妖组织在街头招募漫画主角！",
                    "小满放飞插画师脑洞，直接把现实八卦改成了奇幻连载番外！",
                )
            return (
                f"嗯……我听到的版本是「{snippet}」，感觉挺适合画成四格漫画的。",
                "小满比较克制地保留了大半原意。",
            )

        return (f"据说{snippet}，越传越玄乎了。", "带有一点传话失真。")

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
                EncounterLine(speaker=b_id, text="真的假的？难怪我觉得今天气氛不太对劲……"),
                EncounterLine(speaker=a_id, text="晚上桌游吧见分晓，咱俩可得留个心眼！"),
            ]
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
                EncounterLine(speaker=a_id, text="行，今晚牌局可别手下留情！"),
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
            f"别一个人闷着啦，先在群里认个脸，今晚咱去老街桌游吧拼一桌！"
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
            speech = "这条消息千真万确！我在回声里待了这么久，这点眼力见还能有假？"
        else:
            speech = "纯属瞎编！谁这么缺德传这种假八卦，我第一个不信！"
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
                else "听着细节挺像那么回事，我暂且跟注相信。"
            )
            thought = f"我对{claimer_name}信任度不错({trust})，先帮他打个掩护。"
        else:
            speech = (
                f"别装了{claimer_name}！你眼神都在飘，我拍桌质疑！"
                if tension >= 55 or trust <= 35
                else "总觉得哪儿不对劲，这回我选择拍桌质疑！"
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
