export interface AvatarStyle {
  bg: string;
  ring: string;
  emoji: string;
  label: string;
}

export const AVATAR_STYLES: Record<string, AvatarStyle> = {
  azhe: { bg: "#B45309", ring: "#FBBF24", emoji: "☕", label: "咖啡主理人" },
  linyi: { bg: "#BE185D", ring: "#F472B6", emoji: "🔑", label: "包租婆情报王" },
  xiaoman: { bg: "#4F46E5", ring: "#818CF8", emoji: "🎨", label: "社恐插画师" },
  laozhou: { bg: "#0F766E", ring: "#2DD4BF", emoji: "🏮", label: "旧物掮客" },
  player_amber: { bg: "#D97706", ring: "#FCD34D", emoji: "🦊", label: "暖橘旅人" },
  player_teal: { bg: "#0D9488", ring: "#5EEAD4", emoji: "🐱", label: "青瓷夜猫" },
  player_rose: { bg: "#E11D48", ring: "#FDA4AF", emoji: "🐰", label: "绯红剧迷" },
  player_indigo: { bg: "#4338CA", ring: "#A5B4FC", emoji: "🦉", label: "靛蓝推理客" },
};

export function getAvatarStyle(key: string): AvatarStyle {
  return AVATAR_STYLES[key] ?? AVATAR_STYLES.player_amber;
}

export const MOOD_META: Record<string, { icon: string; label: string; color: string }> = {
  calm: { icon: "😌", label: "平静", color: "text-slate-300" },
  happy: { icon: "😊", label: "开心", color: "text-emerald-300" },
  excited: { icon: "🤩", label: "兴奋", color: "text-amber-300" },
  annoyed: { icon: "😠", label: "烦躁", color: "text-rose-400" },
  suspicious: { icon: "🤨", label: "警惕", color: "text-orange-300" },
  hurt: { icon: "😔", label: "委屈", color: "text-indigo-300" },
};

export const NPC_QUICK_PROMPTS: Record<string, string[]> = {
  npc_azhe: [
    "听说你咖啡馆亏损，下周房租挺紧的？",
    "手冲美式太好喝了！支持你买放映机搞深夜电影夜！",
    "小满是不是画过你偷吃提拉米苏？",
  ],
  npc_linyi: [
    "林姨，我听说阿哲下周房租悬了，真的假的？",
    "街区里有没有同样喜欢复古电影的新邻居？帮我牵个线呗！",
    "林姨，公告栏那个「夜猫子」漫画你觉得是谁画的？",
  ],
  npc_xiaoman: [
    "你画的速写太好看了，晚上桌游局能罩着我吗？",
    "公告栏那个匿名画手「夜猫子」其实就是你吧？",
    "老周是不是总拿什么事压着你？",
  ],
  npc_laozhou: [
    "你店里那台复古胶片放映机怎么卖？阿哲可眼馋了",
    "听说你三年前当记者留了老街改造的秘密档案？",
    "我拿条阿哲的八卦，跟你换小满的秘密行不行？",
  ],
};
