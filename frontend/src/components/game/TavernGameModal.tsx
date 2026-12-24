import { useState } from "react";
import { X, Dices, Megaphone, Send, ThumbsUp, AlertTriangle, Sparkles, Trophy } from "lucide-react";
import { api } from "../../services/api";
import { useEchoStore } from "../../stores/useEchoStore";
import { getAvatarStyle } from "../../utils/avatars";

const STAGE_LABELS: Record<string, string> = {
  LOBBY: "准备入座",
  CLAIMING: "出题宣称",
  DISCUSSION: "自由嘴炮 & 悄悄话",
  VOTING: "锁票站队",
  REVEAL: "真相揭晓",
  SETTLEMENT: "散局情绪战报",
};

export function TavernGameModal() {
  const {
    me,
    edges,
    gameState,
    showGameModal,
    setShowGameModal,
    setGameState,
    pushToast,
    refreshWorldAndGraph,
  } = useEchoStore();

  const [claimSpeech, setClaimSpeech] = useState("");
  const [chatText, setChatText] = useState("");
  const [whisperTarget, setWhisperTarget] = useState<string>("public");
  const [busy, setBusy] = useState(false);

  if (!showGameModal || !gameState || !me) return null;

  const isClaimer = gameState.claimer_id === me.id;
  const claimer = gameState.participants.find((p) => p.actor_id === gameState.claimer_id);
  const myVote = gameState.votes[me.id];
  const otherParticipants = gameState.participants.filter((p) => p.actor_id !== me.id);

  const runAction = async (fn: () => Promise<{ game: typeof gameState }>) => {
    setBusy(true);
    try {
      const res = await fn();
      setGameState(res.game);
    } catch (err) {
      pushToast({ text: err instanceof Error ? err.message : "操作失败", tone: "rose" });
    } finally {
      setBusy(false);
    }
  };

  const handleSendTableMsg = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!chatText.trim()) return;
    const msg = chatText.trim();
    setChatText("");
    if (whisperTarget === "public") {
      await runAction(() => api.gameDiscuss(gameState.session_id, me.id, msg));
    } else {
      await runAction(() => api.gameWhisper(gameState.session_id, me.id, whisperTarget, msg));
      pushToast({ text: "🤫 悄悄话已悄悄递出（小心低信任或大嘴巴 NPC 反水！）", tone: "amber" });
    }
  };

  const edgeTowardMe = (actorId: string) =>
    edges.find((e) => e.source === actorId && e.target === me.id);

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#090d16]/88 backdrop-blur-md p-4">
      <div className="flex h-[88vh] w-full max-w-5xl flex-col overflow-hidden rounded-2xl border border-amber-300/25 bg-[#131826] shadow-2xl">
        {/* Top Bar */}
        <div className="flex items-center justify-between border-b border-amber-200/15 bg-gradient-to-r from-[#231936] via-[#1a1f33] to-[#231936] px-5 py-3">
          <div className="flex items-center gap-3">
            <Dices className="h-5 w-5 text-amber-400" />
            <div>
              <div className="text-sm font-bold text-amber-100">
                老街桌游吧 · 《谁在说谎》街区情报局
              </div>
              <div className="text-[11px] text-amber-200/70">
                第 {gameState.round_no} / {gameState.max_rounds} 轮 · 当前阶段：
                <span className="font-semibold text-amber-300">
                  {STAGE_LABELS[gameState.stage] ?? gameState.stage}
                </span>
              </div>
            </div>
          </div>

          <button
            onClick={() => setShowGameModal(false)}
            className="rounded-lg border border-slate-700 bg-slate-800/80 p-1.5 text-slate-300 hover:text-white cursor-pointer"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        {/* Main Content */}
        {gameState.stage === "SETTLEMENT" && gameState.aftermath ? (
          <div className="flex-1 overflow-y-auto p-6 space-y-5 bg-[#0e1320]">
            <div className="rounded-2xl border border-amber-400/35 bg-gradient-to-br from-amber-500/15 to-violet-500/10 p-5 text-center space-y-2">
              <Trophy className="mx-auto h-9 w-9 text-amber-300" />
              <h2 className="text-xl font-bold text-amber-100">
                本局赢家：{gameState.aftermath.winner_names.join(" & ")}
              </h2>
              <p className="text-sm text-slate-200">{gameState.aftermath.mvp_summary}</p>
              {gameState.aftermath.unlocked_badges.length > 0 && (
                <div className="flex flex-wrap justify-center gap-2 pt-2">
                  {gameState.aftermath.unlocked_badges.map((b) => (
                    <span
                      key={b}
                      className="rounded-full border border-emerald-400/40 bg-emerald-500/20 px-3 py-1 text-xs font-medium text-emerald-100"
                    >
                      {b}
                    </span>
                  ))}
                </div>
              )}
            </div>

            {/* Scoreboard */}
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
              {[...gameState.participants]
                .sort((a, b) => b.score - a.score)
                .map((p, idx) => {
                  const st = getAvatarStyle(p.avatar_key);
                  return (
                    <div
                      key={p.actor_id}
                      className="rounded-xl border border-slate-800 bg-[#151b2b] p-3 text-center"
                    >
                      <div className="text-xs text-slate-400 mb-1">第 {idx + 1} 名</div>
                      <div className="text-2xl">{st.emoji}</div>
                      <div className="font-semibold text-sm text-amber-100 mt-1">{p.name}</div>
                      <div className="text-lg font-mono font-bold text-amber-400">{p.score} 分</div>
                    </div>
                  );
                })}
            </div>

            {/* Graph Aftermath Deltas */}
            <div className="space-y-2">
              <h3 className="text-xs font-semibold text-amber-200 flex items-center gap-1.5">
                <Sparkles className="h-3.5 w-3.5 text-amber-400" />
                散局情绪已实时反写回《回声里》关系星图：
              </h3>
              {gameState.aftermath.graph_deltas.length === 0 ? (
                <p className="text-xs text-slate-400">本局风平浪静，大家友好散场。</p>
              ) : (
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                  {gameState.aftermath.graph_deltas.map((d, i) => (
                    <div
                      key={i}
                      className="rounded-xl border border-slate-800 bg-[#151b2b] p-2.5 text-xs space-y-1"
                    >
                      <div className="font-medium text-amber-100">
                        {d.source} → {d.target} ·{" "}
                        <span className="text-amber-300">{d.new_tag}</span>
                      </div>
                      <div className="text-[11px] text-slate-400">{d.reason}</div>
                      <div className="flex gap-3 text-[11px] font-mono">
                        <span className={d.d_trust >= 0 ? "text-emerald-400" : "text-rose-400"}>
                          信任 {d.d_trust >= 0 ? `+${d.d_trust}` : d.d_trust}
                        </span>
                        <span className={d.d_tension <= 0 ? "text-emerald-400" : "text-orange-400"}>
                          张力 {d.d_tension >= 0 ? `+${d.d_tension}` : d.d_tension}
                        </span>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>

            <div className="flex justify-center gap-3 pt-2">
              <button
                onClick={async () => {
                  await refreshWorldAndGraph();
                  setGameState(null);
                  setShowGameModal(false);
                }}
                className="rounded-xl bg-amber-500 px-5 py-2.5 text-xs font-semibold text-slate-950 hover:bg-amber-400 cursor-pointer"
              >
                返回街区查看星图与对话变化
              </button>
            </div>
          </div>
        ) : (
          <div className="flex flex-1 min-h-0 flex-col lg:flex-row">
            {/* Left Arena: Seats + Central Rumor Card + Action Controls */}
            <div className="flex flex-1 flex-col justify-between p-4 gap-3 bg-[#0e1320] overflow-y-auto">
              {/* Seats Grid */}
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5">
                {gameState.participants.map((p) => {
                  const st = getAvatarStyle(p.avatar_key);
                  const isCurrentClaimer = p.actor_id === gameState.claimer_id;
                  const edge = p.actor_id !== me.id ? edgeTowardMe(p.actor_id) : null;
                  const voteObj = gameState.votes[p.actor_id];
                  return (
                    <div
                      key={p.actor_id}
                      className={`rounded-xl border p-2.5 transition ${
                        isCurrentClaimer
                          ? "border-amber-400 bg-amber-500/15 shadow-sm shadow-amber-500/20"
                          : "border-slate-800 bg-[#151b2b]"
                      }`}
                    >
                      <div className="flex items-center justify-between">
                        <span className="text-lg">{st.emoji}</span>
                        <span className="font-mono text-xs font-bold text-amber-300">{p.score} 分</span>
                      </div>
                      <div className="mt-1 flex items-center gap-1">
                        <span className="text-xs font-semibold text-slate-100 truncate">
                          {p.name}
                          {p.actor_id === me.id ? " (我)" : ""}
                        </span>
                        {isCurrentClaimer && (
                          <span className="rounded bg-amber-400 px-1 text-[9px] font-bold text-slate-950">
                            出题
                          </span>
                        )}
                      </div>
                      {edge && (
                        <div className="mt-1 text-[10px] text-slate-400">
                          对我信任:{" "}
                          <span
                            className={
                              edge.trust >= 65
                                ? "text-emerald-400 font-semibold"
                                : edge.trust < 35
                                ? "text-rose-400 font-semibold"
                                : "text-slate-300"
                            }
                          >
                            {edge.trust}
                          </span>{" "}
                          · 张力 {edge.tension}
                        </div>
                      )}
                      {voteObj && (
                        <div className="mt-1 text-[10px] font-medium text-sky-300">
                          {voteObj.choice
                            ? voteObj.choice === "believe"
                              ? "👍 投票：相信"
                              : "🚨 投票：质疑"
                            : "✓ 已锁票"}
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>

              {/* Central Street Rumor Card */}
              {gameState.current_card && (
                <div className="rounded-2xl border border-amber-300/30 bg-gradient-to-b from-[#1e2438] to-[#161c2c] p-5 text-center space-y-3 shadow-inner">
                  <div className="inline-flex items-center gap-1.5 rounded-full bg-amber-400/15 px-3 py-0.5 text-[11px] font-medium text-amber-200">
                    📜 本轮街区传闻卡（出题人：{claimer?.name}）
                  </div>
                  <p className="text-base sm:text-lg font-bold text-amber-50 leading-relaxed">
                    “{gameState.current_card.text}”
                  </p>

                  {gameState.current_card.is_true !== null && (
                    <div
                      className={`inline-block rounded-lg px-3 py-1 text-xs font-bold ${
                        gameState.current_card.is_true
                          ? "bg-emerald-500/20 text-emerald-300 border border-emerald-400/30"
                          : "bg-rose-500/20 text-rose-300 border border-rose-400/30"
                      }`}
                    >
                      {gameState.stage === "REVEAL" ? "客观真相揭晓：" : "仅你可见的牌面真相："}
                      {gameState.current_card.is_true ? "【绝对真事】" : "【纯属谣言/失真】"}
                    </div>
                  )}

                  {gameState.claimed_truth !== null && (
                    <div className="rounded-xl border border-slate-700/80 bg-[#0f1420] p-3 text-xs text-slate-200">
                      <span className="font-semibold text-amber-300">{claimer?.name}</span> 宣称这是{" "}
                      <strong className={gameState.claimed_truth ? "text-emerald-300" : "text-rose-300"}>
                        {gameState.claimed_truth ? "真事" : "假造谣言"}
                      </strong>
                      ：“{gameState.claim_speech}”
                    </div>
                  )}

                  {gameState.stage === "REVEAL" && gameState.last_round_result && (
                    <div className="rounded-xl border border-violet-400/35 bg-violet-500/10 p-3 text-xs text-violet-100">
                      {gameState.last_round_result.claimer_was_honest
                        ? `✅ ${claimer?.name} 说了实话！`
                        : `🎭 ${claimer?.name} 刚才在睁眼吹牛！`}
                      {" "}
                      本轮成功忽悠 {gameState.last_round_result.fooled_ids.length} 人。
                    </div>
                  )}
                </div>
              )}

              {/* Stage-Specific Action Controls */}
              <div className="rounded-xl border border-slate-800 bg-[#151b2b] p-3.5">
                {gameState.stage === "CLAIMING" && isClaimer && (
                  <div className="space-y-2.5">
                    <div className="text-xs text-amber-200">
                      轮到你出题！你可以老实说出真相，也可以故意反着吹牛忽悠街坊：
                    </div>
                    <input
                      type="text"
                      value={claimSpeech}
                      onChange={(e) => setClaimSpeech(e.target.value)}
                      placeholder="写一句极具说服力的嘴炮辩解（可选）…"
                      className="w-full rounded-xl border border-slate-700 bg-[#0d111c] px-3 py-2 text-xs text-slate-100 outline-none focus:border-amber-400"
                    />
                    <div className="grid grid-cols-2 gap-2.5">
                      <button
                        disabled={busy}
                        onClick={() =>
                          void runAction(() =>
                            api.gameClaim(
                              gameState.session_id,
                              me.id,
                              true,
                              claimSpeech || "这事儿千真万确，我亲眼所见！"
                            )
                          )
                        }
                        className="rounded-xl bg-emerald-500 py-2.5 text-xs font-bold text-slate-950 hover:bg-emerald-400 disabled:opacity-50 cursor-pointer"
                      >
                        宣称：【这是真事】
                      </button>
                      <button
                        disabled={busy}
                        onClick={() =>
                          void runAction(() =>
                            api.gameClaim(
                              gameState.session_id,
                              me.id,
                              false,
                              claimSpeech || "纯属胡编，街区根本没这回事！"
                            )
                          )
                        }
                        className="rounded-xl bg-rose-500 py-2.5 text-xs font-bold text-white hover:bg-rose-400 disabled:opacity-50 cursor-pointer"
                      >
                        宣称：【这是假谣言】
                      </button>
                    </div>
                  </div>
                )}

                {gameState.stage === "CLAIMING" && !isClaimer && (
                  <p className="text-center text-xs text-slate-300">
                    等待【{claimer?.name}】查看传闻卡并宣称真假…
                  </p>
                )}

                {gameState.stage === "DISCUSSION" && (
                  <div className="flex flex-col sm:flex-row items-center justify-between gap-2">
                    <p className="text-xs text-slate-300">
                      右侧可公屏嘴炮，或切到 <span className="text-amber-300 font-semibold">🤫 悄悄话</span>{" "}
                      偷偷拉拢高信任 NPC / 真人联手（给林姨发悄悄话小心被当场抖出！）
                    </p>
                    <button
                      disabled={busy}
                      onClick={() =>
                        void runAction(() => api.gameStartVoting(gameState.session_id, me.id))
                      }
                      className="shrink-0 rounded-xl bg-amber-500 px-4 py-2 text-xs font-bold text-slate-950 hover:bg-amber-400 disabled:opacity-50 cursor-pointer"
                    >
                      {busy ? "AI 思考站队中…" : "结束嘴炮 → 进入投票"}
                    </button>
                  </div>
                )}

                {gameState.stage === "VOTING" && !isClaimer && !myVote && (
                  <div className="grid grid-cols-2 gap-3">
                    <button
                      disabled={busy}
                      onClick={() =>
                        void runAction(() => api.gameVote(gameState.session_id, me.id, "believe"))
                      }
                      className="flex items-center justify-center gap-1.5 rounded-xl bg-emerald-500 py-2.5 text-xs font-bold text-slate-950 hover:bg-emerald-400 cursor-pointer"
                    >
                      <ThumbsUp className="h-4 w-4" /> 相信并跟注
                    </button>
                    <button
                      disabled={busy}
                      onClick={() =>
                        void runAction(() => api.gameVote(gameState.session_id, me.id, "doubt"))
                      }
                      className="flex items-center justify-center gap-1.5 rounded-xl bg-rose-500 py-2.5 text-xs font-bold text-white hover:bg-rose-400 cursor-pointer"
                    >
                      <AlertTriangle className="h-4 w-4" /> 拍桌质疑！
                    </button>
                  </div>
                )}

                {gameState.stage === "VOTING" && (isClaimer || myVote) && (
                  <p className="text-center text-xs text-amber-200">
                    {isClaimer ? "你是本轮出题人，正在等待其他真人玩家锁票…" : "你已锁票，等待其他玩家完成投票…"}
                  </p>
                )}

                {gameState.stage === "REVEAL" && (
                  <div className="flex justify-center">
                    <button
                      disabled={busy}
                      onClick={() =>
                        void runAction(() => api.gameNext(gameState.session_id, me.id))
                      }
                      className="rounded-xl bg-gradient-to-r from-amber-500 to-orange-500 px-6 py-2.5 text-xs font-bold text-slate-950 hover:from-amber-400 hover:to-orange-400 cursor-pointer"
                    >
                      {gameState.round_no < gameState.max_rounds
                        ? `进入第 ${gameState.round_no + 1} 轮 →`
                        : "结算本局并反写街区关系网 →"}
                    </button>
                  </div>
                )}
              </div>
            </div>

            {/* Right Panel: Table Banter + Whisper Channel */}
            <div className="flex w-full lg:w-80 shrink-0 flex-col border-t lg:border-t-0 lg:border-l border-slate-800 bg-[#121624]">
              <div className="border-b border-slate-800 px-3.5 py-2.5 text-xs font-semibold text-amber-200">
                牌桌公屏与悄悄话
              </div>

              <div className="flex-1 min-h-0 overflow-y-auto p-3 space-y-2 text-xs">
                {gameState.discussions.map((d) => {
                  if (d.kind === "snitch") {
                    return (
                      <div
                        key={d.id}
                        className="rounded-xl border border-amber-400/60 bg-amber-500/20 p-2.5 text-amber-100 space-y-1 shadow"
                      >
                        <div className="flex items-center gap-1 font-bold text-amber-300 text-[11px]">
                          <Megaphone className="h-3.5 w-3.5" /> {d.sender_name} 当场反水！
                        </div>
                        <p className="leading-relaxed">{d.content}</p>
                      </div>
                    );
                  }
                  if (d.kind === "system") {
                    return (
                      <div key={d.id} className="text-center text-[11px] text-slate-400 py-1">
                        — {d.content} —
                      </div>
                    );
                  }
                  return (
                    <div key={d.id} className="rounded-xl border border-slate-800 bg-[#181e30] p-2.5">
                      <span className="font-semibold text-amber-200">{d.sender_name}：</span>
                      <span className="text-slate-200">{d.content}</span>
                    </div>
                  );
                })}

                {gameState.whispers.length > 0 && (
                  <div className="pt-2 border-t border-slate-800 space-y-1.5">
                    <div className="text-[10px] font-semibold text-violet-300">🤫 我的悄悄话记录：</div>
                    {gameState.whispers.map((w) => (
                      <div
                        key={w.id}
                        className="rounded-lg border border-violet-400/30 bg-violet-500/10 px-2.5 py-1.5 text-[11px] text-violet-100"
                      >
                        {w.from_name} → {w.to_name}：{w.content}
                      </div>
                    ))}
                  </div>
                )}
              </div>

              {/* Discussion / Whisper Input */}
              {(gameState.stage === "DISCUSSION" || gameState.stage === "VOTING") && (
                <form
                  onSubmit={handleSendTableMsg}
                  className="border-t border-slate-800 bg-[#141927] p-2.5 space-y-2"
                >
                  <select
                    value={whisperTarget}
                    onChange={(e) => setWhisperTarget(e.target.value)}
                    className="w-full rounded-lg border border-slate-700 bg-[#0d111c] px-2.5 py-1.5 text-[11px] text-amber-100 outline-none"
                  >
                    <option value="public">📢 公屏发言（全桌可见）</option>
                    {otherParticipants.map((p) => (
                      <option key={p.actor_id} value={p.actor_id}>
                        🤫 悄悄话给【{p.name}】({p.type === "npc" ? "NPC" : "真人"})
                      </option>
                    ))}
                  </select>
                  <div className="flex gap-1.5">
                    <input
                      type="text"
                      value={chatText}
                      onChange={(e) => setChatText(e.target.value)}
                      placeholder={whisperTarget === "public" ? "公屏带节奏…" : "偷偷发暗号拉盟友…"}
                      className="flex-1 rounded-lg border border-slate-700 bg-[#0d111c] px-2.5 py-1.5 text-xs text-slate-100 outline-none focus:border-amber-400"
                    />
                    <button
                      type="submit"
                      disabled={busy || !chatText.trim()}
                      className="rounded-lg bg-amber-500 px-3 py-1.5 text-slate-950 hover:bg-amber-400 disabled:opacity-40 cursor-pointer"
                    >
                      <Send className="h-3.5 w-3.5" />
                    </button>
                  </div>
                </form>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
