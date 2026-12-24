/**
 * 16-bit Cozy Pixel-Art Town Renderer for EchoLane (回声里)
 * Virtual pixel resolution: 384 x 256 (24x16 tiles @ 16px/tile),
 * matching our 16x20 character sprites at exact 1:1 pixel density!
 */

import type { WorldPhase } from "../types";

export const VIRT_W = 384; // 24 * 16
export const VIRT_H = 256; // 16 * 16
export const VTILE = 16;

const mapCache = new Map<WorldPhase, HTMLCanvasElement>();

function r(ctx: CanvasRenderingContext2D, x: number, y: number, w: number, h: number, color: string) {
  ctx.fillStyle = color;
  ctx.fillRect(Math.round(x), Math.round(y), Math.round(w), Math.round(h));
}

function hash2d(x: number, y: number): number {
  const n = Math.sin(x * 127.1 + y * 311.7) * 43758.5453;
  return n - Math.floor(n);
}

interface PhasePalette {
  grassBase: string;
  grassDark: string;
  grassLight: string;
  roadBase: string;
  roadBrickA: string;
  roadBrickB: string;
  roadCurb: string;
  treeDark: string;
  treeMid: string;
  treeLight: string;
  windowGlow: string;
  lampGlow: string;
}

const PHASE_PALETTES: Record<WorldPhase, PhasePalette> = {
  morning: {
    grassBase: "#4C7049",
    grassDark: "#3C5C3D",
    grassLight: "#658C5A",
    roadBase: "#6E6A63",
    roadBrickA: "#7E7971",
    roadBrickB: "#625E57",
    roadCurb: "#A39B8B",
    treeDark: "#244732",
    treeMid: "#366945",
    treeLight: "#558F57",
    windowGlow: "#CFE7F5",
    lampGlow: "#FEF3C7",
  },
  evening: {
    grassBase: "#4E5B3E",
    grassDark: "#3B4733",
    grassLight: "#6E7549",
    roadBase: "#5E5351",
    roadBrickA: "#6E615E",
    roadBrickB: "#4F4544",
    roadCurb: "#9A8472",
    treeDark: "#293A2B",
    treeMid: "#435938",
    treeLight: "#7C7B48",
    windowGlow: "#FDE08D",
    lampGlow: "#FBBF24",
  },
  night: {
    grassBase: "#20333B",
    grassDark: "#17262E",
    grassLight: "#2C454D",
    roadBase: "#32374A",
    roadBrickA: "#3D4359",
    roadBrickB: "#282D3E",
    roadCurb: "#575E75",
    treeDark: "#112229",
    treeMid: "#1B363C",
    treeLight: "#294D50",
    windowGlow: "#FDE047",
    lampGlow: "#FBBF24",
  },
};

function drawPixelTree(ctx: CanvasRenderingContext2D, cx: number, cy: number, pal: PhasePalette) {
  // Ground shadow
  r(ctx, cx - 8, cy + 5, 16, 4, "rgba(0,0,0,0.28)");
  // Trunk
  r(ctx, cx - 2, cy + 1, 4, 6, "#5C3A21");
  r(ctx, cx - 1, cy + 1, 1, 5, "#7C5230");
  // Layered leafy pixel canopy
  r(ctx, cx - 7, cy - 8, 14, 10, pal.treeDark);
  r(ctx, cx - 9, cy - 5, 18, 6, pal.treeDark);
  r(ctx, cx - 6, cy - 9, 12, 8, pal.treeMid);
  r(ctx, cx - 8, cy - 6, 15, 5, pal.treeMid);
  // Highlight cluster top-left
  r(ctx, cx - 5, cy - 8, 6, 3, pal.treeLight);
  r(ctx, cx - 7, cy - 5, 4, 2, pal.treeLight);
  r(ctx, cx + 2, cy - 7, 3, 2, pal.treeLight);
}

