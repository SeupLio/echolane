import { useEffect, useRef, useState } from "react";
import { useEchoStore } from "../../stores/useEchoStore";
import { getAvatarStyle, MOOD_META } from "../../utils/avatars";
import type { Actor, LocationDef, WorldPhase } from "../../types";

const GRID_W = 24;
const GRID_H = 16;
const TILE = 32;
const CANVAS_W = GRID_W * TILE; // 768
const CANVAS_H = GRID_H * TILE; // 512

interface RenderPos {
  x: number;
  y: number;
  bobPhase: number;
}

const VENUE_STYLE: Record<
  string,
  { roof: string; wall: string; accent: string; sign: string; icon: string }
> = {
  cafe: { roof: "#7C2D12", wall: "#2B211B", accent: "#F59E0B", sign: "失眠咖啡馆", icon: "☕" },
  tavern: { roof: "#4C1D95", wall: "#1F1B2E", accent: "#C084FC", sign: "老街桌游吧", icon: "🎲" },
  shop: { roof: "#115E59", wall: "#18282A", accent: "#2DD4BF", sign: "旧物杂货铺", icon: "🏮" },
  plaza: { roof: "#78350F", wall: "#262320", accent: "#FCD34D", sign: "街角公告栏", icon: "🪧" },
};

function drawRoundedRect(
  ctx: CanvasRenderingContext2D,
  x: number,
  y: number,
  w: number,
  h: number,
  r: number
) {
  ctx.beginPath();
  ctx.roundRect(x, y, w, h, r);
}

