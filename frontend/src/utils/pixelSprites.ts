/**
 * 16x20 16-bit Pixel-Art Character Sprite Engine for EchoLane (回声里)
 * Crisp nearest-neighbor offscreen sprites with idle/blink/walk frames,
 * directional flip, and character-specific accessories.
 */

export type SpriteFrame = "idle0" | "idle1" | "walkL" | "walkR";

interface CharacterPalette {
  outline: string;
  skin: string;
  skinShade: string;
  cheek: string;
  eye: string;
  hair: string;
  hairLight: string;
  shirt: string;
  shirtShade: string;
  accent: string;
  pants: string;
  shoe: string;
  prop1: string;
  prop2: string;
  hatType:
    | "none"
    | "messy"
    | "bun"
    | "headphones"
    | "glasses"
    | "beanie"
    | "cat_hood"
    | "beret"
    | "detective";
  propType: "coffee" | "keys" | "sketchbook" | "teacup" | "scarf" | "none";
}

const PALETTES: Record<string, CharacterPalette> = {
  azhe: {
    outline: "#1B1520",
    skin: "#F7D3B5",
    skinShade: "#E0AE89",
    cheek: "#F29C94",
    eye: "#1F1A24",
    hair: "#3B2314",
    hairLight: "#6E4427",
    shirt: "#F1E8D8",
    shirtShade: "#5C341E", // barista apron
    accent: "#D97706",
    pants: "#2C3545",
    shoe: "#3F2618",
    prop1: "#FFFDF7", // coffee cup
    prop2: "#D1D5DB", // steam
    hatType: "messy",
    propType: "coffee",
  },
  linyi: {
    outline: "#1B1520",
    skin: "#F6CEB0",
    skinShade: "#DDA782",
    cheek: "#F48A94",
    eye: "#221820",
    hair: "#5A2A22",
    hairLight: "#8F4A3B",
    shirt: "#BE185D",
    shirtShade: "#831843",
    accent: "#FBCFE8",
    pants: "#3B2C42",
    shoe: "#4C1D24",
    prop1: "#FBBF24", // gold keys
    prop2: "#FEF08A",
    hatType: "bun",
    propType: "keys",
  },
  xiaoman: {
    outline: "#191626",
    skin: "#FCE0CC",
    skinShade: "#E5B89B",
    cheek: "#F8A5B8",
    eye: "#1E1B4B",
    hair: "#1E1B4B",
    hairLight: "#4338CA",
    shirt: "#7C3AED",
    shirtShade: "#5B21B6",
    accent: "#2DD4BF", // mint headphones
    pants: "#1F2937",
    shoe: "#312E81",
    prop1: "#FEF3C7", // sketchbook
    prop2: "#F59E0B",
    hatType: "headphones",
    propType: "sketchbook",
  },
  laozhou: {
    outline: "#181C24",
    skin: "#EFC5A1",
    skinShade: "#D19E77",
    cheek: "#E39B84",
    eye: "#1E293B",
    hair: "#475569",
    hairLight: "#CBD5E1", // silver streaks
    shirt: "#0F766E",
    shirtShade: "#115E59",
    accent: "#FDE047", // glasses + gold frog buttons
    pants: "#1E293B",
    shoe: "#292524",
    prop1: "#D97706", // antique tea/fan
    prop2: "#FDE68A",
    hatType: "glasses",
    propType: "teacup",
  },
  player_amber: {
    outline: "#1A1520",
    skin: "#F9D6B8",
    skinShade: "#DFAC86",
    cheek: "#F49A9A",
    eye: "#1E1B24",
    hair: "#5C3A21",
    hairLight: "#8B5A2B",
    shirt: "#D97706",
    shirtShade: "#92400E",
    accent: "#FEF3C7", // beanie & scarf
    pants: "#334155",
    shoe: "#451A03",
    prop1: "#FBBF24",
    prop2: "#FEF08A",
    hatType: "beanie",
    propType: "scarf",
  },
  player_teal: {
    outline: "#161B24",
    skin: "#FCE0C8",
    skinShade: "#E2B694",
    cheek: "#F8A5B0",
    eye: "#132A2E",
    hair: "#1F2937",
    hairLight: "#4B5563",
    shirt: "#0D9488",
    shirtShade: "#115E59",
    accent: "#5EEAD4", // cat ear hoodie
    pants: "#1E293B",
    shoe: "#F8FAFC",
    prop1: "#5EEAD4",
    prop2: "#CCFBF1",
    hatType: "cat_hood",
    propType: "none",
  },
  player_rose: {
    outline: "#1D1522",
    skin: "#FDE2CE",
    skinShade: "#E6B99B",
    cheek: "#FB8DA0",
    eye: "#2A1829",
    hair: "#A16207",
    hairLight: "#EAB308",
    shirt: "#F5EFE6",
    shirtShade: "#D6CFC2",
    accent: "#E11D48", // crimson beret + scarf
    pants: "#3F2E3E",
    shoe: "#881337",
    prop1: "#E11D48",
    prop2: "#FDA4AF",
    hatType: "beret",
    propType: "scarf",
  },
  player_indigo: {
    outline: "#151828",
    skin: "#F6D2B4",
    skinShade: "#DDA883",
    cheek: "#F09B96",
    eye: "#1E1B4B",
    hair: "#27272A",
    hairLight: "#52525B",
    shirt: "#B48352", // camel detective coat
    shirtShade: "#855D35",
    accent: "#4338CA", // indigo cap
    pants: "#1E293B",
    shoe: "#27272A",
    prop1: "#818CF8",
    prop2: "#E0E7FF",
    hatType: "detective",
    propType: "scarf",
  },
};

