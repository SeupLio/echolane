import { useEffect } from "react";
import { BookOpen, Brain, Lock, ShieldAlert, RefreshCw } from "lucide-react";
import { useEchoStore } from "../../stores/useEchoStore";
import { MOOD_META } from "../../utils/avatars";
import { PixelAvatar } from "../common/PixelAvatar";

const NPC_IDS = ["npc_azhe", "npc_linyi", "npc_xiaoman", "npc_laozhou"];

export function InspectorPanel() {
  const { actors, graphView, inspectedNpcId, inspectorData, loadInspector } = useEchoStore();

  useEffect(() => {
    void loadInspector(inspectedNpcId);
  }, [inspectedNpcId, loadInspector]);

  const npcs = NPC_IDS.map((id) => actors.find((a) => a.id === id)).filter(Boolean);

  return (
    <div className="flex h-full flex-col bg-[#0d111c]">
      {/* NPC Selector Bar */}
      <div className="flex items-center justify-between border-b border-slate-800 bg-[#121624] px-3 py-2">
        <div className="flex items-center gap-1.5">
          {npcs.map((n) => {
            if (!n) return null;
            const active = n.id === inspectedNpcId;
            return (
              <button
                key={n.id}
                onClick={() => void loadInspector(n.id)}
                className={`flex items-center gap-1.5 rounded-lg border px-2 py-1 text-xs transition cursor-pointer ${
                  active
                    ? "border-amber-400 bg-amber-400/20 text-amber-100"
                    : "border-slate-700/80 bg-[#181e30] text-slate-300 hover:border-slate-500"
                }`}
              >
                <PixelAvatar avatarKey={n.avatar_key} size={22} />
                <span>{n.name}</span>
              </button>
            );
          })}
        </div>

        <button
          onClick={() => void loadInspector(inspectedNpcId)}
          title="刷新检视数据"
          className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-800 hover:text-amber-200 cursor-pointer"
        >
          <RefreshCw className="h-3.5 w-3.5" />
        </button>
      </div>

      {/* Body */}
      <div className="flex-1 min-h-0 overflow-y-auto p-3.5 space-y-3.5 text-xs">
        {!inspectorData ? (
          <p className="text-slate-400">正在加载居民档案…</p>
        ) : (
          <>
            {/* Profile Summary */}
            <div className="rounded-xl border border-slate-800 bg-[#151b2b] p-3 space-y-1.5">
              <div className="flex items-center justify-between">
                <div className="font-semibold text-sm text-amber-100">
                  {inspectorData.actor.name}{" "}
                  <span className="text-[11px] font-normal text-slate-400">
                    · {String(inspectorData.persona?.role ?? "")}
                  </span>
                </div>
                <span className={MOOD_META[inspectorData.actor.mood]?.color ?? "text-slate-300"}>
                  {MOOD_META[inspectorData.actor.mood]?.icon}{" "}
                  {MOOD_META[inspectorData.actor.mood]?.label} ({inspectorData.actor.mood_score})
                </span>
              </div>
              <p className="text-slate-300 leading-relaxed">
                {String(inspectorData.persona?.persona_summary ?? "")}
              </p>
              {graphView === "god" ? (
                <div className="mt-2 space-y-1 rounded-lg border border-rose-400/25 bg-rose-500/10 p-2 text-[11px]">
                  <div className="flex items-center gap-1 font-semibold text-rose-300">
                    <Lock className="h-3 w-3" /> 核心隐藏秘密（仅上帝视角可见）
                  </div>
                  <p className="text-rose-100/90">{String(inspectorData.persona?.own_secret ?? "无")}</p>
                  <p className="text-slate-400">性格缺陷：{String(inspectorData.persona?.flaw ?? "")}</p>
                </div>
              ) : (
                <div className="mt-1 rounded-lg border border-slate-700/80 bg-[#0f1420] p-2 text-[11px] text-slate-400">
                  🔒 当前为「玩家迷雾视角」，切换顶栏【上帝视角】可偷看 NPC 私密日记与认知隔离秘密账本。
                </div>
              )}
            </div>

            {/* Epistemic Knowledge Ledger */}
            {graphView === "god" && (
              <>
                <section className="space-y-2">
                  <h3 className="flex items-center gap-1.5 text-xs font-semibold text-amber-200">
                    <ShieldAlert className="h-3.5 w-3.5 text-amber-400" />
                    认知隔离账本（TA 脑中已知的 {inspectorData.known_facts.length} 条事实/谣言）
                  </h3>
                  <div className="space-y-1.5">
                    {inspectorData.known_facts.map((f) => (
                      <div
                        key={f.fact_id}
                        className="rounded-xl border border-slate-800 bg-[#141927] p-2.5 space-y-1"
                      >
                        <div className="flex items-center justify-between text-[10px]">
                          <span className="text-slate-400">
                            来源：<strong className="text-slate-200">{f.heard_from}</strong> · 传播跳数：
                            {f.hop_count}
                          </span>
                          <span
                            className={`rounded px-1.5 py-0.5 ${
                              f.is_distorted
                                ? "bg-orange-500/20 text-orange-300"
                                : f.sensitivity === "secret"
                                ? "bg-rose-500/20 text-rose-300"
                                : "bg-slate-700/80 text-slate-300"
                            }`}
                          >
                            {f.is_distorted ? "已添油加醋失真" : f.sensitivity}
                          </span>
                        </div>
                        <p className="text-slate-100 leading-relaxed">{f.perceived_text}</p>
                        {f.is_distorted && (
                          <p className="text-[10px] text-slate-500">原事实：{f.original_content}</p>
                        )}
                      </div>
                    ))}
                  </div>
                </section>

                {/* Private Diaries */}
                <section className="space-y-2">
                  <h3 className="flex items-center gap-1.5 text-xs font-semibold text-violet-200">
                    <BookOpen className="h-3.5 w-3.5 text-violet-400" />
                    私密日记本
                  </h3>
                  <div className="space-y-1.5">
                    {inspectorData.diaries.map((d) => (
                      <div
                        key={d.id}
                        className="rounded-xl border border-violet-400/20 bg-violet-500/10 p-2.5 text-violet-100/90 leading-relaxed"
                      >
                        <div className="text-[10px] text-violet-300/80 mb-0.5">
                          第 {d.day} 天 · {d.phase}
                        </div>
                        {d.summary}
                      </div>
                    ))}
                  </div>
                </section>

                {/* Episodic Memories */}
                <section className="space-y-2">
                  <h3 className="flex items-center gap-1.5 text-xs font-semibold text-sky-200">
                    <Brain className="h-3.5 w-3.5 text-sky-400" />
                    近期情节记忆
                  </h3>
                  {inspectorData.memories.length === 0 ? (
                    <p className="text-slate-500">暂无新增情节记忆，快去和 TA 互动吧！</p>
                  ) : (
                    <div className="space-y-1.5">
                      {inspectorData.memories.map((m) => (
                        <div
                          key={m.id}
                          className="rounded-xl border border-slate-800 bg-[#141927] p-2.5 text-slate-200"
                        >
                          <span className="text-[10px] text-sky-300 mr-1.5">
                            [第{m.day}天 · 重要度{m.importance}]
                          </span>
                          {m.summary}
                        </div>
                      ))}
                    </div>
                  )}
                </section>
              </>
            )}
          </>
        )}
      </div>
    </div>
  );
}