function drawStreetLamp(ctx: CanvasRenderingContext2D, x: number, y: number, pal: PhasePalette, lit: boolean) {
  r(ctx, x - 2, y + 6, 5, 2, "rgba(0,0,0,0.35)");
  r(ctx, x - 1, y - 6, 2, 13, "#27272A");
  r(ctx, x - 2, y + 5, 4, 2, "#3F3F46");
  // Lantern head
  r(ctx, x - 3, y - 9, 6, 1, "#18181B");
  r(ctx, x - 2, y - 8, 4, 4, lit ? pal.lampGlow : "#94A3B8");
  r(ctx, x - 1, y - 7, 2, 2, lit ? "#FFFBEB" : "#E2E8F0");
  r(ctx, x - 2, y - 4, 4, 1, "#27272A");
}

function drawShingledRoof(
  ctx: CanvasRenderingContext2D,
  x: number,
  y: number,
  w: number,
  h: number,
  base: string,
  dark: string,
  light: string
) {
  r(ctx, x, y, w, h, dark);
  r(ctx, x + 1, y + 1, w - 2, h - 2, base);
  // Shingle rows
  for (let row = 0; row < h - 3; row += 4) {
    const offset = (row / 4) % 2 === 0 ? 0 : 4;
    for (let col = offset; col < w - 3; col += 8) {
      r(ctx, x + 1 + col, y + 2 + row, 6, 1, light);
      r(ctx, x + 1 + col, y + 4 + row, 7, 1, dark);
    }
  }
  // Eaves trim
  r(ctx, x - 1, y + h - 2, w + 2, 2, "#1E161A");
}

function drawCafeBuilding(ctx: CanvasRenderingContext2D, pal: PhasePalette) {
  // tiles (2,1) w=7, h=5 => px (32,16) size 112x80
  const x = 32, y = 16, w = 112, h = 80;
  // Drop shadow
  r(ctx, x + 3, y + 4, w, h, "rgba(0,0,0,0.3)");
  // Outer walls
  r(ctx, x, y, w, h, "#231915");
  // Cozy warm oak wood plank floor inside cutaway (y+28..y+78)
  r(ctx, x + 2, y + 26, w - 4, h - 28, "#4A3425");
  for (let py = y + 28; py < y + h - 3; py += 5) {
    r(ctx, x + 2, py, w - 4, 1, "#3A271B");
  }
  // Back interior wall strip
  r(ctx, x + 2, y + 24, w - 4, 10, "#6B4C35");
  // Espresso bar counter (top-left interior)
  r(ctx, x + 6, y + 28, 40, 10, "#8B5A3C");
  r(ctx, x + 6, y + 28, 40, 2, "#D6B588"); // marble top
  // Tiny shiny espresso machine
  r(ctx, x + 12, y + 22, 10, 7, "#94A3B8");
  r(ctx, x + 14, y + 24, 6, 3, "#1E293B");
  r(ctx, x + 26, y + 25, 4, 3, "#FFFDF7"); // pastry dome
  // Two round café tables
  for (const [tx, ty] of [[x + 76, y + 42], [x + 92, y + 60]]) {
    r(ctx, tx - 5, ty - 3, 10, 6, "#A6754D");
    r(ctx, tx - 4, ty - 2, 8, 4, "#C7966B");
    r(ctx, tx - 1, ty - 1, 2, 2, "#FFFBEB"); // tiny coffee cup
  }
  // Potted plant corner
  r(ctx, x + 98, y + 27, 6, 6, "#9A3412");
  r(ctx, x + 97, y + 22, 8, 6, "#16A34A");
  r(ctx, x + 99, y + 20, 4, 3, "#4ADE80");

  // Pitched shingled café roof (top section y..y+22)
  drawShingledRoof(ctx, x - 2, y - 2, w + 4, 21, "#9A3412", "#6C200C", "#C2410C");
  // Chimney top-right
  r(ctx, x + 88, y - 7, 10, 9, "#7C2D12");
  r(ctx, x + 87, y - 8, 12, 2, "#431407");

  // Striped red-and-cream café awning across facade
  for (let ax = x + 2; ax < x + w - 4; ax += 8) {
    r(ctx, ax, y + 18, 4, 6, "#DC2626");
    r(ctx, ax + 4, y + 18, 4, 6, "#FEF3C7");
  }
  // Glowing front windows on facade wall
  r(ctx, x + 10, y + 10, 18, 7, "#2B1810");
  r(ctx, x + 11, y + 11, 16, 5, pal.windowGlow);
  r(ctx, x + 84, y + 10, 18, 7, "#2B1810");
  r(ctx, x + 85, y + 11, 16, 5, pal.windowGlow);

  // Wooden door opening & warm welcome mat at door (tile 5, 6 => px 80, 96)
  r(ctx, x + 40, y + h - 3, 16, 5, "#D97706");
  r(ctx, x + 42, y + h - 2, 12, 3, "#F59E0B");
}

