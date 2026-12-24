import { useEffect, useState } from "react";
import { X, Megaphone, Sparkles, ArrowDown, Send, RefreshCw, SearchCheck } from "lucide-react";
import { api } from "../../services/api";
import { useEchoStore } from "../../stores/useEchoStore";
import { PixelAvatar } from "../common/PixelAvatar";

export function RumorChainModal() {
  const {
    me,
    rumorGame,
    showRumorModal,
    setShowRumorModal,
    setRumorGame,
    pushToast,
    refreshWorldAndGraph,
  } = useEchoStore();

  const [seeds, setSeeds] = useState<string[]>([]);
  const [seedInput, setSeedInput] = useState("");
  const [relayInput, setRelayInput] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (showRumorModal && seeds.length === 0) {
      void api.getRumorSeeds().then((r) => {
        setSeeds(r.seeds);
        if (!seedInput && r.seeds[0]) setSeedInput(r.seeds[0]);
      });
    }
  }, [showRumorModal, seeds.length, seedInput]);

  if (!showRumorModal || !me) return null;

  const handleStart = async () => {
    setBusy(true);
    try {
      const res = await api.createRumorGame(me.id, seedInput);
      setRumorGame(res.rumor_game);
    } catch (err) {
      pushToast({ text: err instanceof Error ? err.message : "开局失败", tone: "rose" });
    } finally {
      setBusy(false);
    }
  };

  const handleHumanRelay = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!rumorGame || !relayInput.trim()) return;
    setBusy(true);
    try {
      const res = await api.submitRumorRelay(rumorGame.session_id, me.id, relayInput.trim());
      setRumorGame(res.rumor_game);
      setRelayInput("");
    } catch (err) {
      pushToast({ text: err instanceof Error ? err.message : "传话失败", tone: "rose" });
    } finally {
      setBusy(false);
    }
  };

  const handleVote = async (suspectId: string) => {
    if (!rumorGame) return;
    setBusy(true);
    try {
      const res = await api.voteRumorCulprit(rumorGame.session_id, me.id, suspectId);
      setRumorGame(res.rumor_game);
      await refreshWorldAndGraph();
    } catch (err) {
      pushToast({ text: err instanceof Error ? err.message : "投票失败", tone: "rose" });
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#090d16]/88 backdrop-blur-md p-4">
      <div className="flex max-h-[88vh] w-full max-w-3xl flex-col overflow-hidden rounded-2xl border border-amber-300/30 bg-[#131826] shadow-2xl">
        {/* Header */}
        <div className="flex items-center justify-between border-b border-amber-200/15 bg-gradient-to-r from-[#2c1d18] via-[#1b2033] to-[#2c1d18] px-5 py-3">
          <div className="flex items-center gap-2.5">
            <Megaphone className="h-5 w-5 text-amber-400" />
            <div>
              <h2 className="text-sm font-bold text-amber-100">
                老街桌游吧 · 《偏见传话筒》爆笑流言接力
              </h2>
              <p className="text-[11px] text-amber-200/70">
                写下一句普通街区见闻 → 经过街坊性格滤镜层层传歪 → 抓出幕后【最大造谣王】！
              </p>
            </div>
          </div>
          <button
            onClick={() => setShowRumorModal(false)}
            className="rounded-lg border border-slate-700 bg-slate-800/80 p-1.5 text-slate-300 hover:text-white cursor-pointer"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        {/* Body */}
        <div className="flex-1 overflow-y-auto p-5 space-y-4 bg-[#0e1320]">
          {/* Stage 0: Setup / Seed selection */}
          {!rumorGame && (
            <div className="space-y-4">
              <div className="rounded-xl border border-amber-300/20 bg-[#151b2b] p-4 space-y-3">
                <div className="text-xs font-semibold text-amber-200">
                  第 1 步：选一条原始街区见闻（或自己写一句普通小事）
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                  {seeds.map((s) => (
                    <button
                      key={s}
                      type="button"
                      onClick={() => setSeedInput(s)}
                      className={`text-left rounded-xl border p-2.5 text-xs leading-relaxed transition cursor-pointer ${
                        seedInput === s
                          ? "border-amber-400 bg-amber-400/15 text-amber-100"
                          : "border-slate-700/80 bg-[#0f1420] text-slate-300 hover:border-amber-300/40"
                      }`}
                    >
                      “{s}”
                    </button>
                  ))}
                </div>

                <textarea
                  rows={2}
                  value={seedInput}
                  onChange={(e) => setSeedInput(e.target.value)}
                  maxLength={100}
                  placeholder="或者自由输入一句街区日常见闻，看看街坊们会把它传歪成什么样……"
                  className="w-full rounded-xl border border-slate-700 bg-[#0d111c] px-3 py-2 text-xs text-amber-50 outline-none focus:border-amber-400"
                />

                <button
                  disabled={busy || !seedInput.trim()}
                  onClick={() => void handleStart()}
                  className="w-full flex items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-amber-500 to-orange-500 py-3 text-xs font-bold text-slate-950 hover:from-amber-400 hover:to-orange-400 disabled:opacity-40 cursor-pointer shadow-lg shadow-amber-500/20"
                >
                  <Sparkles className="h-4 w-4" />
                  {busy ? "街坊们正在窃窃私语传话中…" : "放出原话，开始传话接力！"}
                </button>
              </div>
            </div>
          )}

          {/* Stage 1: RELAY (if another human player needs to rewrite) */}
          {rumorGame && rumorGame.stage === "RELAY" && (
            <div className="rounded-2xl border border-sky-400/30 bg-[#151b2b] p-5 space-y-4">
              <div className="flex items-center justify-between text-xs text-sky-200">
                <span>
                  传话接力进度：{rumorGame.completed_relays} / {rumorGame.total_relays} 棒
                </span>
                <span>当前传话人：{rumorGame.current_relay_actor?.name}</span>
              </div>

              {rumorGame.incoming_for_viewer ? (
                <form onSubmit={handleHumanRelay} className="space-y-3">
                  <div className="rounded-xl border border-amber-400/30 bg-amber-500/10 p-3.5 text-xs text-amber-100">
                    <div className="text-[11px] text-amber-300 mb-1">🤫 上一棒悄悄传给你的话：</div>
                    <p className="text-sm font-semibold">“{rumorGame.incoming_for_viewer}”</p>
                  </div>
                  <input
                    type="text"
                    value={relayInput}
                    onChange={(e) => setRelayInput(e.target.value)}
                    placeholder="按你的风格转述或故意添油加醋传给下一位街坊…"
                    className="w-full rounded-xl border border-slate-700 bg-[#0d111c] px-3 py-2.5 text-xs text-slate-100 outline-none focus:border-amber-400"
                  />
                  <button
                    type="submit"
                    disabled={busy || !relayInput.trim()}
                    className="w-full flex items-center justify-center gap-1.5 rounded-xl bg-amber-500 py-2.5 text-xs font-bold text-slate-950 hover:bg-amber-400 cursor-pointer"
                  >
                    <Send className="h-3.5 w-3.5" /> 传给下一位街坊！
                  </button>
                </form>
              ) : (
                <p className="text-center text-xs text-slate-300 py-6">
                  正在等待【{rumorGame.current_relay_actor?.name}】把悄悄话改写后传给下一位…
                </p>
              )}
            </div>
          )}

          {/* Stage 2: GUESSING (Original vs Final Twisted Rumor -> Vote Culprit!) */}
          {rumorGame && rumorGame.stage === "GUESSING" && (
            <div className="space-y-4">
              {/* Relay lineup badges */}
              <div className="flex flex-wrap items-center justify-center gap-2 text-xs">
                {rumorGame.participants.map((p, idx) => (
                  <div key={p.actor_id} className="flex items-center gap-1.5">
                    <div className="flex items-center gap-1.5 rounded-full border border-slate-700 bg-[#151b2b] pl-1 pr-2.5 py-1">
                      <PixelAvatar avatarKey={p.avatar_key} size={24} />
                      <span className="text-slate-200">{p.name}</span>
                    </div>
                    {idx < rumorGame.participants.length - 1 && (
                      <span className="text-amber-400 font-bold">→</span>
                    )}
                  </div>
                ))}
              </div>

              {/* Before vs After Comparison */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                <div className="rounded-2xl border border-emerald-400/30 bg-emerald-500/10 p-4 space-y-1.5">
                  <div className="text-[11px] font-bold text-emerald-300">🌱 第 0 棒 · 最初原话</div>
                  <p className="text-sm text-emerald-50 leading-relaxed">“{rumorGame.seed_text}”</p>
                </div>
                <div className="rounded-2xl border border-rose-400/40 bg-rose-500/15 p-4 space-y-1.5">
                  <div className="text-[11px] font-bold text-rose-300">🔥 经过 3 棒传话后的终极流言</div>
                  <p className="text-sm font-bold text-rose-50 leading-relaxed">
                    “{rumorGame.final_text}”
                  </p>
                </div>
              </div>

              {/* Suspect Voting */}
              <div className="rounded-2xl border border-amber-300/25 bg-[#151b2b] p-4 space-y-3">
                <div className="flex items-center gap-1.5 text-xs font-semibold text-amber-200">
                  <SearchCheck className="h-4 w-4 text-amber-400" />
                  抓出幕后【最大造谣王】：你觉得是谁把原话带偏得最离谱？
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
                  {rumorGame.participants.slice(1).map((p) => (
                    <button
                      key={p.actor_id}
                      disabled={busy}
                      onClick={() => void handleVote(p.actor_id)}
                      className="flex items-center gap-2.5 rounded-xl border border-slate-700 bg-[#0f1420] p-3 text-left hover:border-amber-400 hover:bg-amber-400/10 transition cursor-pointer"
                    >
                      <PixelAvatar avatarKey={p.avatar_key} size={40} ring />
                      <div>
                        <div className="text-xs font-bold text-amber-100">{p.name}</div>
                        <div className="text-[10px] text-slate-400">第 {p.seat} 棒 · 点此指认</div>
                      </div>
                    </button>
                  ))}
                </div>
              </div>
            </div>
          )}

          {/* Stage 3: REVEAL (Step-by-step hilarious distortion timeline + World Fact writeback) */}
          {rumorGame && rumorGame.stage === "REVEAL" && rumorGame.aftermath && (
            <div className="space-y-4">
              <div
                className={`rounded-2xl border p-4 text-center space-y-1.5 ${
                  rumorGame.aftermath.guessed_right
                    ? "border-emerald-400/45 bg-emerald-500/15"
                    : "border-amber-400/45 bg-amber-500/15"
                }`}
              >
                <div className="text-base font-bold text-amber-50">
                  {rumorGame.aftermath.summary}
                </div>
                <div className="text-[11px] text-slate-300">
                  💡 这条离谱谣言已正式写入街区事实账本，之后可能登上《回声早报》或在《谁在说谎》中作为牌面出现！
                </div>
              </div>

              {/* Full Distortion Chain */}
              <div className="space-y-2">
                {rumorGame.steps.map((st, idx) => (
                  <div key={st.step_no}>
                    <div
                      className={`rounded-xl border p-3 flex items-start gap-3 ${
                        st.is_culprit
                          ? "border-rose-400 bg-rose-500/15 shadow-md shadow-rose-500/10"
                          : "border-slate-800 bg-[#151b2b]"
                      }`}
                    >
                      <PixelAvatar
                        avatarKey={st.avatar_key || "player_amber"}
                        size={38}
                        ring={Boolean(st.is_culprit)}
                      />
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-2 text-xs">
                          <span className="font-bold text-amber-100">
                            第 {st.step_no} 棒 · {st.actor_name}
                          </span>
                          {st.is_culprit && (
                            <span className="rounded-full bg-rose-500 px-2 py-0.5 text-[10px] font-bold text-white">
                              👑 幕后最大造谣王
                            </span>
                          )}
                        </div>
                        <p className="mt-1 text-xs text-slate-100 leading-relaxed">“{st.text}”</p>
                        {st.bias_note && (
                          <p className="mt-1 text-[10px] text-amber-300/80">点评：{st.bias_note}</p>
                        )}
                      </div>
                    </div>
                    {idx < rumorGame.steps.length - 1 && (
                      <div className="flex justify-center py-0.5 text-slate-500">
                        <ArrowDown className="h-3.5 w-3.5" />
                      </div>
                    )}
                  </div>
                ))}
              </div>

              <div className="flex justify-center gap-3 pt-1">
                <button
                  onClick={() => setRumorGame(null)}
                  className="flex items-center gap-1.5 rounded-xl border border-amber-400/40 bg-amber-500/15 px-4 py-2 text-xs font-semibold text-amber-100 hover:bg-amber-500/25 cursor-pointer"
                >
                  <RefreshCw className="h-3.5 w-3.5" /> 再来一局传话筒
                </button>
                <button
                  onClick={() => {
                    setRumorGame(null);
                    setShowRumorModal(false);
                  }}
                  className="rounded-xl bg-amber-500 px-5 py-2 text-xs font-bold text-slate-950 hover:bg-amber-400 cursor-pointer"
                >
                  返回街区看星图变化
                </button>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
