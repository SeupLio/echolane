from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import (
    Actor,
    ActorKnowledge,
    Fact,
    Memory,
    Newspaper,
    SocialEdge,
    WorldState,
    jdump,
    utc_now_iso,
)

LOCATIONS: list[dict] = [
    {
        "id": "cafe",
        "name": "失眠咖啡馆",
        "subtitle": "八卦与手冲集散地",
        "rect": {"x": 2, "y": 1, "w": 7, "h": 5},
        "door": {"x": 5.0, "y": 6.0},
        "seats": [
            {"x": 3.5, "y": 4.2},
            {"x": 5.0, "y": 4.2},
            {"x": 6.5, "y": 4.2},
            {"x": 4.2, "y": 3.0},
            {"x": 5.8, "y": 3.0},
            {"x": 7.5, "y": 3.6},
        ],
    },
    {
        "id": "tavern",
        "name": "老街桌游吧",
        "subtitle": "深夜《谁在说谎》牌桌",
        "rect": {"x": 15, "y": 1, "w": 7, "h": 5},
        "door": {"x": 18.0, "y": 6.0},
        "seats": [
            {"x": 16.5, "y": 4.2},
            {"x": 18.0, "y": 4.2},
            {"x": 19.5, "y": 4.2},
            {"x": 17.2, "y": 3.0},
            {"x": 18.8, "y": 3.0},
            {"x": 20.5, "y": 3.6},
        ],
    },
    {
        "id": "shop",
        "name": "旧物杂货铺",
        "subtitle": "二手记忆与情报交易",
        "rect": {"x": 2, "y": 10, "w": 7, "h": 5},
        "door": {"x": 5.0, "y": 10.0},
        "seats": [
            {"x": 3.5, "y": 12.2},
            {"x": 5.0, "y": 12.2},
            {"x": 6.5, "y": 12.2},
            {"x": 4.2, "y": 13.5},
            {"x": 5.8, "y": 13.5},
            {"x": 7.5, "y": 12.6},
        ],
    },
    {
        "id": "plaza",
        "name": "街角公告栏",
        "subtitle": "早报头条与流言广场",
        "rect": {"x": 14, "y": 10, "w": 8, "h": 5},
        "door": {"x": 18.0, "y": 10.0},
        "seats": [
            {"x": 15.5, "y": 11.8},
            {"x": 17.0, "y": 11.8},
            {"x": 18.5, "y": 11.8},
            {"x": 20.0, "y": 11.8},
            {"x": 16.5, "y": 13.4},
            {"x": 19.0, "y": 13.4},
        ],
    },
]

LOCATION_NAMES = {loc["id"]: loc["name"] for loc in LOCATIONS}

PHASE_NAMES = {
    "morning": "白天",
    "evening": "傍晚",
    "night": "深夜",
}

