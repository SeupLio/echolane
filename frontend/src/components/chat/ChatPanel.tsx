import { useEffect, useRef, useState } from "react";
import { Send, Sparkles, Users } from "lucide-react";
import { useEchoStore } from "../../stores/useEchoStore";
import { getAvatarStyle, NPC_QUICK_PROMPTS } from "../../utils/avatars";

export function ChatPanel() {
  const {
    me,
    actors,
    rooms,
    activeRoomId,
    messagesByRoom,
    unreadByRoom,
    selectRoom,
    openDmWith,
    sendChatMessage,
  } = useEchoStore();

  const [input, setInput] = useState("");
  const endRef = useRef<HTMLDivElement | null>(null);

  const activeRoom = rooms.find((r) => r.id === activeRoomId) ?? null;
  const messages = activeRoomId ? messagesByRoom[activeRoomId] ?? [] : [];

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages.length, messages[messages.length - 1]?.content]);

  // Identify target NPC in current room for quick starter chips
  const roomNpc = activeRoom
    ? actors.find((a) => a.type === "npc" && activeRoom.member_ids.includes(a.id))
    : null;
  const quickPrompts = roomNpc ? NPC_QUICK_PROMPTS[roomNpc.id] ?? [] : [];

  const handleSend = (text?: string) => {
    const msg = (text ?? input).trim();
    if (!msg) return;
    sendChatMessage(msg);
    if (!text) setInput("");
  };

  const otherActors = actors.filter((a) => a.id !== me?.id);

  return (
    <div className="flex h-full flex-col">
      {/* Quick Contact Bar (NPCs & other online Humans) */}
      <div className="flex items-center gap-1.5 overflow-x-auto border-b border-slate-800 bg-[#121624] px-3 py-2">
        <span className="shrink-0 text-[11px] text-slate-400">找谁聊：</span>
        {otherActors.map((a) => {
          const st = getAvatarStyle(a.avatar_key);
          const isActive =
            activeRoom?.type === "dm" && activeRoom.member_ids.includes(a.id);
          return (
            <button
              key={a.id}
              onClick={() => void openDmWith(a.id)}
              className={`shrink-0 flex items-center gap-1 rounded-full border px-2.5 py-1 text-xs transition cursor-pointer ${
                isActive
                  ? "border-amber-400 bg-amber-400/20 text-amber-100"
                  : "border-slate-700/80 bg-[#181e30] text-slate-300 hover:border-amber-300/40"
              }`}
            >
              <span>{st.emoji}</span>
              <span>{a.name}</span>
              {a.type === "human" && (
                <span className="rounded bg-emerald-500/20 px-1 text-[9px] text-emerald-300">真人</span>
              )}
            </button>
          );
        })}
      </div>

      {/* Room Switcher Pills (including AI Icebreaker Groups!) */}
      {rooms.length > 0 && (
        <div className="flex items-center gap-1.5 overflow-x-auto border-b border-slate-800/80 px-3 py-1.5 bg-[#0f1420]">
          {rooms.map((r) => {
            const active = r.id === activeRoomId;
            const unread = unreadByRoom[r.id] ?? 0;
            const isAiGroup = r.type === "ai_group";
            return (
              <button
                key={r.id}
                onClick={() => void selectRoom(r.id)}
                className={`relative shrink-0 flex items-center gap-1 rounded-lg px-2.5 py-1 text-[11px] transition cursor-pointer border ${
                  active
                    ? isAiGroup
                      ? "border-emerald-400 bg-emerald-500/20 text-emerald-100"
                      : "border-amber-400/70 bg-amber-400/15 text-amber-100"
                    : "border-slate-800 bg-[#151a28] text-slate-400 hover:text-slate-200"
                }`}
              >
                {isAiGroup && <Users className="h-3 w-3 text-emerald-400" />}
                <span className="max-w-[120px] truncate">{r.title}</span>
                {unread > 0 && (
                  <span className="ml-0.5 rounded-full bg-rose-500 px-1.5 text-[9px] font-bold text-white">
                    {unread}
                  </span>
                )}
              </button>
            );
          })}
        </div>
      )}

      {/* AI Matchmaker Group Banner */}
      {activeRoom?.type === "ai_group" && (
        <div className="flex items-center gap-2 border-b border-emerald-500/25 bg-emerald-500/10 px-3.5 py-1.5 text-[11px] text-emerald-200">
          <Sparkles className="h-3.5 w-3.5 shrink-0 text-emerald-400" />
          <span>AI 局主撮合破冰群 · 理由：{activeRoom.context_reason || "兴趣同频，欢迎开局"}</span>
        </div>
      )}

      {/* Messages Feed */}
      <div className="flex-1 min-h-0 overflow-y-auto px-3.5 py-3 space-y-3 bg-[#0d111c]">
        {!activeRoom ? (
          <div className="flex h-full flex-col items-center justify-center text-center text-xs text-slate-400 gap-2">
            <span className="text-3xl">💬</span>
            <p>点击上方任意街坊，或直接点左侧街区地图里的小人即可开聊！</p>
          </div>
        ) : (
          messages.map((m) => {
            const isMe = m.sender_id === me?.id;
            const senderActor = actors.find((a) => a.id === m.sender_id);
            const st = getAvatarStyle(senderActor?.avatar_key ?? "azhe");
            return (
              <div key={m.id} className={`flex gap-2 ${isMe ? "flex-row-reverse" : "flex-row"}`}>
                <div
                  className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-full text-sm border border-white/15"
                  style={{ backgroundColor: st.bg }}
                >
                  {st.emoji}
                </div>
                <div className={`max-w-[78%] flex flex-col ${isMe ? "items-end" : "items-start"}`}>
                  <span className="text-[10px] text-slate-400 mb-0.5 px-1">
                    {m.sender_name}
                    {m.kind === "icebreaker" && (
                      <span className="ml-1.5 rounded bg-amber-400/15 px-1 text-amber-300">主动搭话</span>
                    )}
                  </span>
                  <div
                    className={`rounded-2xl px-3.5 py-2 text-xs leading-relaxed ${
                      isMe
                        ? "rounded-tr-sm bg-gradient-to-br from-amber-500 to-orange-500 text-slate-950 font-medium"
                        : "rounded-tl-sm border border-slate-700/80 bg-[#192033] text-slate-100"
                    }`}
                  >
                    {m.content}
                    {m.streaming && <span className="ml-1 inline-block h-3 w-1.5 bg-amber-300 animate-pulse" />}
                  </div>
                </div>
              </div>
            );
          })
        )}
        <div ref={endRef} />
      </div>

      {/* Quick Topic Chips */}
      {activeRoom && quickPrompts.length > 0 && (
        <div className="flex items-center gap-1.5 overflow-x-auto border-t border-slate-800/80 bg-[#121624] px-3 py-1.5">
          <span className="shrink-0 text-[10px] text-amber-300/70">试试问：</span>
          {quickPrompts.map((q) => (
            <button
              key={q}
              onClick={() => handleSend(q)}
              className="shrink-0 rounded-full border border-amber-300/20 bg-amber-400/10 px-2.5 py-0.5 text-[11px] text-amber-100 hover:bg-amber-400/20 transition cursor-pointer"
            >
              {q}
            </button>
          ))}
        </div>
      )}

      {/* Message Composer */}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          handleSend();
        }}
        className="flex items-center gap-2 border-t border-slate-800 bg-[#141927] px-3 py-2.5"
      >
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          disabled={!activeRoom}
          placeholder={
            activeRoom ? `给 ${activeRoom.title} 发消息（回车发送）…` : "请先选择一位街坊开聊"
          }
          className="flex-1 rounded-xl border border-slate-700 bg-[#0d111c] px-3 py-2 text-xs text-slate-100 outline-none focus:border-amber-400/70 disabled:opacity-40"
        />
        <button
          type="submit"
          disabled={!activeRoom || !input.trim()}
          className="flex items-center gap-1 rounded-xl bg-amber-500 px-3.5 py-2 text-xs font-semibold text-slate-950 hover:bg-amber-400 disabled:opacity-40 transition cursor-pointer"
        >
          <Send className="h-3.5 w-3.5" />
          发送
        </button>
      </form>
    </div>
  );
}
