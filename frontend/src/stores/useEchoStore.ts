import { create } from "zustand";
import { api } from "../services/api";
import { echoWs } from "../services/ws";
import type {
  Actor,
  ChatMessage,
  EdgeDelta,
  GameState,
  LlmStatus,
  LocationDef,
  Newspaper,
  NpcInspectorData,
  RippleLogItem,
  RipplePulse,
  Room,
  RumorGameState,
  SocialEdge,
  WorldPhase,
} from "../types";

export interface ToastNotice {
  id: string;
  text: string;
  tone: "amber" | "emerald" | "rose" | "sky";
  actionLabel?: string;
  onAction?: () => void;
}

interface EchoStore {
  // Identity & connection
  me: Actor | null;
  wsConnected: boolean;
  llmStatus: LlmStatus | null;

  // World
  day: number;
  phase: WorldPhase;
  phaseCn: string;
  locations: LocationDef[];
  actors: Actor[];
  onlinePlayerIds: string[];
  speechBubbles: Record<string, { text: string; expiresAt: number }>;
  recentRipples: RippleLogItem[];
  tickerText: string;

  // Graph
  graphView: "player" | "god";
  edges: SocialEdge[];
  activePulses: RipplePulse[];
  selectedEdge: SocialEdge | null;

  // Chat
  rooms: Room[];
  activeRoomId: string | null;
  messagesByRoom: Record<string, ChatMessage[]>;
  unreadByRoom: Record<string, number>;

  // Inspector, Newspaper, Game & Modals
  rightTab: "graph" | "chat" | "inspector";
  inspectedNpcId: string;
  inspectorData: NpcInspectorData | null;
  newspaper: Newspaper | null;
  newspaperUnread: boolean;
  showNewspaperModal: boolean;
  showDebugModal: boolean;
  showGameModal: boolean;
  gameState: GameState | null;
  showRumorModal: boolean;
  rumorGame: RumorGameState | null;
  toasts: ToastNotice[];

  // Actions
  joinAsPlayer: (nickname: string, avatarKey: string, bioTags: string[]) => Promise<void>;
  refreshWorldAndGraph: () => Promise<void>;
  setGraphView: (view: "player" | "god") => Promise<void>;
  setSelectedEdge: (edge: SocialEdge | null) => void;
  setRightTab: (tab: "graph" | "chat" | "inspector") => void;
  moveMeToLocation: (locationId: string) => void;
  openDmWith: (targetId: string) => Promise<void>;
  selectRoom: (roomId: string) => Promise<void>;
  sendChatMessage: (content: string) => void;
  loadInspector: (npcId: string) => Promise<void>;
  openNewspaper: () => Promise<void>;
  closeNewspaper: () => void;
  setShowDebugModal: (v: boolean) => void;
  openOrStartGame: () => Promise<void>;
  setShowGameModal: (v: boolean) => void;
  setGameState: (g: GameState | null) => void;
  openRumorGame: () => void;
  setShowRumorModal: (v: boolean) => void;
  setRumorGame: (g: RumorGameState | null) => void;
  pushToast: (t: Omit<ToastNotice, "id">) => void;
  dismissToast: (id: string) => void;
  setLlmStatus: (s: LlmStatus) => void;
  handleWsEvent: (type: string, payload: Record<string, unknown>) => void;
}