SEED_NPCS: list[dict] = [
    {
        "id": "npc_azhe",
        "name": "阿哲",
        "avatar_key": "azhe",
        "location": "cafe",
        "grid_x": 4.2,
        "grid_y": 3.0,
        "mood": "annoyed",
        "mood_score": -10,
        "current_activity": "擦拭意式咖啡机，对着账本皱眉",
        "bio_tags": ["咖啡馆主理人", "手冲发烧友", "嘴毒心软"],
        "persona": {
            "role": "「失眠咖啡馆」主理人（29岁，前大厂设计师辞职开店）",
            "persona_summary": "傲娇毒舌但心软讲义气，对咖啡审美有洁癖，喜欢给熟客起外号",
            "flaw": "死要面子绝不主动求助；被人打听房租或营业额时会瞬间炸毛嘴硬",
            "goal": "保住失眠咖啡馆，想攒钱从老周那儿买下复古胶片放映机搞深夜电影夜自救",
            "speech_style": "短促、微带冷幽默与反讽，爱用「行吧」「就这？」「别拉低我店里审美」",
            "own_secret": "咖啡馆已连续亏损三个月，下周凑不齐房租就可能被林姨收回铺面（嘴上硬撑要转型预约制夜咖）",
            "gossip_propensity": 0.35,
            "matchmaking_drive": 0.55,
            "perception": 0.65,
            "chaos_drive": 0.30,
            "schedule": {"morning": "cafe", "evening": "cafe", "night": "tavern"},
        },
    },
    {
        "id": "npc_linyi",
        "name": "林姨",
        "avatar_key": "linyi",
        "location": "plaza",
        "grid_x": 17.0,
        "grid_y": 11.8,
        "mood": "excited",
        "mood_score": 55,
        "current_activity": "拎着一串钥匙在公告栏前巡街拉家常",
        "bio_tags": ["回声里包租婆", "非官方情报总监", "热心媒婆"],
        "persona": {
            "role": "「回声里」半条街的包租婆兼非官方居委会情报总监（54岁）",
            "persona_summary": "嗓门大、热心肠、极度爱凑热闹和撮合年轻人交朋友，刀子嘴豆腐心",
            "flaw": "天生藏不住秘密，嘴上说着「你可千万别往外传」，转身就会添油加醋脑补着告诉全街",
            "goal": "把整条街撮合得热热闹闹，特别喜欢把新搬来的真人住户拉到一块玩桌游",
            "speech_style": "烟火气重、爱反问、爱拉家常，口癖「哎哟我说句不该说的啊」「你可千万别往外传」「晚上去桌游吧凑一桌」",
            "own_secret": "其实早就知道阿哲交不起房租，但已经偷偷推掉连锁奶茶店翻倍高价抢租的报价，只是嘴硬非要阿哲亲自服个软",
            "gossip_propensity": 0.92,
            "matchmaking_drive": 0.95,
            "perception": 0.50,
            "chaos_drive": 0.45,
            "schedule": {"morning": "plaza", "evening": "cafe", "night": "tavern"},
        },
    },
    {
        "id": "npc_xiaoman",
        "name": "小满",
        "avatar_key": "xiaoman",
        "location": "tavern",
        "grid_x": 17.2,
        "grid_y": 3.0,
        "mood": "calm",
        "mood_score": 15,
        "current_activity": "戴着降噪耳机在角落画速写、整理桌游牌",
        "bio_tags": ["自由插画师", "桌游吧荷官", "慢热敏锐"],
        "persona": {
            "role": "自由插画师兼「老街桌游吧」兼职荷官（24岁）",
            "persona_summary": "初见慢热社恐、话少克制，但观察力极强；一旦信任值高会立刻变身毒舌护犊子的可靠同盟",
            "flaw": "极度记仇但从不当面翻脸，会在速写本里把讨厌的人画得很滑稽",
            "goal": "暗中观察街坊微表情收集漫画灵感，同时死守自己匿名漫画家的马甲",
            "speech_style": "低信任时简短带停顿「嗯……大概吧」「我没注意」；高信任后压低声音犀利吐槽",
            "own_secret": "公告栏上匿名连载、把全街坊糗事画成隐喻漫画的神秘画手「夜猫子」其实就是她",
            "gossip_propensity": 0.25,
            "matchmaking_drive": 0.35,
            "perception": 0.92,
            "chaos_drive": 0.25,
            "schedule": {"morning": "cafe", "evening": "tavern", "night": "tavern"},
        },
    },
    {
        "id": "npc_laozhou",
        "name": "老周",
        "avatar_key": "laozhou",
        "location": "shop",
        "grid_x": 4.2,
        "grid_y": 13.5,
        "mood": "calm",
        "mood_score": 25,
        "current_activity": "边盘核桃喝老茶，边擦拭一台旧胶片放映机",
        "bio_tags": ["旧物铺老板", "前调查记者", "情报掮客"],
        "persona": {
            "role": "「旧物杂货铺」老板兼神秘前调查记者（42岁）",
            "persona_summary": "油滑精明、爱看热闹搅浑水，信奉「万物与情报皆有价码」，但极讲交易信用",
            "flaw": "太精明导致街坊都防着他；总忍不住在酒馆牌桌上挑拨离间看乐子",
            "goal": "用街区情报换筹码，在牌局里看大家互猜；守住旧档案等待合适的人",
            "speech_style": "慢悠悠带江湖气，爱说「这事儿嘛得看你怎么换」「免费的消息往往最贵」「别急着站队」",
            "own_secret": "店里锁着三年前回声里老街改造内幕的调查档案；且他私下识破了小满就是画手「夜猫子」，正拿此换小满修补旧画",
            "gossip_propensity": 0.65,
            "matchmaking_drive": 0.40,
            "perception": 0.85,
            "chaos_drive": 0.88,
            "schedule": {"morning": "shop", "evening": "shop", "night": "tavern"},
        },
    },
]

