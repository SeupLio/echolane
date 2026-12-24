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

export type PromptCategory = "all" | "warm" | "probe" | "drama" | "game";

export interface QuickPromptItem {
  category: Exclude<PromptCategory, "all">;
  badge: string;
  text: string;
}

export const NPC_QUICK_PROMPTS: Record<string, QuickPromptItem[]> = {
  npc_azhe: [
    { category: "warm", badge: "❤️ 夸赞", text: "你这杯手冲美式拉花绝了，街区最有品味的店！" },
    { category: "warm", badge: "🤝 帮扶", text: "我想帮你宣传失眠咖啡馆，顺便支持你买放映机搞深夜电影夜！" },
    { category: "warm", badge: "🕊️ 破冰解结", text: "悄悄告诉你，林姨其实把双倍报价的连锁奶茶店推掉了，一直暗中护着你呢！" },
    { category: "probe", badge: "🕵️ 打探", text: "听说你咖啡馆连续亏损，下周房租挺紧的？" },
    { category: "probe", badge: "🕵️ 追问", text: "老周那台复古胶片放映机你打算怎么谈价？" },
    { category: "drama", badge: "🔥 调侃", text: "小满是不是把你打烊偷吃三块提拉米苏画进漫画啦？" },
    { category: "drama", badge: "🔥 试探", text: "你平时和小满在角落聊那么多，知道她藏着什么秘密吗？" },
    { category: "game", badge: "🎲 约局", text: "今晚桌游吧的《谁在说谎》和《偏见传话筒》咱俩组个同盟？" },
  ],
  npc_linyi: [
    { category: "warm", badge: "❤️ 顺毛", text: "林姨你今天气色真年轻，整条街就数你最热心肠！" },
    { category: "warm", badge: "🤝 牵线", text: "林姨，街区里有没有同样喜欢复古电影的新邻居？帮我牵个线呗！" },
    { category: "probe", badge: "🕵️ 套话", text: "林姨，我听说阿哲下周房租悬了，真的假的？" },
    { category: "probe", badge: "🕵️ 揭秘", text: "我听说你悄悄拒掉了高价抢租的连锁奶茶店，其实舍不得赶阿哲走吧？" },
    { category: "probe", badge: "🕵️ 打听", text: "旧物铺老周平时神秘兮兮的，他以前到底是干嘛的？" },
    { category: "drama", badge: "🔥 放料", text: "林姨给你爆个八卦，听说老周偷偷捏着小满的一个大秘密！" },
    { category: "drama", badge: "🔥 吃瓜", text: "公告栏那个「夜猫子」漫画把你画得可传神了，你猜是谁画的？" },
    { category: "game", badge: "🎲 约局", text: "晚上去老街桌游吧玩《偏见传话筒》呀，你肯定最拿手！" },
  ],
  npc_xiaoman: [
    { category: "warm", badge: "❤️ 欣赏", text: "你的速写线条好有故事感，改天能找你约一张像素头像吗？" },
    { category: "warm", badge: "🤝 护短", text: "别理老周那个老油条，他要是拿把柄欺负你我帮你怼回去！" },
    { category: "warm", badge: "💬 闲聊", text: "阿哲嘴上毒舌，其实每次都默默在咖啡馆给你留角落座位吧？" },
    { category: "probe", badge: "🕵️ 试探", text: "公告栏连载的匿名画手「夜猫子」，其实就是你吧？" },
    { category: "probe", badge: "🕵️ 打听", text: "老周好像总让你帮他修旧画，他到底拿什么压着你呀？" },
    { category: "drama", badge: "🔥 八卦", text: "哈哈哈听说你画了阿哲偷吃临期提拉米苏的草稿，能借我瞅一眼吗？" },
    { category: "drama", badge: "🔥 吐槽", text: "千万别把秘密告诉林姨，不然傍晚全街都会传出离谱版本！" },
    { category: "game", badge: "🎲 结盟", text: "今晚《谁在说谎》你当荷官，我给你发悄悄话你能罩着我吗？" },
  ],
  npc_laozhou: [
    { category: "warm", badge: "❤️ 敬茶", text: "老周这壶老茶香气真足，晚辈想跟你请教下回声里的江湖规矩。" },
    { category: "warm", badge: "🤝 交易", text: "我懂规矩不白听消息——我拿条阿哲的八卦，跟你换一条街区秘密！" },
    { category: "probe", badge: "🕵️ 谈价", text: "你橱窗那台复古胶片放映机怎么卖？阿哲可眼馋好久了。" },
    { category: "probe", badge: "🕵️ 深挖", text: "听说你三年前当调查记者，箱底锁着一份老街改造内幕档案？" },
    { category: "probe", badge: "🕵️ 试探", text: "你早就认出小满就是匿名画手「夜猫子」了吧？" },
    { category: "drama", badge: "🔥 拱火", text: "林姨刚才在广场还念叨怀疑你屋里卖假古董呢，你不去会会她？" },
    { category: "drama", badge: "🔥 合作", text: "今晚桌游吧咱俩联手搅浑水，看看谁最先露出马脚！" },
    { category: "game", badge: "🎲 约局", text: "老周，敢不敢来一局《偏见传话筒》，看谁最能把原话带偏？" },
  ],
};

export const GROUP_QUICK_PROMPTS: QuickPromptItem[] = [
  { category: "warm", badge: "👋 打招呼", text: "哈喽邻居！刚搬进回声里，原来你也喜欢这些呀！" },
  { category: "probe", badge: "🕵️ 对暗号", text: "你刚才跟阿哲或林姨聊出什么大瓜了吗？快交换下情报！" },
  { category: "game", badge: "🎲 喊开黑", text: "走呀！去老街桌游吧拼一桌《谁在说谎》，咱俩联手坑 NPC！" },
  { category: "game", badge: "📢 传话筒", text: "先来一局《偏见传话筒》热热身吧，看看林姨能把话传多离谱！" },
  { category: "drama", badge: "🔥 吐槽", text: "哈哈哈林姨也太热心了，咱俩以后就是回声里过命的同盟了！" },
];
