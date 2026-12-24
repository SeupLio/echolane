import { useMemo } from "react";
import { getPixelPortraitUrl } from "../../utils/pixelSprites";
import { getAvatarStyle } from "../../utils/avatars";

export function PixelAvatar({
  avatarKey,
  size = 36,
  className = "",
  ring = false,
}: {
  avatarKey: string;
  size?: number;
  className?: string;
  ring?: boolean;
}) {
  const url = useMemo(() => getPixelPortraitUrl(avatarKey), [avatarKey]);
  const st = getAvatarStyle(avatarKey);

  return (
    <div
      className={`inline-flex shrink-0 items-center justify-center overflow-hidden rounded-xl border ${className}`}
      style={{
        width: size,
        height: size,
        backgroundColor: `${st.bg}40`,
        borderColor: ring ? st.ring : "rgba(255,255,255,0.18)",
      }}
    >
      <img
        src={url}
        alt={avatarKey}
        draggable={false}
        className="h-full w-full object-contain"
        style={{ imageRendering: "pixelated" }}
      />
    </div>
  );
}
