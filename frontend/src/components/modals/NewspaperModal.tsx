import { X, MessageCircle } from "lucide-react";
import { useEchoStore } from "../../stores/useEchoStore";

export function NewspaperModal() {
  const { newspaper, showNewspaperModal, closeNewspaper, openDmWith } = useEchoStore();

  if (!showNewspaperModal || !newspaper) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 backdrop-blur-sm p-4">
      <div className="relative w-full max-w-xl rounded-2xl border-2 border-amber-900/40 bg-[#F6EFE2] text-[#231F1A] shadow-2xl overflow-hidden">
        {/* Vintage Newspaper Masthead */}
        <div className="border-b-2 border-[#231F1A] px-6 pt-5 pb-3 text-center">
          <div className="flex items-center justify-between text-[11px] uppercase tracking-widest text-[#6B5D4D] mb-1">
            <span>THE ECHOLANE DAILY</span>
            <span>第 {newspaper.day} 期 · 街角公告栏特刊</span>
          </div>
          <h1 className="font-editorial text-3xl font-black tracking-widest text-[#1B1713]">
            回 声 早 报
          </h1>
          <button
            onClick={closeNewspaper}
            className="absolute right-4 top-4 rounded-full p-1.5 text-[#5C4E3F] hover:bg-black/10 cursor-pointer"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        {/* Body */}
        <div className="px-6 py-5 space-y-4">
          <div>
            <span className="inline-block bg-[#B91C1C] px-2 py-0.5 text-[10px] font-bold text-white tracking-wider mb-1.5">
              头版头条
            </span>
            <h2 className="font-editorial text-xl font-bold leading-snug text-[#1B1713]">
              {newspaper.headline}
            </h2>
            <p className="mt-2.5 text-sm leading-relaxed text-[#352E27]">{newspaper.lead_story}</p>
          </div>

          <div className="border-t border-dashed border-[#A69580] pt-3.5">
            <h3 className="text-xs font-bold tracking-wider text-[#7C2D12] mb-2">📌 街坊耳语角</h3>
            <ul className="space-y-1.5 text-xs text-[#3D352C] list-disc list-inside">
              {newspaper.gossip_corner.map((g, i) => (
                <li key={i} className="leading-relaxed">
                  {g}
                </li>
              ))}
            </ul>
          </div>

          <div className="rounded-xl border border-[#C7B69E] bg-[#ECE2CE] p-3.5 flex items-center justify-between gap-3">
            <div>
              <div className="text-[10px] font-bold text-[#7C2D12]">💬 今日共享话题</div>
              <div className="text-xs text-[#2B241D] mt-0.5">{newspaper.daily_hot_topic}</div>
            </div>
            <button
              onClick={() => {
                closeNewspaper();
                void openDmWith("npc_azhe");
              }}
              className="shrink-0 flex items-center gap-1 rounded-lg bg-[#231F1A] px-3 py-1.5 text-xs font-medium text-[#F6EFE2] hover:bg-[#3A332B] cursor-pointer"
            >
              <MessageCircle className="h-3.5 w-3.5" /> 去找阿哲聊聊
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