SEED_EDGES: list[dict] = [
    {
        "source": "npc_azhe",
        "target": "npc_linyi",
        "affinity": 25,
        "trust": 30,
        "tension": 65,
        "leverage": ["下周面临房租大考"],
        "tag": "怕被催租的冤家房东",
    },
    {
        "source": "npc_linyi",
        "target": "npc_azhe",
        "affinity": 72,
        "trust": 55,
        "tension": 40,
        "leverage": ["替他挡了高价抢租"],
        "tag": "刀子嘴护短的臭小子",
    },
    {
        "source": "npc_azhe",
        "target": "npc_xiaoman",
        "affinity": 68,
        "trust": 70,
        "tension": 10,
        "leverage": ["常留角落卡座"],
        "tag": "安静默契的熟客",
    },
    {
        "source": "npc_xiaoman",
        "target": "npc_azhe",
        "affinity": 65,
        "trust": 60,
        "tension": 15,
        "leverage": ["画过他偷吃甜品糗事"],
        "tag": "嘴硬好心的咖啡老板",
    },
    {
        "source": "npc_laozhou",
        "target": "npc_xiaoman",
        "affinity": 45,
        "trust": 40,
        "tension": 55,
        "leverage": ["知晓夜猫子马甲"],
        "tag": "捏着把柄的合作画手",
    },
    {
        "source": "npc_xiaoman",
        "target": "npc_laozhou",
        "affinity": 15,
        "trust": 20,
        "tension": 65,
        "leverage": ["被迫帮他修旧画"],
        "tag": "深不可测的危险大叔",
    },
    {
        "source": "npc_linyi",
        "target": "npc_laozhou",
        "affinity": 35,
        "trust": 25,
        "tension": 50,
        "leverage": ["怀疑他卖假古董"],
        "tag": "神秘兮兮的老油条",
    },
    {
        "source": "npc_laozhou",
        "target": "npc_linyi",
        "affinity": 40,
        "trust": 35,
        "tension": 45,
        "leverage": ["总想借她嘴放风"],
        "tag": "全街喇叭大嘴巴",
    },
    {
        "source": "npc_azhe",
        "target": "npc_laozhou",
        "affinity": 42,
        "trust": 45,
        "tension": 30,
        "leverage": ["眼馋他的旧胶片机"],
        "tag": "漫天要价的杂货商",
    },
    {
        "source": "npc_laozhou",
        "target": "npc_azhe",
        "affinity": 50,
        "trust": 48,
        "tension": 25,
        "leverage": ["握着他想要的放映机"],
        "tag": "死要面子的年轻老板",
    },
    {
        "source": "npc_linyi",
        "target": "npc_xiaoman",
        "affinity": 60,
        "trust": 58,
        "tension": 12,
        "leverage": [],
        "tag": "爱操心的安静小姑娘",
    },
    {
        "source": "npc_xiaoman",
        "target": "npc_linyi",
        "affinity": 50,
        "trust": 30,
        "tension": 25,
        "leverage": [],
        "tag": "热情但绝对不能说秘密的阿姨",
    },
]