function drawTavernBuilding(ctx: CanvasRenderingContext2D, pal: PhasePalette) {
  // tiles (15,1) w=7, h=5 => px (240,16) size 112x80
  const x = 240, y = 16, w = 112, h = 80;
  r(ctx, x + 3, y + 4, w, h, "rgba(0,0,0,0.32)");
  r(ctx, x, y, w, h, "#1B1528");
  // Checkered cozy game-parlor floor
  for (let py = y + 24; py < y + h - 2; py += 8) {
    for (let px = x + 2; px < x + w - 2; px += 8) {
      const even = ((px - x) / 8 + (py - y) / 8) % 2 === 0;
      r(ctx, px, py, Math.min(8, x + w - 2 - px), Math.min(8, y + h - 2 - py), even ? "#332947" : "#282038");
    }
  }
  // Back shelf with boardgame boxes
  r(ctx, x + 2, y + 22, w - 4, 10, "#43335E");
  r(ctx, x + 8, y + 24, 8, 5, "#F43F5E");
  r(ctx, x + 18, y + 24, 8, 5, "#F59E0B");
  r(ctx, x + 28, y + 24, 8, 5, "#38BDF8");
  r(ctx, x + 82, y + 24, 10, 5, "#4ADE80");

  // Central green-felt poker/boardgame table!
  r(ctx, x + 36, y + 46, 40, 20, "#5C3A21");
  r(ctx, x + 38, y + 48, 36, 16, "#15803D");
  r(ctx, x + 40, y + 50, 32, 12, "#16A34A");
  // Tiny cards on table
  r(ctx, x + 52, y + 54, 4, 5, "#FFFBEB");
  r(ctx, x + 58, y + 53, 4, 5, "#FEF08A");

  // Deep violet tiled roof
  drawShingledRoof(ctx, x - 2, y - 2, w + 4, 22, "#5B21B6", "#3B0764", "#7C3AED");

  // Warm fairy lights & neon pixel trim along eaves
  const bulbColors = ["#FDE047", "#F472B6", "#38BDF8", "#FDE047", "#C084FC"];
  for (let i = 0; i < 13; i++) {
    r(ctx, x + 6 + i * 8, y + 19, 3, 2, bulbColors[i % bulbColors.length]);
  }
  // Glowing stained-glass windows
  r(ctx, x + 10, y + 9, 18, 8, "#1E1038");
  r(ctx, x + 11, y + 10, 16, 6, pal.windowGlow);
  r(ctx, x + 84, y + 9, 18, 8, "#1E1038");
  r(ctx, x + 85, y + 10, 16, 6, pal.windowGlow);

  // Entrance carpet at (18, 6 => px 288, 96)
  r(ctx, x + 40, y + h - 3, 16, 5, "#9333EA");
  r(ctx, x + 42, y + h - 2, 12, 3, "#C084FC");
}

