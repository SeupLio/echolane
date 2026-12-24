from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


# --- REST Request / Response Schemas ---

class JoinRequest(BaseModel):
    nickname: str = Field(min_length=1, max_length=24)
    avatar_key: str = Field(default="player_amber", max_length=32)
    bio_tags: list[str] = Field(default_factory=lambda: ["复古电影", "桌游爱好者"], max_length=4)


class ActorDTO(BaseModel):
    id: str
    type: str
    name: str
    avatar_key: str
    location: str
    grid_x: float
    grid_y: float
    mood: str
    mood_score: int
    current_activity: str
    is_online: bool
    bio_tags: list[str] = Field(default_factory=list)
    role_title: str | None = None


class EdgeDTO(BaseModel):
    source: str
    target: str
    affinity: int
    trust: int
    tension: int
    leverage_tags: list[str]
    relation_tag: str


class GraphResponse(BaseModel):
    view: Literal["player", "god"]
    nodes: list[ActorDTO]
    edges: list[EdgeDTO]


class RoomDTO(BaseModel):
    id: str
    type: str
    title: str
    member_ids: list[str]
    created_by: str
    context_reason: str | None = None
    last_message: str | None = None
    created_at: str


class MessageDTO(BaseModel):
    id: str
    room_id: str
    sender_id: str
    sender_name: str
    content: str
    kind: str
    created_at: str


class NewspaperDTO(BaseModel):
    day: int
    headline: str
    lead_story: str
    gossip_corner: list[str]
    daily_hot_topic: str
    featured_actors: list[str]
    created_at: str


class TriggerEncounterRequest(BaseModel):
    npc_a: str = "npc_linyi"
    npc_b: str = "npc_azhe"
    location: str | None = None


class CreateGameRequest(BaseModel):
    host_id: str
    invited_actor_ids: list[str] = Field(default_factory=list)


class UpdateLlmConfigRequest(BaseModel):
    llm_mode: Literal["mock", "live"] | None = None
    llm_base_url: str | None = None
    llm_api_key: str | None = None
    fast_model: str | None = None
    smart_model: str | None = None


# --- LLM Structured Output Schemas ---

class EdgeDeltaLLM(BaseModel):
    d_affinity: int = 0
    d_trust: int = 0
    d_tension: int = 0
    new_relation_tag: str | None = None
    add_leverage: list[str] = Field(default_factory=list)
    reason: str = ""


class ExtractedFactLLM(BaseModel):
    content: str
    about_actor_id: str | None = None
    sensitivity: Literal["public", "gossip", "secret"] = "gossip"
    is_true: bool = True


class RippleIntentLLM(BaseModel):
    should_trigger: bool = False
    action: Literal["NONE", "SPREAD_GOSSIP", "DM_PLAYER", "INVITE_GAME"] = "NONE"
    target_actor_id: str | None = None
    topic: str = ""


class PostTurnJudgment(BaseModel):
    mood_after: Literal["calm", "happy", "annoyed", "suspicious", "excited", "hurt"] = "calm"
    mood_delta: int = 0
    edge_delta: EdgeDeltaLLM = Field(default_factory=EdgeDeltaLLM)
    memory_worthy: bool = False
    memory_summary: str = ""
    memory_importance: int = 5
    extracted_facts: list[ExtractedFactLLM] = Field(default_factory=list)
    ripple_intent: RippleIntentLLM = Field(default_factory=RippleIntentLLM)


class EncounterLine(BaseModel):
    speaker: str
    text: str


class TransferredFactLLM(BaseModel):
    fact_id: str
    from_id: str
    to_id: str
    distorted_text: str
    believed: bool = True


class NamedEdgeDeltaLLM(BaseModel):
    source: str
    target: str
    d_affinity: int = 0
    d_trust: int = 0
    d_tension: int = 0
    new_tag: str | None = None
    reason: str = ""


class EncounterOutcome(BaseModel):
    dialogue: list[EncounterLine] = Field(default_factory=list)
    transferred_facts: list[TransferredFactLLM] = Field(default_factory=list)
    graph_deltas: list[NamedEdgeDeltaLLM] = Field(default_factory=list)
    public_bubble_hint: str = "街角传来了低声议论……"


class MatchmakerDecision(BaseModel):
    should_create_group: bool = False
    host_npc_id: str = "npc_linyi"
    player_a_id: str | None = None
    player_b_id: str | None = None
    group_title: str = "回声里小聚群"
    context_reason: str = ""
    icebreaker_message: str = ""


class GameClaimDecision(BaseModel):
    claimed_truth: bool = True
    speech: str = "这事儿千真万确，我亲耳听见的！"


class GameVoteDecision(BaseModel):
    choice: Literal["believe", "doubt"] = "believe"
    public_speech: str = "听着好像有点道理，我先信你一回。"
    snitch_whisper: bool = False
    snitch_speech: str = ""
    internal_thought: str = "先观望一下局势。"


class NewspaperDraft(BaseModel):
    headline: str
    lead_story: str
    gossip_corner: list[str]
    daily_hot_topic: str
