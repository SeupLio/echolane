import type {
  Actor,
  ChatMessage,
  GameState,
  LlmStatus,
  LocationDef,
  Newspaper,
  NpcInspectorData,
  RippleLogItem,
  Room,
  RumorGameState,
  SocialEdge,
  WorldPhase,
} from "../types";

async function req<T>(url: string, options?: RequestInit): Promise<T> {
  const res = await fetch(url, {
    headers: { "Content-Type": "application/json", ...(options?.headers ?? {}) },
    ...options,
  });
  if (!res.ok) {
    let msg = `请求失败 (${res.status})`;
    try {
      const err = await res.json();
      if (err?.detail) msg = String(err.detail);
    } catch {
      // ignore
    }
    throw new Error(msg);
  }
  return res.json() as Promise<T>;
}

export const api = {
  joinWorld(nickname: string, avatar_key: string, bio_tags: string[]) {
    return req<{ player: Actor; rooms: Room[]; llm: LlmStatus }>("/api/auth/join", {
      method: "POST",
      body: JSON.stringify({ nickname, avatar_key, bio_tags }),
    });
  },

  getWorldState() {
    return req<{
      day: number;
      phase: WorldPhase;
      phase_cn: string;
      tick_count: number;
      active_game_id: string | null;
      locations: LocationDef[];
      actors: Actor[];
      online_player_ids: string[];
      recent_ripples: RippleLogItem[];
      llm: LlmStatus;
    }>("/api/world/state");
  },

  getGraph(view: "player" | "god", viewerId?: string) {
    const q = new URLSearchParams({ view });
    if (viewerId) q.set("viewer_id", viewerId);
    return req<{ view: "player" | "god"; nodes: Actor[]; edges: SocialEdge[] }>(
      `/api/graph?${q.toString()}`
    );
  },

  getRooms(playerId: string) {
    return req<{ rooms: Room[] }>(`/api/rooms?player_id=${encodeURIComponent(playerId)}`);
  },

  openDm(player_id: string, target_id: string) {
    return req<{ room: Room; messages: ChatMessage[] }>("/api/rooms/dm", {
      method: "POST",
      body: JSON.stringify({ player_id, target_id }),
    });
  },

  getRoomMessages(roomId: string) {
    return req<{ messages: ChatMessage[] }>(`/api/rooms/${encodeURIComponent(roomId)}/messages`);
  },

  getLatestNewspaper() {
    return req<Newspaper>("/api/newspaper/latest");
  },

  getNpcInspector(npcId: string) {
    return req<NpcInspectorData>(`/api/npcs/${encodeURIComponent(npcId)}/inspector`);
  },

  getWorldFacts(view: "player" | "god", viewerId?: string) {
    const q = new URLSearchParams({ view });
    if (viewerId) q.set("viewer_id", viewerId);
    return req<{ facts: Array<Record<string, unknown>> }>(`/api/world/facts?${q.toString()}`);
  },

  // Debug / Demo console
  advancePhase() {
    return req<{ day: number; phase: WorldPhase; side_effects: Record<string, unknown> }>(
      "/api/debug/advance-phase",
      { method: "POST" }
    );
  },

  triggerEncounter(npc_a: string, npc_b: string, location?: string) {
    return req<{
      location: string;
      dialogue: Array<{ speaker: string; speaker_name: string; text: string }>;
      hint: string;
    }>("/api/debug/trigger-encounter", {
      method: "POST",
      body: JSON.stringify({ npc_a, npc_b, location }),
    });
  },

  triggerMatchmaking() {
    return req<{ room: Room }>("/api/debug/trigger-matchmaking", { method: "POST" });
  },

  resetWorld() {
    return req<{ status: string }>("/api/debug/reset-world", { method: "POST" });
  },

  updateLlmConfig(payload: {
    llm_mode?: "mock" | "live";
    llm_base_url?: string;
    llm_api_key?: string;
    fast_model?: string;
    smart_model?: string;
  }) {
    return req<LlmStatus>("/api/debug/llm-config", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  // Mini-game
  getActiveGame(viewerId?: string) {
    const q = viewerId ? `?viewer_id=${encodeURIComponent(viewerId)}` : "";
    return req<{ game: GameState | null }>(`/api/game/active${q}`);
  },

  createGame(host_id: string, invited_actor_ids: string[] = []) {
    return req<{ game: GameState }>("/api/game/create", {
      method: "POST",
      body: JSON.stringify({ host_id, invited_actor_ids }),
    });
  },

  gameClaim(sessionId: string, actor_id: string, claimed_truth: boolean, speech: string) {
    return req<{ game: GameState }>(`/api/game/${sessionId}/claim`, {
      method: "POST",
      body: JSON.stringify({ actor_id, claimed_truth, speech }),
    });
  },

  gameDiscuss(sessionId: string, actor_id: string, content: string) {
    return req<{ game: GameState }>(`/api/game/${sessionId}/discuss`, {
      method: "POST",
      body: JSON.stringify({ actor_id, content }),
    });
  },

  gameWhisper(sessionId: string, from_id: string, to_id: string, content: string) {
    return req<{ game: GameState }>(`/api/game/${sessionId}/whisper`, {
      method: "POST",
      body: JSON.stringify({ from_id, to_id, content }),
    });
  },

  gameStartVoting(sessionId: string, actor_id: string) {
    return req<{ game: GameState }>(`/api/game/${sessionId}/start-voting`, {
      method: "POST",
      body: JSON.stringify({ actor_id }),
    });
  },

  gameVote(sessionId: string, actor_id: string, choice: "believe" | "doubt") {
    return req<{ game: GameState }>(`/api/game/${sessionId}/vote`, {
      method: "POST",
      body: JSON.stringify({ actor_id, choice }),
    });
  },

  gameNext(sessionId: string, actor_id: string) {
    return req<{ game: GameState }>(`/api/game/${sessionId}/next`, {
      method: "POST",
      body: JSON.stringify({ actor_id }),
    });
  },

  // Mini-game #2: 《偏见传话筒 · Rumor Chain》
  getRumorSeeds() {
    return req<{ seeds: string[] }>("/api/game/rumor/seeds");
  },

  getActiveRumorGame(viewerId?: string) {
    const q = viewerId ? `?viewer_id=${encodeURIComponent(viewerId)}` : "";
    return req<{ rumor_game: RumorGameState | null }>(`/api/game/rumor/active${q}`);
  },

  createRumorGame(host_id: string, seed_text: string) {
    return req<{ rumor_game: RumorGameState }>("/api/game/rumor/create", {
      method: "POST",
      body: JSON.stringify({ host_id, seed_text }),
    });
  },

  submitRumorRelay(sessionId: string, actor_id: string, rewritten_text: string) {
    return req<{ rumor_game: RumorGameState }>(`/api/game/rumor/${sessionId}/relay`, {
      method: "POST",
      body: JSON.stringify({ actor_id, rewritten_text }),
    });
  },

  voteRumorCulprit(sessionId: string, voter_id: string, suspect_actor_id: string) {
    return req<{ rumor_game: RumorGameState }>(`/api/game/rumor/${sessionId}/vote`, {
      method: "POST",
      body: JSON.stringify({ voter_id, suspect_actor_id }),
    });
  },
};