function drawShopBuilding(ctx: CanvasRenderingContext2D, pal: PhasePalette) {
  // tiles (2,10) w=7, h=5 => px (32,160) size 112x80
  const x = 32, y = 160, w = 112, h = 80;
  r(ctx, x + 3, y + 4, w, h, "rgba(0,0,0,0.32)");
  r(ctx, x, y, w, h, "#142224");
  // Vintage wood floor
  r(ctx, x + 2, y + 22, w - 4, h - 24, "#3A332A");
  for (let px = x + 6; px < x + w - 4; px += 8) {
    r(ctx, px, y + 22, 1, h - 24, "#2B251F");
  }
  // Antique wooden curio cabinets along back
  r(ctx, x + 6, y + 24, 34, 10, "#5C4033");
  r(ctx, x + 10, y + 26, 5, 5, "#FBBF24"); // brass antique
  r(ctx, x + 18, y + 26, 6, 5, "#38BDF8"); // blue porcelain vase
  r(ctx, x + 28, y + 26, 8, 5, "#CBD5E1"); // 16mm film projector silhouette!
  // Tea table right corner
  r(ctx, x + 80, y + 54, 18, 12, "#6D4C3D");
  r(ctx, x + 86, y + 58, 4, 4, "#86EFAC"); // teapot

  // Traditional slate-teal tiled roof
  drawShingledRoof(ctx, x - 2, y - 2, w + 4, 21, "#0F766E", "#134E4A", "#14B8A6");
  // Hanging red & gold pixel lanterns!
  for (const lx of [x + 14, x + w - 18]) {
    r(ctx, lx + 2, y + 17, 1, 3, "#FDE047");
    r(ctx, lx, y + 20, 5, 6, "#DC2626");
    r(ctx, lx + 1, y + 21, 3, 4, "#F97316");
    r(ctx, lx + 1, y + 19, 3, 1, "#FBBF24");
    r(ctx, lx + 1, y + 26, 3, 1, "#FBBF24");
  }
  // Warm paper-screen windows
  r(ctx, x + 26, y + 10, 14, 7, "#134E4A");
  r(ctx, x + 27, y + 11, 12, 5, pal.windowGlow);
  r(ctx, x + 72, y + 10, 14, 7, "#134E4A");
  r(ctx, x + 73, y + 11, 12, 5, pal.windowGlow);

  // North entrance mat facing road (door tile 5, 10 => px 80, 160)
  r(ctx, x + 40, y - 3, 16, 4, "#0D9488");
  r(ctx, x + 42, y - 2, 12, 2, "#5EEAD4");
}

function drawPlazaSquare(ctx: CanvasRenderingContext2D) {
  // tiles (14,10) w=8, h=5 => px (224,160) size 128x80
  const x = 224, y = 160, w = 128, h = 80;
  // Stone plaza border
  r(ctx, x, y, w, h, "#57534E");
  r(ctx, x + 2, y + 2, w - 4, h - 4, "#78716C");
  // Warm sandstone plaza pavers
  for (let py = y + 4; py < y + h - 4; py += 8) {
    for (let px = x + 4; px < x + w - 4; px += 12) {
      const shade = hash2d(px, py) > 0.5 ? "#8C8275" : "#7E756A";
      r(ctx, px, py, Math.min(10, x + w - 4 - px), Math.min(6, y + h - 4 - py), shade);
    }
  }

  // Handcrafted Wooden Noticeboard (回声早报 & 夜猫子漫画!) top-center of plaza
  const bx = x + 42, by = y + 8;
  r(ctx, bx + 4, by + 18, 3, 8, "#451A03"); // left post
  r(ctx, bx + 37, by + 18, 3, 8, "#451A03"); // right post
  r(ctx, bx - 2, by - 2, 48, 5, "#78350F"); // tiny pitched awning roof
  r(ctx, bx, by + 3, 44, 17, "#92400E"); // frame
  r(ctx, bx + 2, by + 5, 40, 13, "#D6B588"); // corkboard
  // Tiny pinned newspaper & comic notes!
  r(ctx, bx + 5, by + 7, 10, 9, "#FFFBEB"); // 回声早报
  r(ctx, bx + 6, by + 8, 8, 2, "#DC2626"); // red masthead
  r(ctx, bx + 18, by + 7, 9, 8, "#FEF08A"); // comic strip
  r(ctx, bx + 29, by + 8, 10, 7, "#E0F2FE"); // community flyer

  // Two cozy wooden park benches
  for (const [benchX, benchY] of [[x + 10, y + 58], [x + 92, y + 58]]) {
    r(ctx, benchX, benchY + 2, 24, 7, "#78350F");
    r(ctx, benchX + 1, benchY, 22, 3, "#B45309");
    r(ctx, benchX + 1, benchY + 4, 22, 2, "#92400E");
  }

  // Flower planters on corners
  for (const [fx, fy] of [[x + 8, y + 10], [x + 106, y + 10]]) {
    r(ctx, fx, fy + 4, 14, 6, "#7C2D12");
    r(ctx, fx + 1, fy + 1, 12, 4, "#15803D");
    r(ctx, fx + 3, fy, 2, 2, "#F43F5E");
    r(ctx, fx + 7, fy + 1, 2, 2, "#FDE047");
    r(ctx, fx + 10, fy, 2, 2, "#F472B6");
  }
}

