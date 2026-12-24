import { Network, MessageSquare, BookOpen, Radio } from "lucide-react";
import { useEchoStore } from "./stores/useEchoStore";
import { JoinModal } from "./components/auth/JoinModal";
import { TopBar } from "./components/layout/TopBar";
import { TownCanvas } from "./components/town/TownCanvas";
import { RelationGraph } from "./components/graph/RelationGraph";
import { ChatPanel } from "./components/chat/ChatPanel";
import { InspectorPanel } from "./components/inspector/InspectorPanel";
import { TavernGameModal } from "./components/game/TavernGameModal";
import { RumorChainModal } from "./components/game/RumorChainModal";
import { NewspaperModal } from "./components/modals/NewspaperModal";
import { DebugModal } from "./components/modals/DebugModal";

export function App() {
  const {
    me,
    rightTab,
    setRightTab,
    unreadByRoom,
    tickerText,
    toasts,
    dismissToast,
  } = useEchoStore();

  const totalUnread = Object.values(unreadByRoom).reduce((acc, v) => acc + v, 0);

  return (
    <div className="flex h-screen w-screen flex-col bg-[#121622] text-[#F5EFE6] overflow-hidden">
      {!me && <JoinModal />}

      <TopBar />

      {/* Main Two-Column Workbench */}
      <main className="flex flex-1 min-h-0 flex-col lg:flex-row">
        {/* Left Stage (60%): 2D Living Micro-Town */}
        <section className="flex flex-1 lg:flex-[1.35] min-h-0 flex-col border-b lg:border-b-0 lg:border-r border-amber-200/10">
          <TownCanvas />
        </section>

        {/* Right Workbench (40%): Star Map / Chat / Inspector */}
        <aside className="flex h-[46vh] lg:h-auto lg:w-[440px] xl:w-[490px] shrink-0 flex-col bg-[#121624]">
          {/* Right Tabs */}
          <div className="grid grid-cols-3 border-b border-slate-800 bg-[#151a28]">
            <button
              onClick={() => setRightTab("graph")}
              className={`flex items-center justify-center gap-1.5 py-2.5 text-xs font-semibold transition cursor-pointer border-b-2 ${
                rightTab === "graph"
                  ? "border-amber-400 text-amber-200 bg-amber-400/5"
                  : "border-transparent text-slate-400 hover:text-slate-200"
              }`}
            >
              <Network className="h-3.5 w-3.5" /> 关系星图
            </button>
            <button
              onClick={() => setRightTab("chat")}
              className={`relative flex items-center justify-center gap-1.5 py-2.5 text-xs font-semibold transition cursor-pointer border-b-2 ${
                rightTab === "chat"
                  ? "border-amber-400 text-amber-200 bg-amber-400/5"
                  : "border-transparent text-slate-400 hover:text-slate-200"
              }`}
            >
              <MessageSquare className="h-3.5 w-3.5" /> 消息 & 群聊
              {totalUnread > 0 && (
                <span className="rounded-full bg-rose-500 px-1.5 text-[10px] font-bold text-white">
                  {totalUnread}
                </span>
              )}
            </button>
            <button
              onClick={() => setRightTab("inspector")}
              className={`flex items-center justify-center gap-1.5 py-2.5 text-xs font-semibold transition cursor-pointer border-b-2 ${
                rightTab === "inspector"
                  ? "border-amber-400 text-amber-200 bg-amber-400/5"
                  : "border-transparent text-slate-400 hover:text-slate-200"
              }`}
            >
              <BookOpen className="h-3.5 w-3.5" /> 日记 & 秘密
            </button>
          </div>

          <div className="flex-1 min-h-0 overflow-hidden">
            {rightTab === "graph" && <RelationGraph />}
            {rightTab === "chat" && <ChatPanel />}
            {rightTab === "inspector" && <InspectorPanel />}
          </div>
        </aside>
      </main>

      {/* Bottom Live Social Ripple Ticker */}
      <footer className="flex h-8 shrink-0 items-center gap-2 border-t border-amber-200/10 bg-[#0e121d] px-4 text-[11px] text-amber-100/90">
        <Radio className="h-3.5 w-3.5 shrink-0 text-amber-400 animate-pulse" />
        <span className="truncate">{tickerText}</span>
      </footer>

      {/* Floating Toasts */}
      <div className="pointer-events-none fixed bottom-11 right-4 z-40 flex flex-col gap-2 max-w-sm">
        {toasts.map((t) => (
          <div
            key={t.id}
            className="pointer-events-auto flex items-center justify-between gap-3 rounded-xl border border-amber-300/30 bg-[#181f32]/95 px-3.5 py-2.5 text-xs text-amber-50 shadow-xl backdrop-blur"
          >
            <span className="leading-snug">{t.text}</span>
            <div className="flex items-center gap-1.5 shrink-0">
              {t.actionLabel && t.onAction && (
                <button
                  onClick={() => {
                    t.onAction?.();
                    dismissToast(t.id);
                  }}
                  className="rounded-lg bg-amber-400 px-2 py-1 text-[11px] font-bold text-slate-950 hover:bg-amber-300 cursor-pointer"
                >
                  {t.actionLabel}
                </button>
              )}
              <button
                onClick={() => dismissToast(t.id)}
                className="text-slate-400 hover:text-white text-xs px-1 cursor-pointer"
              >
                ✕
              </button>
            </div>
          </div>
        ))}
      </div>

      {/* Immersive Modals */}
      <TavernGameModal />
      <RumorChainModal />
      <NewspaperModal />
      <DebugModal />
    </div>
  );
}

export default App;
