export type WorldPhase = "morning" | "evening" | "night";

export interface LocationDef {
  id: string;
  name: string;
  subtitle: string;
  rect: { x: number; y: number; w: number; h: number };
  door: { x: number; y: number };
  seats: Array<{ x: number; y: number }>;
}

export interface Actor {
  id: string;
  type: "npc" | "human";
  name: string;
  avatar_key: string;
  location: string;
  grid_x: number;
  grid_y: number;
  mood: string;
  mood_score: number;
  current_activity: string;
  is_online: boolean;
  bio_tags: string[];
  role_title?: string | null;
}

export interface SocialEdge {
  source: string;
  target: string;
  affinity: number;
  trust: number;
  tension: number;
  leverage_tags: string[];
  relation_tag: string;
}

export interface EdgeDelta extends SocialEdge {
  d_affinity: number;
  d_trust: number;
  d_tension: number;
  new_tag: string;
  reason: string;
}

export interface RipplePulse {
  id: string;
  from_id: string;
  to_id: string;
  fact_summary: string;
  sentiment: "positive" | "negative" | "drama";
  ts: number;
}

export interface RippleLogItem {
  id: string;
  day: number;
  phase: string;
  event_type: string;
  from_actor_id?: string | null;
  to_actor_id?: string | null;
  headline_snippet: string;
  created_at: string;
}

export interface Room {
  id: string;
  type: "dm" | "ai_group" | "location_public";
  title: string;
  member_ids: string[];
  created_by: string;
  context_reason?: string | null;
  last_message?: string | null;
  created_at: string;
}

export interface ChatMessage {
  id: string;
  room_id: string;
  sender_id: string;
  sender_name: string;
  content: string;
  kind: string;
  created_at: string;
  streaming?: boolean;
}

export interface Newspaper {
  day: number;
  headline: string;
  lead_story: string;
  gossip_corner: string[];
  daily_hot_topic: string;
  featured_actors: string[];
  created_at: string;
}

export interface LlmStatus {
  llm_mode: "mock" | "live";
  is_live_active: boolean;
  llm_base_url: string;
  fast_model: string;
  smart_model: string;
  has_api_key: boolean;
}

export interface NpcInspectorData {
  actor: Actor;
  persona: Record<string, unknown>;
  diaries: Array<{ id: string; day: number; phase: string; summary: string; created_at: string }>;
  memories: Array<{
    id: string;
    kind: string;
    day: number;
    phase: string;
    summary: string;
    importance: number;
    created_at: string;
  }>;
  known_facts: Array<{
    fact_id: string;
    original_content: string;
    perceived_text: string;
    is_distorted: boolean;
    sensitivity: string;
    heard_from: string;
    hop_count: number;
  }>;
  outgoing_edges: Array<SocialEdge & { target_name: string }>;
}

export interface GameParticipant {
  seat: number;
  actor_id: string;
  name: string;
  type: "human" | "npc";
  avatar_key: string;
  score: number;
}

export interface GameDiscussion {
  id: string;
  sender_id: string;
  sender_name: string;
  content: string;
  kind: string;
}

export interface GameWhisper {
  id: string;
  from_id: string;
  from_name: string;
  to_id: string;
  to_name: string;
  content: string;
}

export interface SnitchAlert {
  snitch_id: string;
  snitch_name: string;
  victim_id: string;
  victim_name: string;
  speech: string;
}

export interface GameState {
  session_id: string;
  game_type: string;
  stage: "LOBBY" | "CLAIMING" | "DISCUSSION" | "VOTING" | "REVEAL" | "SETTLEMENT";
  round_no: number;
  max_rounds: number;
  participants: GameParticipant[];
  claimer_id: string;
  current_card: { card_id: string; text: string; is_true: boolean | null } | null;
  claimed_truth: boolean | null;
  claim_speech: string | null;
  discussions: GameDiscussion[];
  whispers: GameWhisper[];
  snitch_alerts: SnitchAlert[];
  votes: Record<string, { choice?: string; locked?: boolean; speech?: string; thought?: string }>;
  last_round_result: {
    round_no: number;
    claimer_id: string;
    card_text: string;
    actual_truth: boolean;
    claimed_truth: boolean;
    claimer_was_honest: boolean;
    fooled_ids: string[];
    caught_by_ids: string[];
    score_changes: Record<string, number>;
  } | null;
  aftermath: {
    winner_ids: string[];
    winner_names: string[];
    mvp_summary: string;
    graph_deltas: EdgeDelta[];
    unlocked_badges: string[];
  } | null;
}

export interface RumorStep {
  step_no: number;
  actor_id: string;
  actor_name: string;
  avatar_key?: string;
  text: string;
  bias_note: string;
  is_culprit?: boolean;
}

export interface RumorGameState {
  session_id: string;
  game_type: "rumor_chain";
  stage: "RELAY" | "GUESSING" | "REVEAL";
  participants: Array<{
    seat: number;
    actor_id: string;
    name: string;
    type: "human" | "npc";
    avatar_key: string;
  }>;
  seed_text: string;
  final_text: string;
  steps: RumorStep[];
  total_relays: number;
  completed_relays: number;
  current_relay_actor: {
    seat: number;
    actor_id: string;
    name: string;
    type: "human" | "npc";
    avatar_key: string;
  } | null;
  incoming_for_viewer: string | null;
  culprit_id: string | null;
  culprit_name: string | null;
  votes: Record<string, string>;
  aftermath: {
    guessed_right: boolean;
    culprit_id: string;
    culprit_name: string;
    new_fact_id: string;
    final_rumor: string;
    summary: string;
    graph_deltas: EdgeDelta[];
  } | null;
}