function buildStaticTownCanvas(phase: WorldPhase): HTMLCanvasElement {
  const c = document.createElement("canvas");
  c.width = VIRT_W;
  c.height = VIRT_H;
  const ctx = c.getContext("2d")!;
  ctx.imageSmoothingEnabled = false;

  const pal = PHASE_PALETTES[phase];

  // 1. Textured Pixel Grass Ground
  r(ctx, 0, 0, VIRT_W, VIRT_H, pal.grassBase);
  for (let gy = 0; gy < VIRT_H; gy += 4) {
    for (let gx = 0; gx < VIRT_W; gx += 4) {
      const h = hash2d(gx, gy);
      if (h > 0.82) r(ctx, gx, gy, 2, 1, pal.grassLight);
      else if (h < 0.16) r(ctx, gx, gy, 2, 2, pal.grassDark);
      else if (h > 0.78 && h < 0.80) {
        // Tiny pixel wildflower
        r(ctx, gx, gy, 1, 1, phase === "night" ? "#93C5FD" : "#FEF08A");
      }
    }
  }

  // 2. Cobblestone Main Street (y = 7..9 => py 112..144) & Side Connectors (x = 4.5..5.5 & 17.5..18.5)
  const drawCobbleStrip = (sx: number, sy: number, sw: number, sh: number) => {
    r(ctx, sx, sy, sw, sh, pal.roadBase);
    for (let py = sy + 1; py < sy + sh - 2; py += 4) {
      const shift = ((py - sy) / 4) % 2 === 0 ? 0 : 4;
      for (let px = sx + shift; px < sx + sw - 2; px += 8) {
        const brickColor = hash2d(px, py) > 0.45 ? pal.roadBrickA : pal.roadBrickB;
        r(ctx, px, py, Math.min(6, sx + sw - px - 1), 3, brickColor);
      }
    }
  };

  // Main horizontal avenue
  r(ctx, 16, 110, 352, 36, pal.roadCurb);
  drawCobbleStrip(18, 112, 348, 32);

  // West & East north-south walkways to doorways
  r(ctx, 70, 92, 20, 72, pal.roadCurb);
  drawCobbleStrip(72, 94, 16, 68);
  r(ctx, 278, 92, 20, 72, pal.roadCurb);
  drawCobbleStrip(280, 94, 16, 68);

  // Central octagonal cobblestone fountain island at (12, 8 => px 192, 128)
  r(ctx, 174, 112, 36, 32, pal.roadCurb);
  r(ctx, 176, 114, 32, 28, pal.roadBrickA);
  // Stone fountain basin
  r(ctx, 182, 120, 20, 16, "#475569");
  r(ctx, 184, 122, 16, 12, "#0EA5E9");
  r(ctx, 186, 123, 12, 10, "#38BDF8");
  r(ctx, 190, 125, 4, 6, "#94A3B8"); // central spout pillar

  // 3. Four Architectural Venues
  drawCafeBuilding(ctx, pal);
  drawTavernBuilding(ctx, pal);
  drawShopBuilding(ctx, pal);
  drawPlazaSquare(ctx);

  // 4. Pixel Trees & Bushes framing the neighborhood
  const treeCoords = [
    [14, 36],
    [14, 84],
    [14, 182],
    [14, 232],
    [164, 34],
    [220, 34],
    [164, 78],
    [220, 78],
    [176, 214],
    [368, 38],
    [368, 86],
    [368, 180],
    [368, 232],
  ];
  for (const [tx, ty] of treeCoords) {
    drawPixelTree(ctx, tx, ty, pal);
  }

  // 5. Four Vintage Streetlamps along the avenue
  const lit = phase !== "morning";
  const lamps = [
    [152, 107],
    [232, 107],
    [152, 146],
    [232, 146],
  ];
  for (const [lx, ly] of lamps) {
    drawStreetLamp(ctx, lx, ly, pal, lit);
  }

  return c;
}

export function getStaticPixelTown(phase: WorldPhase): HTMLCanvasElement {
  let cached = mapCache.get(phase);
  if (!cached) {
    cached = buildStaticTownCanvas(phase);
    mapCache.set(phase, cached);
  }
  return cached;
}
