import { useState } from "react";
import { X, FastForward, Zap, Users, RotateCcw, Plug } from "lucide-react";
import { api } from "../../services/api";
import { useEchoStore } from "../../stores/useEchoStore";

const NPC_OPTS = [
  { id: "npc_linyi", name: "林姨 (大嘴巴)" },
  { id: "npc_azhe", name: "阿哲 (咖啡师)" },
  { id: "npc_xiaoman", name: "小满 (插画师)" },
  { id: "npc_laozhou", name: "老周 (旧物商)" },
];

export function DebugModal() {
  const {
    showDebugModal,
    setShowDebugModal,
    llmStatus,
    setLlmStatus,
    pushToast,
    refreshWorldAndGraph,
  } = useEchoStore();

  const [tab, setTab] = useState<"director" | "llm">("director");
  const [npcA, setNpcA] = useState("npc_linyi");
  const [npcB, setNpcB] = useState("npc_azhe");
  const [busy, setBusy] = useState(false);
  const [lastLog, setLastLog] = useState<string>("");

  // LLM runtime config form
  const [mode, setMode] = useState<"mock" | "live">(llmStatus?.llm_mode ?? "mock");
  const [baseUrl, setBaseUrl] = useState(llmStatus?.llm_base_url ?? "https://api.openai.com/v1");
  const [apiKey, setApiKey] = useState("");
  const [fastModel, setFastModel] = useState(llmStatus?.fast_model ?? "gpt-4o-mini");
  const [smartModel, setSmartModel] = useState(llmStatus?.smart_model ?? "gpt-4o");

  if (!showDebugModal) return null;

  const exec = async (label: string, fn: () => Promise<unknown>) => {
    setBusy(true);
    try {
      const res = await fn();
      setLastLog(`${label} 成功：\n${JSON.stringify(res, null, 2).slice(0, 600)}`);
      await refreshWorldAndGraph();
    } catch (err) {
      const msg = err instanceof Error ? err.message : "执行失败";
      setLastLog(`❌ ${msg}`);
      pushToast({ text: msg, tone: "rose" });
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 backdrop-blur-sm p-4">
      <div className="w-full max-w-lg rounded-2xl border border-amber-300/25 bg-[#151a28] text-slate-100 shadow-2xl overflow-hidden">
        <div className="flex items-center justify-between border-b border-slate-800 px-5 py-3.5">
          <div className="flex items-center gap-2">
            <button
              onClick={() => setTab("director")}
              className={`rounded-lg px-3 py-1 text-xs font-semibold cursor-pointer ${
                tab === "director"
                  ? "bg-amber-400/20 text-amber-200 border border-amber-400/40"
                  : "text-slate-400 hover:text-slate-200"
              }`}
            >
              🎬 导演演示台
            </button>
            <button
              onClick={() => setTab("llm")}
              className={`rounded-lg px-3 py-1 text-xs font-semibold cursor-pointer ${
                tab === "llm"
                  ? "bg-sky-500/20 text-sky-200 border border-sky-400/40"
                  : "text-slate-400 hover:text-slate-200"
              }`}
            >
              🔌 OpenAI 协议模型配置
            </button>
          </div>
          <button
            onClick={() => setShowDebugModal(false)}
            className="rounded-lg p-1 text-slate-400 hover:text-white cursor-pointer"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="p-5 space-y-4 text-xs">
          {tab === "director" ? (
            <>
              <div className="grid grid-cols-2 gap-2.5">
                <button
                  disabled={busy}
                  onClick={() => void exec("推进时段", () => api.advancePhase())}
                  className="flex items-center justify-center gap-1.5 rounded-xl border border-amber-400/40 bg-amber-500/15 py-2.5 font-semibold text-amber-100 hover:bg-amber-500/25 cursor-pointer"
                >
                  <FastForward className="h-4 w-4" /> 一键推进昼夜时段
                </button>
                <button
                  disabled={busy}
                  onClick={() => void exec("AI 破冰拉群", () => api.triggerMatchmaking())}
                  className="flex items-center justify-center gap-1.5 rounded-xl border border-emerald-400/40 bg-emerald-500/15 py-2.5 font-semibold text-emerald-100 hover:bg-emerald-500/25 cursor-pointer"
                >
                  <Users className="h-4 w-4" /> 触发 AI 破冰建群
                </button>
              </div>

              <div className="rounded-xl border border-slate-800 bg-[#0f1420] p-3.5 space-y-2.5">
                <div className="font-semibold text-amber-200 flex items-center gap-1.5">
                  <Zap className="h-3.5 w-3.5 text-amber-400" />
                  强制触发 NPC 自主偶遇与八卦失真传播
                </div>
                <div className="grid grid-cols-2 gap-2">
                  <select
                    value={npcA}
                    onChange={(e) => setNpcA(e.target.value)}
                    className="rounded-lg border border-slate-700 bg-[#151a28] px-2.5 py-1.5 text-xs"
                  >
                    {NPC_OPTS.map((n) => (
                      <option key={n.id} value={n.id}>
                        传话者：{n.name}
                      </option>
                    ))}
                  </select>
                  <select
                    value={npcB}
                    onChange={(e) => setNpcB(e.target.value)}
                    className="rounded-lg border border-slate-700 bg-[#151a28] px-2.5 py-1.5 text-xs"
                  >
                    {NPC_OPTS.map((n) => (
                      <option key={n.id} value={n.id}>
                        听众：{n.name}
                      </option>
                    ))}
                  </select>
                </div>
                <button
                  disabled={busy || npcA === npcB}
                  onClick={() =>
                    void exec("NPC 偶遇传话", () => api.triggerEncounter(npcA, npcB, "cafe"))
                  }
                  className="w-full rounded-lg bg-orange-500 py-2 font-semibold text-slate-950 hover:bg-orange-400 disabled:opacity-40 cursor-pointer"
                >
                  立刻在咖啡馆碰面传话！
                </button>
              </div>

              <button
                disabled={busy}
                onClick={() => void exec("重置世界", () => api.resetWorld())}
                className="w-full flex items-center justify-center gap-1.5 rounded-xl border border-rose-500/40 bg-rose-500/10 py-2 font-medium text-rose-300 hover:bg-rose-500/20 cursor-pointer"
              >
                <RotateCcw className="h-3.5 w-3.5" /> 一键重置世界至 Day 1 初始状态
              </button>

              {lastLog && (
                <pre className="max-h-36 overflow-auto rounded-xl border border-slate-800 bg-[#0b0f18] p-2.5 text-[10px] text-slate-300 whitespace-pre-wrap">
                  {lastLog}
                </pre>
              )}
            </>
          ) : (
            <form
              onSubmit={async (e) => {
                e.preventDefault();
                setBusy(true);
                try {
                  const res = await api.updateLlmConfig({
                    llm_mode: mode,
                    llm_base_url: baseUrl,
                    ...(apiKey ? { llm_api_key: apiKey } : {}),
                    fast_model: fastModel,
                    smart_model: smartModel,
                  });
                  setLlmStatus(res);
                  setApiKey("");
                  pushToast({
                    text: res.is_live_active
                      ? `已热切换至 Live OpenAI 协议 (${res.smart_model})`
                      : "已切换至离线 Mock 演练引擎",
                    tone: "sky",
                  });
                } finally {
                  setBusy(false);
                }
              }}
              className="space-y-3"
            >
              <p className="text-slate-400 leading-relaxed">
                兼容任意 OpenAI 协议接口（OpenAI / DeepSeek / Gemini OpenAI Endpoint / Qwen / OpenRouter / Ollama）。保存后立即生效，无需重启后端。
              </p>

              <div className="grid grid-cols-2 gap-2">
                <button
                  type="button"
                  onClick={() => setMode("mock")}
                  className={`rounded-xl border py-2 font-semibold cursor-pointer ${
                    mode === "mock"
                      ? "border-amber-400 bg-amber-400/20 text-amber-100"
                      : "border-slate-700 bg-[#0f1420] text-slate-400"
                  }`}
                >
                  Mock 演练模式（免 Key）
                </button>
                <button
                  type="button"
                  onClick={() => setMode("live")}
                  className={`rounded-xl border py-2 font-semibold cursor-pointer ${
                    mode === "live"
                      ? "border-sky-400 bg-sky-500/20 text-sky-100"
                      : "border-slate-700 bg-[#0f1420] text-slate-400"
                  }`}
                >
                  Live 真实大模型
                </button>
              </div>

              <div>
                <label className="block text-slate-300 mb-1">OpenAI 兼容 Base URL</label>
                <input
                  value={baseUrl}
                  onChange={(e) => setBaseUrl(e.target.value)}
                  className="w-full rounded-lg border border-slate-700 bg-[#0d111c] px-3 py-1.5 text-slate-100 outline-none focus:border-sky-400"
                />
              </div>

              <div>
                <label className="block text-slate-300 mb-1">
                  API Key {llmStatus?.has_api_key && <span className="text-emerald-400">(后端已配置)</span>}
                </label>
                <input
                  type="password"
                  value={apiKey}
                  onChange={(e) => setApiKey(e.target.value)}
                  placeholder="留空则保持原 Key，输入新 Key 即热更新"
                  className="w-full rounded-lg border border-slate-700 bg-[#0d111c] px-3 py-1.5 text-slate-100 outline-none focus:border-sky-400"
                />
              </div>

              <div className="grid grid-cols-2 gap-2">
                <div>
                  <label className="block text-slate-300 mb-1">快模型 (裁决/八卦/日记)</label>
                  <input
                    value={fastModel}
                    onChange={(e) => setFastModel(e.target.value)}
                    className="w-full rounded-lg border border-slate-700 bg-[#0d111c] px-3 py-1.5 text-slate-100 outline-none"
                  />
                </div>
                <div>
                  <label className="block text-slate-300 mb-1">强模型 (对话/牌桌/早报)</label>
                  <input
                    value={smartModel}
                    onChange={(e) => setSmartModel(e.target.value)}
                    className="w-full rounded-lg border border-slate-700 bg-[#0d111c] px-3 py-1.5 text-slate-100 outline-none"
                  />
                </div>
              </div>

              <button
                type="submit"
                disabled={busy}
                className="w-full flex items-center justify-center gap-1.5 rounded-xl bg-sky-500 py-2.5 font-semibold text-slate-950 hover:bg-sky-400 cursor-pointer"
              >
                <Plug className="h-4 w-4" /> 保存并应用模型配置
              </button>
            </form>
          )}
        </div>
      </div>
    </div>
  );
}
