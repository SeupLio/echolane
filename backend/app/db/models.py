from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import Boolean, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def jdump(val: Any) -> str:
    return json.dumps(val, ensure_ascii=False)


def jload(raw: str | None, default: Any) -> Any:
    if not raw:
        return default
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return default


class Base(DeclarativeBase):
    pass


class WorldState(Base):
    __tablename__ = "world_state"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    day: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    phase: Mapped[str] = mapped_column(String(16), nullable=False, default="morning")
    tick_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    active_game_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    updated_at: Mapped[str] = mapped_column(String(40), nullable=False, default=utc_now_iso)


class Actor(Base):
    __tablename__ = "actors"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    type: Mapped[str] = mapped_column(String(16), nullable=False)  # npc | human
    name: Mapped[str] = mapped_column(String(64), nullable=False)
    avatar_key: Mapped[str] = mapped_column(String(32), nullable=False, default="default")
    location: Mapped[str] = mapped_column(String(32), nullable=False, default="plaza")
    grid_x: Mapped[float] = mapped_column(Float, nullable=False, default=12.0)
    grid_y: Mapped[float] = mapped_column(Float, nullable=False, default=8.0)
    mood: Mapped[str] = mapped_column(String(24), nullable=False, default="calm")
    mood_score: Mapped[int] = mapped_column(Integer, nullable=False, default=20)
    current_activity: Mapped[str] = mapped_column(String(120), nullable=False, default="闲逛中")
    is_online: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    bio_tags_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    persona_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[str] = mapped_column(String(40), nullable=False, default=utc_now_iso)

    @property
    def bio_tags(self) -> list[str]:
        return jload(self.bio_tags_json, [])

    @property
    def persona(self) -> dict[str, Any]:
        return jload(self.persona_json, {})


class SocialEdge(Base):
    __tablename__ = "social_edges"
    __table_args__ = (Index("idx_edges_target", "target_id"),)

    source_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("actors.id", ondelete="CASCADE"), primary_key=True
    )
    target_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("actors.id", ondelete="CASCADE"), primary_key=True
    )
    affinity: Mapped[int] = mapped_column(Integer, nullable=False, default=10)
    trust: Mapped[int] = mapped_column(Integer, nullable=False, default=40)
    tension: Mapped[int] = mapped_column(Integer, nullable=False, default=10)
    leverage_tags_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    relation_tag: Mapped[str] = mapped_column(String(64), nullable=False, default="初识街坊")
    interaction_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    revealed_to_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    updated_at: Mapped[str] = mapped_column(String(40), nullable=False, default=utc_now_iso)

    @property
    def leverage_tags(self) -> list[str]:
        return jload(self.leverage_tags_json, [])

    @property
    def revealed_to(self) -> list[str]:
        return jload(self.revealed_to_json, [])


class Fact(Base):
    __tablename__ = "facts"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    is_true: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    sensitivity: Mapped[str] = mapped_column(String(16), nullable=False, default="gossip")
    about_actor_id: Mapped[str | None] = mapped_column(
        String(64), ForeignKey("actors.id", ondelete="SET NULL"), nullable=True
    )
    origin_actor_id: Mapped[str | None] = mapped_column(
        String(64), ForeignKey("actors.id", ondelete="SET NULL"), nullable=True
    )
    created_day: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_at: Mapped[str] = mapped_column(String(40), nullable=False, default=utc_now_iso)


class ActorKnowledge(Base):
    __tablename__ = "actor_knowledge"

    actor_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("actors.id", ondelete="CASCADE"), primary_key=True
    )
    fact_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("facts.id", ondelete="CASCADE"), primary_key=True
    )
    heard_from: Mapped[str] = mapped_column(String(64), nullable=False, default="self")
    perceived_text: Mapped[str] = mapped_column(Text, nullable=False)
    believed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    hop_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    shared_to_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    learned_at: Mapped[str] = mapped_column(String(40), nullable=False, default=utc_now_iso)

    @property
    def shared_to(self) -> list[str]:
        return jload(self.shared_to_json, [])


class Memory(Base):
    __tablename__ = "memories"
    __table_args__ = (Index("idx_memories_owner_time", "owner_id", "day", "created_at"),)

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    owner_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("actors.id", ondelete="CASCADE"), nullable=False
    )
    kind: Mapped[str] = mapped_column(String(24), nullable=False, default="episodic")
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    involved_ids_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    importance: Mapped[int] = mapped_column(Integer, nullable=False, default=5)
    day: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    phase: Mapped[str] = mapped_column(String(16), nullable=False, default="morning")
    created_at: Mapped[str] = mapped_column(String(40), nullable=False, default=utc_now_iso)

    @property
    def involved_ids(self) -> list[str]:
        return jload(self.involved_ids_json, [])


class Room(Base):
    __tablename__ = "rooms"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    type: Mapped[str] = mapped_column(String(24), nullable=False)  # dm | ai_group | location_public
    title: Mapped[str] = mapped_column(String(120), nullable=False)
    member_ids_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    created_by: Mapped[str] = mapped_column(String(64), nullable=False)
    context_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[str] = mapped_column(String(40), nullable=False, default=utc_now_iso)

    @property
    def member_ids(self) -> list[str]:
        return jload(self.member_ids_json, [])


class Message(Base):
    __tablename__ = "messages"
    __table_args__ = (Index("idx_messages_room_time", "room_id", "created_at"),)

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    room_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("rooms.id", ondelete="CASCADE"), nullable=False
    )
    sender_id: Mapped[str] = mapped_column(String(64), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    kind: Mapped[str] = mapped_column(String(24), nullable=False, default="text")
    created_at: Mapped[str] = mapped_column(String(40), nullable=False, default=utc_now_iso)


class RippleLog(Base):
    __tablename__ = "ripple_logs"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    day: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    phase: Mapped[str] = mapped_column(String(16), nullable=False, default="morning")
    event_type: Mapped[str] = mapped_column(String(32), nullable=False)
    from_actor_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    to_actor_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    headline_snippet: Mapped[str] = mapped_column(Text, nullable=False)
    payload_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    created_at: Mapped[str] = mapped_column(String(40), nullable=False, default=utc_now_iso)


class Newspaper(Base):
    __tablename__ = "newspapers"

    day: Mapped[int] = mapped_column(Integer, primary_key=True)
    headline: Mapped[str] = mapped_column(String(160), nullable=False)
    lead_story: Mapped[str] = mapped_column(Text, nullable=False)
    gossip_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    daily_hot_topic: Mapped[str] = mapped_column(Text, nullable=False)
    featured_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    created_at: Mapped[str] = mapped_column(String(40), nullable=False, default=utc_now_iso)

    @property
    def gossip_corner(self) -> list[str]:
        return jload(self.gossip_json, [])

    @property
    def featured_actors(self) -> list[str]:
        return jload(self.featured_json, [])


class GameSession(Base):
    __tablename__ = "game_sessions"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    game_type: Mapped[str] = mapped_column(String(32), nullable=False, default="whos_lying")
    stage: Mapped[str] = mapped_column(String(24), nullable=False, default="LOBBY")
    round_no: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    max_rounds: Mapped[int] = mapped_column(Integer, nullable=False, default=3)
    participants_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    state_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    created_at: Mapped[str] = mapped_column(String(40), nullable=False, default=utc_now_iso)
    finished_at: Mapped[str | None] = mapped_column(String(40), nullable=True)