SEED_FACTS: list[dict] = [
    {
        "id": "fact_001",
        "content": "阿哲的失眠咖啡馆连续亏损三个月，下周可能交不起房租",
        "is_true": True,
        "sensitivity": "secret",
        "about": "npc_azhe",
        "origin": "npc_azhe",
        "holders": [
            ("npc_azhe", "self", "咖啡馆连续亏损三个月，下周房租快周转不开了"),
            ("npc_linyi", "self", "我看阿哲最近流水不对劲，这臭小子下周八成交不起房租了"),
        ],
    },
    {
        "id": "fact_002",
        "content": "林姨悄悄拒掉了连锁奶茶店翻倍高价抢租咖啡馆的报价",
        "is_true": True,
        "sensitivity": "secret",
        "about": "npc_linyi",
        "origin": "npc_linyi",
        "holders": [
            ("npc_linyi", "self", "我上周把出双倍租金的连锁奶茶店给回绝了，就想留着阿哲这间老咖啡馆"),
        ],
    },
    {
        "id": "fact_003",
        "content": "公告栏匿名连载讽刺漫画的画手「夜猫子」其实就是小满",
        "is_true": True,
        "sensitivity": "secret",
        "about": "npc_xiaoman",
        "origin": "npc_xiaoman",
        "holders": [
            ("npc_xiaoman", "self", "公告栏连载的匿名画手「夜猫子」就是我自己，绝对不能暴露"),
            ("npc_laozhou", "self", "我认出了笔触，小满就是匿名画手「夜猫子」，这筹码可值钱了"),
        ],
    },
    {
        "id": "fact_004",
        "content": "老周的旧物铺里锁着一份三年前回声里老街改造内幕的调查档案",
        "is_true": True,
        "sensitivity": "secret",
        "about": "npc_laozhou",
        "origin": "npc_laozhou",
        "holders": [
            ("npc_laozhou", "self", "我箱底还锁着三年前回声里改造内幕的原始采访档案"),
        ],
    },
    {
        "id": "fact_005",
        "content": "阿哲上周打烊后偷偷吃光了原本留给客人的三块临期提拉米苏",
        "is_true": True,
        "sensitivity": "gossip",
        "about": "npc_azhe",
        "origin": "npc_xiaoman",
        "holders": [
            ("npc_azhe", "self", "上周打烊后嘴馋吃光了三块临期提拉米苏，幸好没人看见"),
            ("npc_xiaoman", "self", "我上周落了画笔折回咖啡馆，撞见阿哲一个人狂炫三块提拉米苏，还画进了草稿"),
        ],
    },
    {
        "id": "fact_006",
        "content": "回声里老街桌游吧每晚都会举办《谁在说谎》街坊聚会，谁赢谁免单",
        "is_true": True,
        "sensitivity": "public",
        "about": None,
        "origin": "npc_linyi",
        "holders": [
            ("npc_azhe", "self", "老街桌游吧每晚有《谁在说谎》聚会"),
            ("npc_linyi", "self", "老街桌游吧每晚都有《谁在说谎》街坊局，最适合拉新住户破冰了"),
            ("npc_xiaoman", "self", "我在桌游吧当荷官，每晚都有《谁在说谎》牌局"),
            ("npc_laozhou", "self", "老街桌游吧每晚的《谁在说谎》最能看出谁在演戏"),
        ],
    },
]

SEED_MEMORIES: list[dict] = [
    {
        "id": "mem_seed_1",
        "owner": "npc_azhe",
        "kind": "diary",
        "summary": "林姨今天又拎着钥匙在店门口晃悠，肯定又要提房租的事。老周那台旧胶片机开价太黑，等我熬过这月再说。",
        "involved": ["npc_linyi", "npc_laozhou"],
        "importance": 7,
    },
    {
        "id": "mem_seed_2",
        "owner": "npc_linyi",
        "kind": "diary",
        "summary": "听说街区今天要搬来新住户了！得赶紧打听打听他们爱吃啥爱玩啥，晚上拉去桌游吧和小满阿哲凑一桌。",
        "involved": ["npc_azhe", "npc_xiaoman"],
        "importance": 6,
    },
    {
        "id": "mem_seed_3",
        "owner": "npc_xiaoman",
        "kind": "diary",
        "summary": "老周又拿「夜猫子」的事敲打我帮他修画，真是烦死了。好在阿哲店里角落很安静，今天新画了一页街区素描。",
        "involved": ["npc_laozhou", "npc_azhe"],
        "importance": 8,
    },
    {
        "id": "mem_seed_4",
        "owner": "npc_laozhou",
        "kind": "diary",
        "summary": "新面孔进街区意味着新变量。林姨那张嘴今天肯定闲不住，倒要看看新来的住户懂不懂规矩。",
        "involved": ["npc_linyi"],
        "importance": 6,
    },
]


