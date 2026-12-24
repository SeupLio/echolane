import { Newspaper, Dices, Megaphone, Eye, EyeOff, SlidersHorizontal, Sun, Sunset, Moon, Wifi, WifiOff } from "lucide-react";
import { useEchoStore } from "../../stores/useEchoStore";
import { PixelAvatar } from "../common/PixelAvatar";

export function TopBar() {
  const {
    me,
    wsConnected,
    day,
    phase,
    phaseCn,
    actors,
    graphView,
    setGraphView,
    newspaperUnread,
    openNewspaper,
    openOrStartGame,
    openRumorGame,
    setShowDebugModal,
    gameState,
    llmStatus,
  } = useEchoStore();

  const onlineHumans = actors.filter((a) => a.type === "human" && a.is_online);
  const PhaseIcon = phase === "morning" ? Sun : phase === "evening" ? Sunset : Moon;
  const phaseColor =
    phase === "morning"
      ? "bg-amber-400/15 text-amber-200 border-amber-300/30"
      : phase === "evening"
      ? "bg-orange-500/20 text-orange-200 border-orange-400/35"
      : "bg-indigo-500/20 text-indigo-200 border-indigo-400/35";

  return (
    <header className="flex h-14 shrink-0 items-center justify-between border-b border-amber-200/10 bg-[#151a28]/95 px-4 backdrop-blur">
      {/* Left: Logo + World Clock + Online Humans */}
      <div className="flex items-center gap-3">
        <div className="flex items-center gap-2">
          <span className="text-xl">🏮</span>
          <div>
            <div className="text-sm font-bold tracking-wide text-amber-100 leading-tight">回声里 · EchoLane</div>
            <div className="flex items-center gap-1.5 text-[10px] text-slate-400">
              {wsConnected ? (
                <span className="flex items-center gap-1 text-emerald-400">
                  <Wifi className="h-3 w-3" /> 实时联机
                </span>
              ) : (
                <span className="flex items-center gap-1 text-rose-400">
                  <WifiOff className="h-3 w-3" /> 重连中
                </span>
              )}
              <span>·</span>
              <span className={llmStatus?.is_live_active ? "text-sky-300" : "text-amber-300/80"}>
                {llmStatus?.is_live_active ? `Live (${llmStatus.smart_model})` : "Mock 演练引擎"}
              </span>
            </div>
          </div>
        </div>

        <div className={`flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-medium ${phaseColor}`}>
          <PhaseIcon className="h-3.5 w-3.5" />
          <span>
            第 {day} 天 · {phaseCn}
          </span>
        </div>

        <div className="hidden md:flex items-center gap-1.5 rounded-full border border-slate-700/80 bg-[#0f1420] px-2.5 py-1 text-xs text-slate-300">
          <span className="text-[11px] text-slate-400">在线住户:</span>
          {onlineHumans.map((h) => (
              <span
                key={h.id}
                title={h.name}
                className={`inline-flex items-center gap-1 rounded-full pl-0.5 pr-2 py-0.5 text-[11px] ${
                  h.id === me?.id ? "bg-amber-400/20 text-amber-100" : "bg-slate-800 text-slate-200"
                }`}
              >
                <PixelAvatar avatarKey={h.avatar_key} size={18} className="rounded-full" />
                <span>{h.name}</span>
              </span>
            ))}
        </div>
      </div>

      {/* Right: Key Actions */}
      <div className="flex items-center gap-2">
        <button
          onClick={() => void openNewspaper()}
          className="relative flex items-center gap-1.5 rounded-xl border border-amber-300/25 bg-amber-400/10 px-3 py-1.5 text-xs font-medium text-amber-100 hover:bg-amber-400/20 transition cursor-pointer"
        >
          <Newspaper className="h-3.5 w-3.5" />
          <span>回声早报</span>
          {newspaperUnread && (
            <span className="absolute -right-1 -top-1 flex h-2.5 w-2.5 rounded-full bg-rose-500 ring-2 ring-[#151a28]" />
          )}
        </button>

        <button
          onClick={() => void openOrStartGame()}
          className={`flex items-center gap-1.5 rounded-xl border px-3 py-1.5 text-xs font-semibold transition cursor-pointer ${
            phase === "night" || (gameState && gameState.stage !== "SETTLEMENT")
              ? "border-amber-400 bg-gradient-to-r from-amber-500 to-orange-500 text-slate-950 animate-pulse-soft shadow-md shadow-amber-500/25"
              : "border-orange-400/35 bg-orange-500/15 text-orange-100 hover:bg-orange-500/25"
          }`}
        >
          <Dices className="h-3.5 w-3.5" />
          <span>{gameState && gameState.stage !== "SETTLEMENT" ? "返回牌局" : "谁在说谎"}</span>
        </button>

        <button
          onClick={() => openRumorGame()}
          className="flex items-center gap-1.5 rounded-xl border border-amber-400/35 bg-amber-500/15 px-3 py-1.5 text-xs font-semibold text-amber-100 hover:bg-amber-500/25 transition cursor-pointer"
        >
          <Megaphone className="h-3.5 w-3.5" />
          <span className="hidden sm:inline">偏见传话筒</span>
        </button>

        <button
          onClick={() => void setGraphView(graphView === "god" ? "player" : "god")}
          title="切换玩家迷雾视角 / 上帝全知视角"
          className={`flex items-center gap-1.5 rounded-xl border px-3 py-1.5 text-xs font-medium transition cursor-pointer ${
            graphView === "god"
              ? "border-violet-400/45 bg-violet-500/20 text-violet-100"
              : "border-slate-700 bg-slate-800/80 text-slate-300 hover:border-slate-500"
          }`}
        >
          {graphView === "god" ? <Eye className="h-3.5 w-3.5" /> : <EyeOff className="h-3.5 w-3.5" />}
          <span className="hidden sm:inline">{graphView === "god" ? "上帝视角" : "迷雾视角"}</span>
        </button>

        <button
          onClick={() => setShowDebugModal(true)}
          className="flex items-center gap-1.5 rounded-xl border border-slate-700 bg-slate-800/80 px-3 py-1.5 text-xs font-medium text-slate-200 hover:border-amber-400/50 hover:text-amber-100 transition cursor-pointer"
        >
          <SlidersHorizontal className="h-3.5 w-3.5" />
          <span className="hidden sm:inline">演示 & 模型</span>
        </button>
      </div>
    </header>
  );
}