export const useEchoStore = create<EchoStore>((set, get) => ({
  me: null,
  wsConnected: false,
  llmStatus: null,

  day: 1,
  phase: "morning",
  phaseCn: "白天",
  locations: [],
  actors: [],
  onlinePlayerIds: [],
  speechBubbles: {},
  recentRipples: [],
  tickerText: "欢迎搬进回声里！点街区建筑可散步，点居民即可搭话，右侧关系星图实时演化。",

  graphView: "god",
  edges: [],
  activePulses: [],
  selectedEdge: null,

  rooms: [],
  activeRoomId: null,
  messagesByRoom: {},
  unreadByRoom: {},

  rightTab: "graph",
  inspectedNpcId: "npc_azhe",
  inspectorData: null,
  newspaper: null,
  newspaperUnread: true,
  showNewspaperModal: false,
  showDebugModal: false,
  showGameModal: false,
  gameState: null,
  showRumorModal: false,
  rumorGame: null,
  toasts: [],

  pushToast: (t) => {
    const id = `${Date.now()}_${Math.random().toString(36).slice(2, 6)}`;
    set((s) => ({ toasts: [...s.toasts.slice(-3), { ...t, id }] }));
    window.setTimeout(() => {
      set((s) => ({ toasts: s.toasts.filter((x) => x.id !== id) }));
    }, 5500);
  },

  dismissToast: (id) => set((s) => ({ toasts: s.toasts.filter((x) => x.id !== id) })),

  setLlmStatus: (llmStatus) => set({ llmStatus }),

  joinAsPlayer: async (nickname, avatarKey, bioTags) => {
    const res = await api.joinWorld(nickname, avatarKey, bioTags);
    set({
      me: res.player,
      rooms: res.rooms,
      llmStatus: res.llm,
    });
    echoWs.connect(res.player.id, (type, payload) => get().handleWsEvent(type, payload));
    await get().refreshWorldAndGraph();

    // Preload Lin Yi welcome room
    if (res.rooms.length > 0) {
      const welcomeRoom = res.rooms[0];
      const msgRes = await api.getRoomMessages(welcomeRoom.id);
      set((s) => ({
        activeRoomId: welcomeRoom.id,
        messagesByRoom: { ...s.messagesByRoom, [welcomeRoom.id]: msgRes.messages },
        unreadByRoom: { ...s.unreadByRoom, [welcomeRoom.id]: 1 },
      }));
      get().pushToast({
        text: "林姨给你发来了欢迎私信！去消息抽屉看看她都爆料了什么。",
        tone: "amber",
        actionLabel: "去查看",
        onAction: () => {
          set({ rightTab: "chat", activeRoomId: welcomeRoom.id });
        },
      });
    }

    // Check if a game is already active
    const gRes = await api.getActiveGame(res.player.id);
    if (gRes.game) {
      set({ gameState: gRes.game });
    }
  },

  refreshWorldAndGraph: async () => {
    const { me, graphView } = get();
    const [w, g] = await Promise.all([
      api.getWorldState(),
      api.getGraph(graphView, me?.id),
    ]);
    const latestRipple = w.recent_ripples[0]?.headline_snippet;
    set((s) => ({
      day: w.day,
      phase: w.phase,
      phaseCn: w.phase_cn,
      locations: w.locations,
      actors: w.actors,
      onlinePlayerIds: w.online_player_ids,
      recentRipples: w.recent_ripples,
      llmStatus: w.llm,
      edges: g.edges,
      tickerText: latestRipple || s.tickerText,
    }));
  },

  setGraphView: async (view) => {
    set({ graphView: view });
    const g = await api.getGraph(view, get().me?.id);
    set({ edges: g.edges });
  },

  setSelectedEdge: (edge) => set({ selectedEdge: edge }),

  setRightTab: (tab) => {
    set({ rightTab: tab });
    if (tab === "inspector") {
      void get().loadInspector(get().inspectedNpcId);
    }
  },

  moveMeToLocation: (locationId) => {
    const { me, locations, actors } = get();
    if (!me) return;
    const loc = locations.find((l) => l.id === locationId);
    if (!loc) return;
    const countHere = actors.filter((a) => a.location === locationId && a.id !== me.id).length;
    const seat = loc.seats[countHere % loc.seats.length];
    // Optimistically update local position
    set((s) => ({
      actors: s.actors.map((a) =>
        a.id === me.id
          ? { ...a, location: locationId, grid_x: seat.x, grid_y: seat.y, current_activity: `在${loc.name}闲逛` }
          : a
      ),
      me: s.me ? { ...s.me, location: locationId, grid_x: seat.x, grid_y: seat.y } : null,
    }));
    echoWs.send("player:move", { location: locationId, grid_x: seat.x, grid_y: seat.y });
  },

  openDmWith: async (targetId) => {
    const { me } = get();
    if (!me || targetId === me.id) return;
    const res = await api.openDm(me.id, targetId);
    const roomsRes = await api.getRooms(me.id);
    set((s) => ({
      rooms: roomsRes.rooms,
      activeRoomId: res.room.id,
      rightTab: "chat",
      messagesByRoom: { ...s.messagesByRoom, [res.room.id]: res.messages },
      unreadByRoom: { ...s.unreadByRoom, [res.room.id]: 0 },
    }));
  },

  selectRoom: async (roomId) => {
    const res = await api.getRoomMessages(roomId);
    set((s) => ({
      activeRoomId: roomId,
      messagesByRoom: { ...s.messagesByRoom, [roomId]: res.messages },
      unreadByRoom: { ...s.unreadByRoom, [roomId]: 0 },
    }));
  },

  sendChatMessage: (content) => {
    const { activeRoomId, me } = get();
    if (!activeRoomId || !me || !content.trim()) return;
    echoWs.send("chat:send", { room_id: activeRoomId, content: content.trim() });
  },

  loadInspector: async (npcId) => {
    set({ inspectedNpcId: npcId });
    try {
      const data = await api.getNpcInspector(npcId);
      set({ inspectorData: data });
    } catch {
      // ignore
    }
  },

  openNewspaper: async () => {
    try {
      const paper = await api.getLatestNewspaper();
      set({ newspaper: paper, showNewspaperModal: true, newspaperUnread: false });
    } catch {
      get().pushToast({ text: "暂无早报内容", tone: "rose" });
    }
  },

  closeNewspaper: () => set({ showNewspaperModal: false }),

  setShowDebugModal: (v) => set({ showDebugModal: v }),

  openOrStartGame: async () => {
    const { me, gameState } = get();
    if (!me) return;
    if (gameState && gameState.stage !== "SETTLEMENT") {
      set({ showGameModal: true });
      return;
    }
    const existing = await api.getActiveGame(me.id);
    if (existing.game) {
      set({ gameState: existing.game, showGameModal: true });
      return;
    }
    const created = await api.createGame(me.id);
    set({ gameState: created.game, showGameModal: true });
    get().moveMeToLocation("tavern");
  },

  setShowGameModal: (v) => set({ showGameModal: v }),
  setGameState: (g) => set({ gameState: g }),
  openRumorGame: () => {
    const { me } = get();
    set({ showRumorModal: true });
    if (me) {
      get().moveMeToLocation("tavern");
      void api.getActiveRumorGame(me.id).then((res) => {
        if (res.rumor_game) set({ rumorGame: res.rumor_game });
      });
    }
  },
  setShowRumorModal: (v) => set({ showRumorModal: v }),
  setRumorGame: (g) => set({ rumorGame: g }),

  handleWsEvent: (type, payload) => {
    const state = get();
    switch (type) {
      case "ws:connected":
        set({ wsConnected: true });
        break;
      case "ws:disconnected":
        set({ wsConnected: false });
        break;

      case "world:presence": {
        const ids = (payload.online_player_ids as string[]) ?? [];
        set((s) => ({
          onlinePlayerIds: ids,
          actors: s.actors.map((a) => (a.type === "human" ? { ...a, is_online: ids.includes(a.id) } : a)),
        }));
        break;
      }

      case "world:actor_joined": {
        const actor = payload.actor as Actor;
        if (actor) {
          void get().refreshWorldAndGraph();
          get().pushToast({ text: `新住户【${actor.name}】搬进了回声里！`, tone: "sky" });
        }
        break;
      }

      case "world:actor_moved": {
        const actorId = payload.actor_id as string;
        const bubble = payload.bubble_text as string | undefined;
        set((s) => {
          const nextBubbles = { ...s.speechBubbles };
          if (bubble) {
            nextBubbles[actorId] = { text: bubble, expiresAt: Date.now() + 5200 };
          }
          return {
            speechBubbles: nextBubbles,
            actors: s.actors.map((a) =>
              a.id === actorId
                ? {
                    ...a,
                    location: (payload.location as string) ?? a.location,
                    grid_x: typeof payload.grid_x === "number" ? payload.grid_x : a.grid_x,
                    grid_y: typeof payload.grid_y === "number" ? payload.grid_y : a.grid_y,
                    mood: (payload.mood as string) ?? a.mood,
                    mood_score: typeof payload.mood_score === "number" ? payload.mood_score : a.mood_score,
                    current_activity: (payload.activity as string) ?? a.current_activity,
                  }
                : a
            ),
          };
        });
        break;
      }

      case "world:phase_changed": {
        const banner = (payload.banner_text as string) || "时段已推进";
        set({
          day: payload.day as number,
          phase: payload.phase as WorldPhase,
          phaseCn: (payload.phase_cn as string) || "",
          tickerText: banner,
        });
        get().pushToast({ text: banner, tone: "amber" });
        break;
      }

      case "chat:chunk": {
        const roomId = payload.room_id as string;
        const msgId = payload.message_id as string;
        const delta = (payload.delta_text as string) ?? "";
        const done = Boolean(payload.done);
        set((s) => {
          const list = [...(s.messagesByRoom[roomId] ?? [])];
          const idx = list.findIndex((m) => m.id === msgId);
          if (idx === -1 && !done) {
            list.push({
              id: msgId,
              room_id: roomId,
              sender_id: payload.sender_id as string,
              sender_name: payload.sender_name as string,
              content: delta,
              kind: "text",
              created_at: new Date().toISOString(),
              streaming: true,
            });
          } else if (idx !== -1) {
            list[idx] = {
              ...list[idx],
              content: list[idx].content + delta,
              streaming: !done,
            };
          }
          return { messagesByRoom: { ...s.messagesByRoom, [roomId]: list } };
        });
        break;
      }

      case "chat:message": {
        const msg = payload as unknown as ChatMessage;
        set((s) => {
          const list = [...(s.messagesByRoom[msg.room_id] ?? [])];
          const idx = list.findIndex((m) => m.id === msg.id);
          if (idx !== -1) {
            list[idx] = { ...msg, streaming: false };
          } else {
            list.push({ ...msg, streaming: false });
          }
          const isViewing = s.rightTab === "chat" && s.activeRoomId === msg.room_id;
          const unread = isViewing ? 0 : (s.unreadByRoom[msg.room_id] ?? 0) + 1;
          const updatedRooms = s.rooms.map((r) =>
            r.id === msg.room_id ? { ...r, last_message: msg.content.slice(0, 40) } : r
          );
          return {
            rooms: updatedRooms,
            messagesByRoom: { ...s.messagesByRoom, [msg.room_id]: list },
            unreadByRoom: { ...s.unreadByRoom, [msg.room_id]: unread },
          };
        });
        break;
      }

      case "room:created": {
        const room = payload.room as Room;
        const hostName = (payload.host_name as string) || "AI 局主";
        if (room) {
          set((s) => ({
            rooms: [room, ...s.rooms.filter((r) => r.id !== room.id)],
            unreadByRoom: { ...s.unreadByRoom, [room.id]: 1 },
            tickerText: `✨ ${hostName}主动拉起了破冰群「${room.title}」：${room.context_reason ?? ""}`,
          }));
          get().pushToast({
            text: `🎉 ${hostName}拉你进了破冰小群「${room.title}」！`,
            tone: "emerald",
            actionLabel: "进群打招呼",
            onAction: () => {
              void get().selectRoom(room.id);
              set({ rightTab: "chat" });
            },
          });
        }
        break;
      }

      case "graph:delta": {
        const deltas = (payload.deltas as EdgeDelta[]) ?? [];
        if (deltas.length === 0) break;
        set((s) => {
          const nextEdges = [...s.edges];
          for (const d of deltas) {
            const idx = nextEdges.findIndex((e) => e.source === d.source && e.target === d.target);
            const updated: SocialEdge = {
              source: d.source,
              target: d.target,
              affinity: d.affinity,
              trust: d.trust,
              tension: d.tension,
              leverage_tags: d.leverage_tags ?? [],
              relation_tag: d.new_tag || d.relation_tag,
            };
            if (idx !== -1) nextEdges[idx] = updated;
            else nextEdges.push(updated);
          }
          const first = deltas[0];
          const srcName = s.actors.find((a) => a.id === first.source)?.name ?? first.source;
          const dstName = s.actors.find((a) => a.id === first.target)?.name ?? first.target;
          const summary =
            first.reason ||
            `${srcName} → ${dstName} 信任${first.d_trust >= 0 ? "+" : ""}${first.d_trust}，张力${
              first.d_tension >= 0 ? "+" : ""
            }${first.d_tension}`;
          return {
            edges: nextEdges,
            tickerText: `🕸 关系变动：${summary}`,
          };
        });
        if (state.rightTab === "inspector") {
          void get().loadInspector(state.inspectedNpcId);
        }
        break;
      }

      case "ripple:pulse": {
        const pulse: RipplePulse = {
          id: `p_${Date.now()}_${Math.random().toString(36).slice(2, 5)}`,
          from_id: payload.from_id as string,
          to_id: payload.to_id as string,
          fact_summary: (payload.fact_summary as string) || "八卦正在传播……",
          sentiment: ((payload.sentiment as string) || "drama") as RipplePulse["sentiment"],
          ts: Date.now(),
        };
        set((s) => ({
          activePulses: [...s.activePulses, pulse],
          tickerText: `⚡ 社交涟漪：${pulse.fact_summary}`,
        }));
        window.setTimeout(() => {
          set((s) => ({ activePulses: s.activePulses.filter((p) => p.id !== pulse.id) }));
        }, 4200);
        break;
      }

      case "newspaper:published": {
        const paper = payload as unknown as Newspaper;
        set({ newspaper: paper, newspaperUnread: true, tickerText: `📰 今日头条：${paper.headline}` });
        get().pushToast({
          text: `📰 第 ${paper.day} 期《回声早报》出刊：${paper.headline}`,
          tone: "amber",
          actionLabel: "读报",
          onAction: () => set({ showNewspaperModal: true, newspaperUnread: false }),
        });
        break;
      }

      case "game:state_sync": {
        const g = payload as unknown as GameState;
        set({ gameState: g });
        break;
      }

      case "rumor:state_sync": {
        const rg = payload as unknown as RumorGameState;
        set({ rumorGame: rg });
        break;
      }

      case "game:aftermath": {
        const summary = (payload.mvp_summary as string) || "牌局结束，关系网已更新！";
        set({ tickerText: `🎲 ${summary}` });
        get().pushToast({ text: summary, tone: "emerald" });
        void get().refreshWorldAndGraph();
        break;
      }

      case "world:reset": {
        get().pushToast({ text: "世界已重置为 Day 1 初始状态，请重新入驻！", tone: "rose" });
        echoWs.disconnect();
        set({
          me: null,
          rooms: [],
          activeRoomId: null,
          messagesByRoom: {},
          gameState: null,
          showGameModal: false,
          showDebugModal: false,
        });
        break;
      }
    }
  },
}));