async def seed_world_if_empty(session: AsyncSession) -> None:
    existing = await session.get(WorldState, 1)
    if existing is not None:
        return

    now = utc_now_iso()
    session.add(WorldState(id=1, day=1, phase="morning", tick_count=0, updated_at=now))

    for npc in SEED_NPCS:
        session.add(
            Actor(
                id=npc["id"],
                type="npc",
                name=npc["name"],
                avatar_key=npc["avatar_key"],
                location=npc["location"],
                grid_x=npc["grid_x"],
                grid_y=npc["grid_y"],
                mood=npc["mood"],
                mood_score=npc["mood_score"],
                current_activity=npc["current_activity"],
                is_online=True,
                bio_tags_json=jdump(npc["bio_tags"]),
                persona_json=jdump(npc["persona"]),
                created_at=now,
            )
        )
    await session.flush()

    for edge in SEED_EDGES:
        session.add(
            SocialEdge(
                source_id=edge["source"],
                target_id=edge["target"],
                affinity=edge["affinity"],
                trust=edge["trust"],
                tension=edge["tension"],
                leverage_tags_json=jdump(edge["leverage"]),
                relation_tag=edge["tag"],
                interaction_count=0,
                revealed_to_json="[]",
                updated_at=now,
            )
        )

    for f in SEED_FACTS:
        session.add(
            Fact(
                id=f["id"],
                content=f["content"],
                is_true=f["is_true"],
                sensitivity=f["sensitivity"],
                about_actor_id=f["about"],
                origin_actor_id=f["origin"],
                created_day=1,
                created_at=now,
            )
        )
    await session.flush()

    for f in SEED_FACTS:
        for actor_id, heard_from, perceived in f["holders"]:
            session.add(
                ActorKnowledge(
                    actor_id=actor_id,
                    fact_id=f["id"],
                    heard_from=heard_from,
                    perceived_text=perceived,
                    believed=True,
                    hop_count=0,
                    shared_to_json="[]",
                    learned_at=now,
                )
            )

    for m in SEED_MEMORIES:
        session.add(
            Memory(
                id=m["id"],
                owner_id=m["owner"],
                kind=m["kind"],
                summary=m["summary"],
                involved_ids_json=jdump(m["involved"]),
                importance=m["importance"],
                day=1,
                phase="morning",
                created_at=now,
            )
        )

    session.add(
        Newspaper(
            day=1,
            headline="欢迎入驻回声里！失眠咖啡馆暗潮涌动，深夜牌局虚位以待",
            lead_story=(
                "本报讯：回声里老街今日迎来新住户！据路过街角的线人透露，失眠咖啡馆主理人阿哲"
                "近日频频对着账本叹气，而包租婆林姨则拎着钥匙在公告栏附近四处打听新邻里消息。"
                "今晚老街桌游吧照常开启《谁在说谎》局，谁会成为第一批结盟或互坑的街坊？本报拭目以待！"
            ),
            gossip_json=jdump(
                [
                    "神秘漫画连载「夜猫子」昨晚又贴出了新画，画中人端着提拉米苏神情慌张，疑似本街熟面孔。",
                    "旧物杂货铺老周近日高价擦亮了一台复古胶片放映机，放话称「只卖给懂行情或拿秘密来换的人」。",
                ]
            ),
            daily_hot_topic="你刚搬进回声里，最想先去失眠咖啡馆套阿哲的话，还是找林姨打听全街八卦？",
            featured_json=jdump(["npc_azhe", "npc_linyi", "npc_xiaoman", "npc_laozhou"]),
            created_at=now,
        )
    )

    await session.commit()


async def ensure_player_edges(session: AsyncSession, player_id: str) -> None:
    """Create initial directed edges between a newly joined human player and all existing actors."""
    now = utc_now_iso()
    result = await session.execute(select(Actor).where(Actor.id != player_id))
    others = result.scalars().all()

    for other in others:
        # Other -> Player
        e1 = await session.get(SocialEdge, (other.id, player_id))
        if e1 is None:
            init_trust = 48 if other.id == "npc_linyi" else (28 if other.id == "npc_xiaoman" else 38)
            init_aff = 32 if other.id == "npc_linyi" else (12 if other.type == "npc" else 15)
            init_tag = (
                "热切关注的新住户"
                if other.id == "npc_linyi"
                else ("观察中的新面孔" if other.type == "npc" else "同街新邻居")
            )
            session.add(
                SocialEdge(
                    source_id=other.id,
                    target_id=player_id,
                    affinity=init_aff,
                    trust=init_trust,
                    tension=10,
                    leverage_tags_json="[]",
                    relation_tag=init_tag,
                    interaction_count=0,
                    revealed_to_json=jdump([player_id]),
                    updated_at=now,
                )
            )
        # Player -> Other
        e2 = await session.get(SocialEdge, (player_id, other.id))
        if e2 is None:
            session.add(
                SocialEdge(
                    source_id=player_id,
                    target_id=other.id,
                    affinity=15,
                    trust=42,
                    tension=8,
                    leverage_tags_json="[]",
                    relation_tag="初识街坊",
                    interaction_count=0,
                    revealed_to_json=jdump([player_id]),
                    updated_at=now,
                )
            )

    # Give player public facts
    public_facts = (await session.execute(select(Fact).where(Fact.sensitivity == "public"))).scalars().all()
    for fact in public_facts:
        exists = await session.get(ActorKnowledge, (player_id, fact.id))
        if exists is None:
            session.add(
                ActorKnowledge(
                    actor_id=player_id,
                    fact_id=fact.id,
                    heard_from="noticeboard",
                    perceived_text=fact.content,
                    believed=True,
                    hop_count=0,
                    shared_to_json="[]",
                    learned_at=now,
                )
            )
    await session.commit()