export function TownCanvas() {
  const {
    locations,
    actors,
    me,
    phase,
    speechBubbles,
    moveMeToLocation,
    openDmWith,
    openOrStartGame,
    openNewspaper,
  } = useEchoStore();

  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const posMapRef = useRef<Record<string, RenderPos>>({});
  const hoverRef = useRef<{ actorId?: string; locId?: string }>({});
  const [hoveredTip, setHoveredTip] = useState<string>("");

  // Keep latest state in ref for 60fps requestAnimationFrame loop
  const stateRef = useRef({ locations, actors, me, phase, speechBubbles });
  stateRef.current = { locations, actors, me, phase, speechBubbles };

  useEffect(() => {
    let rafId = 0;
    let lastTs = performance.now();

    const render = (now: number) => {
      const dt = Math.min(0.05, (now - lastTs) / 1000);
      lastTs = now;

      const canvas = canvasRef.current;
      if (!canvas) {
        rafId = requestAnimationFrame(render);
        return;
      }
      const ctx = canvas.getContext("2d");
      if (!ctx) {
        rafId = requestAnimationFrame(render);
        return;
      }

      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      if (canvas.width !== CANVAS_W * dpr || canvas.height !== CANVAS_H * dpr) {
        canvas.width = CANVAS_W * dpr;
        canvas.height = CANVAS_H * dpr;
      }
      ctx.save();
      ctx.scale(dpr, dpr);

      const { locations: locs, actors: acts, me: self, phase: curPhase, speechBubbles: bubbles } =
        stateRef.current;

      // 1. Background ground (warm cobblestone & neighborhood turf)
      const bgGround =
        curPhase === "morning" ? "#262D3D" : curPhase === "evening" ? "#24202B" : "#131826";
      ctx.fillStyle = bgGround;
      ctx.fillRect(0, 0, CANVAS_W, CANVAS_H);

      // Subtle cobblestone grid texture
      ctx.strokeStyle = "rgba(255,255,255,0.03)";
      ctx.lineWidth = 1;
      for (let gx = 0; gx <= GRID_W; gx++) {
        ctx.beginPath();
        ctx.moveTo(gx * TILE, 0);
        ctx.lineTo(gx * TILE, CANVAS_H);
        ctx.stroke();
      }
      for (let gy = 0; gy <= GRID_H; gy++) {
        ctx.beginPath();
        ctx.moveTo(0, gy * TILE);
        ctx.lineTo(CANVAS_W, gy * TILE);
        ctx.stroke();
      }

      // 2. Main stone streets (horizontal y=7..9 and vertical connectors x=4.5..5.5 & 17.5..18.5)
      ctx.fillStyle = curPhase === "night" ? "#1E2436" : "#343B4F";
      drawRoundedRect(ctx, 1.5 * TILE, 7 * TILE, 21 * TILE, 2 * TILE, 12);
      ctx.fill();
      ctx.fillRect(4.4 * TILE, 5.5 * TILE, 1.2 * TILE, 5 * TILE);
      ctx.fillRect(17.4 * TILE, 5.5 * TILE, 1.2 * TILE, 5 * TILE);

      // Dashed street centerline
      ctx.strokeStyle = "rgba(242, 204, 143, 0.2)";
      ctx.setLineDash([8, 8]);
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(2 * TILE, 8 * TILE);
      ctx.lineTo(22 * TILE, 8 * TILE);
      ctx.stroke();
      ctx.setLineDash([]);

      // Central neighborhood fountain / lamp island at (12, 8)
      ctx.fillStyle = "#3B4258";
      ctx.beginPath();
      ctx.arc(12 * TILE, 8 * TILE, 20, 0, Math.PI * 2);
      ctx.fill();
      ctx.strokeStyle = "rgba(252, 211, 77, 0.5)";
      ctx.lineWidth = 2;
      ctx.stroke();
      ctx.fillStyle = "#FCD34D";
      ctx.beginPath();
      ctx.arc(12 * TILE, 8 * TILE, 5, 0, Math.PI * 2);
      ctx.fill();

      // Decorative trees along corners
      const trees = [
        [1, 2],
        [1, 13],
        [12, 2],
        [12, 13.5],
        [23, 3],
        [23, 13],
      ];
      for (const [tx, ty] of trees) {
        ctx.fillStyle = curPhase === "night" ? "#143832" : "#1F5E52";
        ctx.beginPath();
        ctx.arc(tx * TILE, ty * TILE, 13, 0, Math.PI * 2);
        ctx.fill();
        ctx.fillStyle = curPhase === "night" ? "#1D4D45" : "#2D7A6B";
        ctx.beginPath();
        ctx.arc(tx * TILE - 3, ty * TILE - 3, 9, 0, Math.PI * 2);
        ctx.fill();
      }

      // 3. Draw 4 architectural venues
      for (const loc of locs) {
        const vs = VENUE_STYLE[loc.id] ?? VENUE_STYLE.cafe;
        const rx = loc.rect.x * TILE;
        const ry = loc.rect.y * TILE;
        const rw = loc.rect.w * TILE;
        const rh = loc.rect.h * TILE;
        const isHover = hoverRef.current.locId === loc.id;

        // Soft drop shadow
        ctx.fillStyle = "rgba(0,0,0,0.34)";
        drawRoundedRect(ctx, rx + 4, ry + 6, rw, rh, 14);
        ctx.fill();

        // Building interior floor/wall
        ctx.fillStyle = vs.wall;
        drawRoundedRect(ctx, rx, ry, rw, rh, 14);
        ctx.fill();

        // Roof header band
        ctx.fillStyle = vs.roof;
        drawRoundedRect(ctx, rx, ry, rw, 34, 12);
        ctx.fill();

        // Border highlight
        ctx.strokeStyle = isHover ? "#FDE68A" : `${vs.accent}88`;
        ctx.lineWidth = isHover ? 2.5 : 1.5;
        drawRoundedRect(ctx, rx, ry, rw, rh, 14);
        ctx.stroke();

        // Warm lit windows on roof strip
        const winGlow = curPhase === "morning" ? "rgba(253, 230, 138, 0.35)" : "rgba(253, 224, 71, 0.85)";
        ctx.fillStyle = winGlow;
        for (let wx = rx + 14; wx < rx + rw - 18; wx += 34) {
          drawRoundedRect(ctx, wx, ry + 26, 18, 6, 2);
          ctx.fill();
        }

        // Venue title plate
        ctx.fillStyle = "#FEF3C7";
        ctx.font = "bold 13px 'PingFang SC', 'Microsoft YaHei', sans-serif";
        ctx.textAlign = "left";
        ctx.fillText(`${vs.icon} ${loc.name}`, rx + 12, ry + 21);

        // Resident count pill
        const hereCount = acts.filter((a) => a.location === loc.id).length;
        ctx.fillStyle = "rgba(0,0,0,0.38)";
        drawRoundedRect(ctx, rx + rw - 44, ry + 7, 34, 18, 9);
        ctx.fill();
        ctx.fillStyle = "#FDE68A";
        ctx.font = "11px sans-serif";
        ctx.textAlign = "center";
        ctx.fillText(`${hereCount}人`, rx + rw - 27, ry + 20);

        // Subtitle watermark inside floor
        ctx.fillStyle = "rgba(255,255,255,0.16)";
        ctx.font = "11px sans-serif";
        ctx.textAlign = "right";
        ctx.fillText(loc.subtitle, rx + rw - 10, ry + rh - 8);
      }

      // 4. Update & draw actors sorted by Y coordinate
      const sortedActors = [...acts].sort((a, b) => a.grid_y - b.grid_y);
      const nowMs = Date.now();

      for (const actor of sortedActors) {
        const targetX = actor.grid_x * TILE;
        const targetY = actor.grid_y * TILE;
        let rp = posMapRef.current[actor.id];
        if (!rp) {
          rp = { x: targetX, y: targetY, bobPhase: Math.random() * Math.PI * 2 };
          posMapRef.current[actor.id] = rp;
        }
        const dx = targetX - rp.x;
        const dy = targetY - rp.y;
        const dist = Math.hypot(dx, dy);
        if (dist > 1.5) {
          const step = Math.min(dist, 160 * dt);
          rp.x += (dx / dist) * step;
          rp.y += (dy / dist) * step;
          rp.bobPhase += dt * 14;
        } else {
          rp.x = targetX;
          rp.y = targetY;
          rp.bobPhase += dt * 2.5;
        }

        const bobY = dist > 2 ? Math.abs(Math.sin(rp.bobPhase)) * -5 : Math.sin(rp.bobPhase) * -1.4;
        const drawX = rp.x;
        const drawY = rp.y + bobY;
        const st = getAvatarStyle(actor.avatar_key);
        const isMe = self?.id === actor.id;
        const isHover = hoverRef.current.actorId === actor.id;

        // Ground shadow
        ctx.fillStyle = "rgba(0,0,0,0.4)";
        ctx.beginPath();
        ctx.ellipse(rp.x, rp.y + 15, 13, 5, 0, 0, Math.PI * 2);
        ctx.fill();

        // Highlight ring for self / hovered / human
        if (isMe || isHover) {
          ctx.strokeStyle = isMe ? "#FDE047" : "#38BDF8";
          ctx.lineWidth = 2.5;
          ctx.beginPath();
          ctx.arc(drawX, drawY, 20, 0, Math.PI * 2);
          ctx.stroke();
        }

        // Character avatar circle
        ctx.fillStyle = st.bg;
        ctx.beginPath();
        ctx.arc(drawX, drawY, 16, 0, Math.PI * 2);
        ctx.fill();
        ctx.strokeStyle = st.ring;
        ctx.lineWidth = 2;
        ctx.stroke();

        // Emoji character face
        ctx.font = "16px sans-serif";
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText(st.emoji, drawX, drawY + 1);
        ctx.textBaseline = "alphabetic";

        // Mood mini-badge on top-right
        const moodIcon = MOOD_META[actor.mood]?.icon ?? "😌";
        ctx.font = "11px sans-serif";
        ctx.fillText(moodIcon, drawX + 14, drawY - 11);

        // Name pill below character
        const label = isMe ? `${actor.name}(我)` : actor.name;
        ctx.font = "bold 11px 'PingFang SC', sans-serif";
        const tw = ctx.measureText(label).width + 12;
        ctx.fillStyle = actor.type === "human" ? "rgba(217, 119, 6, 0.9)" : "rgba(15, 20, 32, 0.88)";
        drawRoundedRect(ctx, drawX - tw / 2, rp.y + 18, tw, 17, 8);
        ctx.fill();
        ctx.fillStyle = "#FFFBEB";
        ctx.textAlign = "center";
        ctx.fillText(label, drawX, rp.y + 30);

        // Floating speech bubble if active
        const bubble = bubbles[actor.id];
        if (bubble && bubble.expiresAt > nowMs) {
          const text = bubble.text;
          ctx.font = "11px 'PingFang SC', sans-serif";
          const bw = Math.min(200, Math.max(70, ctx.measureText(text).width + 18));
          const bx = Math.max(8, Math.min(CANVAS_W - bw - 8, drawX - bw / 2));
          const by = Math.max(8, drawY - 46);
          ctx.fillStyle = "rgba(255, 251, 235, 0.96)";
          drawRoundedRect(ctx, bx, by, bw, 24, 9);
          ctx.fill();
          ctx.strokeStyle = "#F59E0B";
          ctx.lineWidth = 1.5;
          ctx.stroke();
          ctx.fillStyle = "#1E293B";
          ctx.textAlign = "center";
          ctx.fillText(text.slice(0, 18), bx + bw / 2, by + 16);
        }
      }

      // 5. Atmospheric Day / Evening / Night Lighting Overlay
      drawAtmosphereOverlay(ctx, curPhase);

      ctx.restore();
      rafId = requestAnimationFrame(render);
    };

    rafId = requestAnimationFrame(render);
    return () => cancelAnimationFrame(rafId);
  }, []);

  const hitTest = (clientX: number, clientY: number) => {
    const canvas = canvasRef.current;
    if (!canvas) return {};
    const rect = canvas.getBoundingClientRect();
    const x = ((clientX - rect.left) / rect.width) * CANVAS_W;
    const y = ((clientY - rect.top) / rect.height) * CANVAS_H;

    // Check actors first (higher priority)
    for (const a of actors) {
      const rp = posMapRef.current[a.id];
      const ax = rp ? rp.x : a.grid_x * TILE;
      const ay = rp ? rp.y : a.grid_y * TILE;
      if (Math.hypot(x - ax, y - ay) <= 22) {
        return { actor: a };
      }
    }
    // Then venues
    for (const loc of locations) {
      const rx = loc.rect.x * TILE;
      const ry = loc.rect.y * TILE;
      const rw = loc.rect.w * TILE;
      const rh = loc.rect.h * TILE;
      if (x >= rx && x <= rx + rw && y >= ry && y <= ry + rh) {
        return { location: loc };
      }
    }
    return {};
  };

  const handleMouseMove = (e: React.MouseEvent<HTMLCanvasElement>) => {
    const hit = hitTest(e.clientX, e.clientY);
    hoverRef.current = { actorId: hit.actor?.id, locId: hit.location?.id };
    if (hit.actor) {
      const a = hit.actor as Actor;
      setHoveredTip(
        a.id === me?.id
          ? `你正在：${a.current_activity}`
          : `点击与【${a.name}】搭话 · ${a.current_activity}`
      );
    } else if (hit.location) {
      const l = hit.location as LocationDef;
      setHoveredTip(`点击步行前往【${l.name}】(${l.subtitle})`);
    } else {
      setHoveredTip("");
    }
  };

  const handleClick = (e: React.MouseEvent<HTMLCanvasElement>) => {
    const hit = hitTest(e.clientX, e.clientY);
    if (hit.actor) {
      const a = hit.actor as Actor;
      if (a.id !== me?.id) {
        void openDmWith(a.id);
      }
      return;
    }
    if (hit.location) {
      const l = hit.location as LocationDef;
      moveMeToLocation(l.id);
      if (l.id === "plaza") {
        // Optional hint, don't force open modal on every walk
      }
    }
  };

  return (
    <div className="flex h-full flex-col justify-between p-3 gap-2.5">
      {/* Main Interactive Canvas */}
      <div className="relative flex-1 min-h-0 flex items-center justify-center rounded-2xl border border-amber-200/15 bg-[#0f1420] overflow-hidden shadow-inner">
        <canvas
          ref={canvasRef}
          onMouseMove={handleMouseMove}
          onMouseLeave={() => {
            hoverRef.current = {};
            setHoveredTip("");
          }}
          onClick={handleClick}
          className="max-h-full max-w-full object-contain cursor-pointer select-none"
          style={{ aspectRatio: `${CANVAS_W} / ${CANVAS_H}` }}
        />

        {hoveredTip && (
          <div className="pointer-events-none absolute top-3 left-1/2 -translate-x-1/2 rounded-full border border-amber-300/35 bg-[#121622]/90 px-3.5 py-1 text-xs text-amber-100 shadow-lg backdrop-blur">
            {hoveredTip}
          </div>
        )}
      </div>

      {/* Quick Venue Travel & Shortcuts Bar */}
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-amber-200/10 bg-[#151a28]/80 px-3 py-2">
        <div className="flex flex-wrap items-center gap-1.5">
          <span className="text-[11px] text-slate-400 mr-1">快捷漫步：</span>
          {locations.map((loc) => {
            const vs = VENUE_STYLE[loc.id] ?? VENUE_STYLE.cafe;
            const isHere = me?.location === loc.id;
            return (
              <button
                key={loc.id}
                onClick={() => moveMeToLocation(loc.id)}
                className={`rounded-lg border px-2.5 py-1 text-xs transition cursor-pointer ${
                  isHere
                    ? "border-amber-400 bg-amber-400/20 text-amber-100 font-medium"
                    : "border-slate-700/80 bg-[#0f1420] text-slate-300 hover:border-amber-300/40"
                }`}
              >
                {vs.icon} {loc.name}
              </button>
            );
          })}
        </div>

        <div className="flex items-center gap-1.5">
          <button
            onClick={() => void openNewspaper()}
            className="rounded-lg border border-slate-700 bg-[#0f1420] px-2.5 py-1 text-[11px] text-amber-200 hover:border-amber-400/50 cursor-pointer"
          >
            🪧 读公告栏早报
          </button>
          <button
            onClick={() => void openOrStartGame()}
            className="rounded-lg border border-violet-400/40 bg-violet-500/15 px-2.5 py-1 text-[11px] text-violet-100 hover:bg-violet-500/25 cursor-pointer"
          >
            🎲 桌游吧开局
          </button>
        </div>
      </div>
    </div>
  );
}

function drawAtmosphereOverlay(ctx: CanvasRenderingContext2D, phase: WorldPhase) {
  if (phase === "evening") {
    ctx.fillStyle = "rgba(234, 118, 60, 0.11)";
    ctx.fillRect(0, 0, CANVAS_W, CANVAS_H);
  } else if (phase === "night") {
    ctx.fillStyle = "rgba(10, 16, 36, 0.28)";
    ctx.fillRect(0, 0, CANVAS_W, CANVAS_H);
    // Warm streetlamp & tavern/cafe radial glow spots
    const lights = [
      [12 * TILE, 8 * TILE, 85],
      [5.5 * TILE, 4 * TILE, 95],
      [18.5 * TILE, 4 * TILE, 110],
    ];
    for (const [lx, ly, lr] of lights) {
      const grad = ctx.createRadialGradient(lx, ly, 4, lx, ly, lr);
      grad.addColorStop(0, "rgba(253, 224, 71, 0.22)");
      grad.addColorStop(1, "rgba(253, 224, 71, 0)");
      ctx.fillStyle = grad;
      ctx.beginPath();
      ctx.arc(lx, ly, lr, 0, Math.PI * 2);
      ctx.fill();
    }
  }
}
