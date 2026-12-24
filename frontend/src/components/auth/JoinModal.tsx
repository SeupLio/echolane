import { useState } from "react";
import { Sparkles, Users, MapPin } from "lucide-react";
import { useEchoStore } from "../../stores/useEchoStore";
import { AVATAR_STYLES } from "../../utils/avatars";

const PLAYER_AVATARS = ["player_amber", "player_teal", "player_rose", "player_indigo"];
const BIO_TAG_OPTIONS = ["复古电影", "手冲咖啡", "桌游推理", "街区吃瓜", "独立插画", "深夜食堂"];

export function JoinModal() {
  const joinAsPlayer = useEchoStore((s) => s.joinAsPlayer);
  const [nickname, setNickname] = useState("小林");
  const [avatarKey, setAvatarKey] = useState("player_amber");
  const [selectedTags, setSelectedTags] = useState<string[]>(["复古电影", "桌游推理"]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const toggleTag = (tag: string) => {
    setSelectedTags((prev) => {
      if (prev.includes(tag)) return prev.filter((t) => t !== tag);
      if (prev.length >= 3) return [...prev.slice(1), tag];
      return [...prev, tag];
    });
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!nickname.trim()) {
      setError("请起一个街区昵称");
      return;
    }
    setLoading(true);
    setError("");
    try {
      await joinAsPlayer(nickname.trim(), avatarKey, selectedTags);
    } catch (err) {
      setError(err instanceof Error ? err.message : "入住失败，请确认后端已启动");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#0d111c]/92 backdrop-blur-md p-4">
      <div className="relative w-full max-w-lg rounded-2xl border border-amber-300/20 bg-gradient-to-b from-[#1b2234] to-[#131826] p-7 shadow-2xl">
        <div className="flex items-center gap-3 mb-2">
          <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-amber-400/15 border border-amber-300/30 text-2xl">
            🏮
          </div>
          <div>
            <h1 className="text-2xl font-bold tracking-wide text-amber-100">回声里 · EchoLane</h1>
            <p className="text-xs text-amber-200/70">AI 活态住民驱动的社交关系网与轻娱乐微社区</p>
          </div>
        </div>

        <p className="mt-3 text-sm leading-relaxed text-slate-300">
          在这里，咖啡师阿哲、包租婆林姨、插画师小满和旧物商老周各自藏着秘密与恩怨。你的每句话都会在关系星图中激起涟漪，并在深夜酒馆《谁在说谎》牌桌上引爆。
        </p>

        <form onSubmit={handleSubmit} className="mt-5 space-y-4">
          <div>
            <label className="block text-xs font-medium text-amber-200/80 mb-1.5">你的街区昵称</label>
            <input
              type="text"
              value={nickname}
              onChange={(e) => setNickname(e.target.value)}
              maxLength={16}
              placeholder="输入昵称（例如：小林、阿宇）"
              className="w-full rounded-xl border border-slate-700 bg-[#0f1420] px-3.5 py-2.5 text-sm text-amber-50 outline-none focus:border-amber-400/70 transition"
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-amber-200/80 mb-1.5">选择住户形象</label>
            <div className="grid grid-cols-4 gap-2.5">
              {PLAYER_AVATARS.map((key) => {
                const st = AVATAR_STYLES[key];
                const active = avatarKey === key;
                return (
                  <button
                    type="button"
                    key={key}
                    onClick={() => setAvatarKey(key)}
                    className={`flex flex-col items-center gap-1 rounded-xl border p-2.5 transition cursor-pointer ${
                      active
                        ? "border-amber-400 bg-amber-400/15 shadow-sm shadow-amber-500/20"
                        : "border-slate-700/80 bg-[#0f1420]/70 hover:border-slate-500"
                    }`}
                  >
                    <span
                      className="flex h-9 w-9 items-center justify-center rounded-full text-lg"
                      style={{ backgroundColor: st.bg }}
                    >
                      {st.emoji}
                    </span>
                    <span className="text-[11px] text-slate-300">{st.label}</span>
                  </button>
                );
              })}
            </div>
          </div>

          <div>
            <label className="block text-xs font-medium text-amber-200/80 mb-1.5">
              选择兴趣标签（AI 局主会据此帮你和同频真人玩家牵线破冰）
            </label>
            <div className="flex flex-wrap gap-2">
              {BIO_TAG_OPTIONS.map((tag) => {
                const active = selectedTags.includes(tag);
                return (
                  <button
                    type="button"
                    key={tag}
                    onClick={() => toggleTag(tag)}
                    className={`rounded-full px-3 py-1 text-xs transition cursor-pointer border ${
                      active
                        ? "border-amber-400 bg-amber-400/20 text-amber-100"
                        : "border-slate-700 bg-[#0f1420] text-slate-400 hover:text-slate-200"
                    }`}
                  >
                    {active ? "✓ " : "+ "}
                    {tag}
                  </button>
                );
              })}
            </div>
          </div>

          {error && <p className="text-xs text-rose-400">{error}</p>}

          <button
            type="submit"
            disabled={loading}
            className="w-full flex items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-amber-500 to-orange-500 py-3 text-sm font-semibold text-slate-950 hover:from-amber-400 hover:to-orange-400 disabled:opacity-50 transition cursor-pointer shadow-lg shadow-amber-500/20"
          >
            <Sparkles className="h-4 w-4" />
            {loading ? "正在办理入住手续…" : "拎包入住回声里"}
          </button>
        </form>

        <div className="mt-4 flex items-center justify-between border-t border-slate-800 pt-3 text-[11px] text-slate-400">
          <span className="flex items-center gap-1">
            <Users className="h-3.5 w-3.5 text-emerald-400" />
            提示：再开一个标签页用新昵称登录，即可双人实时联机！
          </span>
          <span className="flex items-center gap-1 text-amber-300/80">
            <MapPin className="h-3.5 w-3.5" />4 据点 · 4 活态 NPC
          </span>
        </div>
      </div>
    </div>
  );
}