export const SPRITE_W = 16;
export const SPRITE_H = 20;

const spriteCache = new Map<string, HTMLCanvasElement>();
const portraitUrlCache = new Map<string, string>();

function px(ctx: CanvasRenderingContext2D, x: number, y: number, color: string, w = 1, h = 1) {
  ctx.fillStyle = color;
  ctx.fillRect(x, y, w, h);
}

function buildSpriteCanvas(avatarKey: string, frame: SpriteFrame, flipX: boolean): HTMLCanvasElement {
  const p = PALETTES[avatarKey] ?? PALETTES.player_amber;
  const c = document.createElement("canvas");
  c.width = SPRITE_W;
  c.height = SPRITE_H;
  const ctx = c.getContext("2d")!;
  ctx.imageSmoothingEnabled = false;

  const isBlink = frame === "idle1";
  const isWalkL = frame === "walkL";
  const isWalkR = frame === "walkR";
  const bob = isWalkL || isWalkR ? -1 : 0;

  // --- 1. Head & Hair silhouette (y = 2..11) ---
  // Outer hair outline
  px(ctx, 4, 2 + bob, p.outline, 8, 1);
  px(ctx, 3, 3 + bob, p.outline, 10, 7);
  px(ctx, 4, 10 + bob, p.outline, 8, 1);

  // Hair fill
  px(ctx, 4, 3 + bob, p.hair, 8, 4);
  px(ctx, 4, 3 + bob, p.hairLight, 3, 1);
  px(ctx, 5, 4 + bob, p.hairLight, 2, 1);
  // Sideburns
  px(ctx, 4, 6 + bob, p.hair, 1, 3);
  px(ctx, 11, 6 + bob, p.hair, 1, 3);

  // Face skin
  px(ctx, 5, 6 + bob, p.skin, 6, 4);
  px(ctx, 5, 9 + bob, p.skinShade, 6, 1);

  // Bangs over forehead
  px(ctx, 5, 5 + bob, p.hair, 6, 1);
  px(ctx, 6, 6 + bob, p.hair, 1, 1);
  px(ctx, 9, 6 + bob, p.hair, 1, 1);

  // Eyes (blink on idle1)
  if (isBlink) {
    px(ctx, 6, 8 + bob, p.eye, 1, 1);
    px(ctx, 9, 8 + bob, p.eye, 1, 1);
  } else {
    px(ctx, 6, 7 + bob, p.eye, 1, 2);
    px(ctx, 9, 7 + bob, p.eye, 1, 2);
  }
  // Rosy cheeks
  px(ctx, 5, 8 + bob, p.cheek, 1, 1);
  px(ctx, 10, 8 + bob, p.cheek, 1, 1);

  // --- 2. Hat / Head Accessories ---
  if (p.hatType === "messy") {
    px(ctx, 5, 1 + bob, p.outline, 2, 1);
    px(ctx, 9, 1 + bob, p.outline, 2, 1);
    px(ctx, 6, 2 + bob, p.hairLight, 2, 1);
  } else if (p.hatType === "bun") {
    px(ctx, 6, 0 + bob, p.outline, 4, 2);
    px(ctx, 7, 1 + bob, p.hair, 2, 1);
    px(ctx, 10, 4 + bob, p.accent, 1, 1); // pearl clip
  } else if (p.hatType === "headphones") {
    px(ctx, 4, 1 + bob, p.accent, 8, 1);
    px(ctx, 2, 6 + bob, p.outline, 2, 3);
    px(ctx, 12, 6 + bob, p.outline, 2, 3);
    px(ctx, 3, 6 + bob, p.accent, 1, 3);
    px(ctx, 12, 6 + bob, p.accent, 1, 3);
  } else if (p.hatType === "glasses") {
    px(ctx, 5, 7 + bob, p.accent, 3, 2);
    px(ctx, 8, 7 + bob, p.accent, 3, 2);
    px(ctx, 6, 7 + bob, p.eye, 1, 2);
    px(ctx, 9, 7 + bob, p.eye, 1, 2);
    px(ctx, 7, 7 + bob, p.skin, 2, 1);
  } else if (p.hatType === "beanie") {
    px(ctx, 7, 0 + bob, p.accent, 2, 1);
    px(ctx, 4, 1 + bob, p.shirt, 8, 3);
    px(ctx, 4, 4 + bob, p.accent, 8, 1);
  } else if (p.hatType === "cat_hood") {
    px(ctx, 3, 1 + bob, p.outline, 3, 2);
    px(ctx, 10, 1 + bob, p.outline, 3, 2);
    px(ctx, 4, 1 + bob, p.shirt, 2, 2);
    px(ctx, 10, 1 + bob, p.shirt, 2, 2);
    px(ctx, 4, 2 + bob, p.accent, 1, 1);
    px(ctx, 11, 2 + bob, p.accent, 1, 1);
    px(ctx, 4, 2 + bob, p.shirt, 8, 2);
  } else if (p.hatType === "beret") {
    px(ctx, 4, 1 + bob, p.accent, 9, 2);
    px(ctx, 3, 3 + bob, p.accent, 9, 1);
    px(ctx, 8, 0 + bob, p.outline, 1, 1);
  } else if (p.hatType === "detective") {
    px(ctx, 4, 1 + bob, p.accent, 8, 3);
    px(ctx, 3, 4 + bob, p.outline, 10, 1);
    px(ctx, 4, 3 + bob, p.prop1, 8, 1);
  }

  // --- 3. Torso & Outfit (y = 11..16) ---
  px(ctx, 3, 11 + bob, p.outline, 10, 6);
  px(ctx, 4, 11 + bob, p.shirt, 8, 5);
  px(ctx, 4, 14 + bob, p.shirtShade, 8, 2);

  if (avatarKey === "azhe") {
    // Barista apron front
    px(ctx, 5, 12 + bob, p.shirtShade, 6, 4);
    px(ctx, 6, 11 + bob, p.accent, 1, 2);
    px(ctx, 9, 11 + bob, p.accent, 1, 2);
  } else if (avatarKey === "linyi") {
    // Cardigan collar & buttons
    px(ctx, 7, 11 + bob, p.accent, 2, 5);
    px(ctx, 7, 13 + bob, p.prop1, 1, 1);
  } else if (avatarKey === "xiaoman") {
    // Hoodie kangaroo pocket
    px(ctx, 6, 14 + bob, "#C4B5FD", 4, 2);
  } else if (avatarKey === "laozhou") {
    // Mandarin vest gold frogs
    px(ctx, 7, 12 + bob, p.accent, 2, 1);
    px(ctx, 7, 14 + bob, p.accent, 2, 1);
  } else if (p.propType === "scarf") {
    px(ctx, 4, 11 + bob, p.accent, 8, 1);
    px(ctx, 9, 12 + bob, p.accent, 2, 2);
  }

  // Arms (swinging slightly during walk)
  const leftArmY = isWalkL ? 11 + bob : 12 + bob;
  const rightArmY = isWalkR ? 11 + bob : 12 + bob;
  px(ctx, 3, leftArmY, p.shirt, 1, 3);
  px(ctx, 3, leftArmY + 3, p.skin, 1, 1);
  px(ctx, 12, rightArmY, p.shirt, 1, 3);
  px(ctx, 12, rightArmY + 3, p.skin, 1, 1);

  // --- 4. Held Signature Props (right side) ---
  if (p.propType === "coffee") {
    px(ctx, 13, 13 + bob, p.prop1, 2, 2);
    px(ctx, 13, 11 + bob, p.prop2, 1, 1);
    px(ctx, 14, 10 + bob, p.prop2, 1, 1);
  } else if (p.propType === "keys") {
    px(ctx, 13, 14 + bob, p.prop1, 2, 2);
    px(ctx, 14, 13 + bob, p.prop2, 1, 1);
  } else if (p.propType === "sketchbook") {
    px(ctx, 12, 13 + bob, p.prop1, 3, 3);
    px(ctx, 13, 14 + bob, p.prop2, 1, 1);
  } else if (p.propType === "teacup") {
    px(ctx, 13, 13 + bob, p.prop1, 2, 2);
    px(ctx, 13, 12 + bob, p.prop2, 2, 1);
  }

  // --- 5. Legs & Shoes (y = 16..19) ---
  if (isWalkL) {
    // Left foot forward, right back
    px(ctx, 4, 16, p.pants, 3, 2);
    px(ctx, 4, 18, p.shoe, 3, 2);
    px(ctx, 9, 16, p.pants, 3, 1);
    px(ctx, 9, 17, p.shoe, 3, 2);
  } else if (isWalkR) {
    px(ctx, 4, 16, p.pants, 3, 1);
    px(ctx, 4, 17, p.shoe, 3, 2);
    px(ctx, 9, 16, p.pants, 3, 2);
    px(ctx, 9, 18, p.shoe, 3, 2);
  } else {
    px(ctx, 5, 17, p.pants, 2, 1);
    px(ctx, 9, 17, p.pants, 2, 1);
    px(ctx, 4, 18, p.shoe, 3, 2);
    px(ctx, 9, 18, p.shoe, 3, 2);
  }

  if (!flipX) return c;

  const flipped = document.createElement("canvas");
  flipped.width = SPRITE_W;
  flipped.height = SPRITE_H;
  const fctx = flipped.getContext("2d")!;
  fctx.imageSmoothingEnabled = false;
  fctx.translate(SPRITE_W, 0);
  fctx.scale(-1, 1);
  fctx.drawImage(c, 0, 0);
  return flipped;
}

export function getPixelSprite(
  avatarKey: string,
  frame: SpriteFrame = "idle0",
  flipX = false
): HTMLCanvasElement {
  const key = `${avatarKey}_${frame}_${flipX ? "L" : "R"}`;
  let cached = spriteCache.get(key);
  if (!cached) {
    cached = buildSpriteCanvas(avatarKey, frame, flipX);
    spriteCache.set(key, cached);
  }
  return cached;
}

/** Returns a crisp upscaled 64x64 pixel-art portrait data URL (great for Cytoscape nodes & <img> tags). */
export function getPixelPortraitUrl(avatarKey: string): string {
  const cached = portraitUrlCache.get(avatarKey);
  if (cached) return cached;

  const sprite = getPixelSprite(avatarKey, "idle0", false);
  const out = document.createElement("canvas");
  out.width = 64;
  out.height = 64;
  const ctx = out.getContext("2d")!;
  ctx.imageSmoothingEnabled = false;
  // Draw character centered slightly zoomed to show head + upper outfit cleanly
  ctx.drawImage(sprite, 0, 0, SPRITE_W, 18, 6, 4, 52, 58);
  const url = out.toDataURL("image/png");
  portraitUrlCache.set(avatarKey, url);
  return url;
}
