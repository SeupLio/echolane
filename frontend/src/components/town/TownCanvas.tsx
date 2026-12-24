import { useEffect, useRef, useState } from "react";
import { useEchoStore } from "../../stores/useEchoStore";
import { MOOD_META } from "../../utils/avatars";
import { getPixelSprite, SPRITE_H, SPRITE_W, type SpriteFrame } from "../../utils/pixelSprites";
import { getStaticPixelTown, VIRT_H, VIRT_W, VTILE } from "../../utils/pixelTownMap";
import type { Actor, LocationDef, WorldPhase } from "../../types";

const SCALE = 2; // Crisp integer 2x pixel upscale -> 768x512
const CANVAS_W = VIRT_W * SCALE;
const CANVAS_H = VIRT_H * SCALE;

interface Waypoint {
  x: number;
  y: number;
}

interface RenderActorState {
  x: number; // in virtual pixels (0..384)
  y: number; // in virtual pixels (0..256)
  targetLoc: string;
  targetX: number;
  targetY: number;
  path: Waypoint[];
  facingLeft: boolean;
  walkClock: number;
  blinkOffset: number;
}

const VENUE_DOORS: Record<string, { x: number; y: number }> = {
  cafe: { x: 5 * VTILE, y: 6.2 * VTILE },
  tavern: { x: 18 * VTILE, y: 6.2 * VTILE },
  shop: { x: 5 * VTILE, y: 9.8 * VTILE },
  plaza: { x: 18 * VTILE, y: 9.8 * VTILE },
};

const VENUE_BADGES: Record<string, { icon: string; color: string }> = {
  cafe: { icon: "☕", color: "#F59E0B" },
  tavern: { icon: "🎲", color: "#C084FC" },
  shop: { icon: "🏮", color: "#2DD4BF" },
  plaza: { icon: "🪧", color: "#FDE047" },
};

/** Computes natural cobblestone street-following waypoints between two neighborhood locations. */
function buildStreetPath(
  curX: number,
  curY: number,
  fromLoc: string,
  toLoc: string,
  destX: number,
  destY: number
): Waypoint[] {
  if (fromLoc === toLoc) {
    return [{ x: destX, y: destY }];
  }
  const fromDoor = VENUE_DOORS[fromLoc] ?? { x: curX, y: 8 * VTILE };
  const toDoor = VENUE_DOORS[toLoc] ?? { x: destX, y: 8 * VTILE };
  const pts: Waypoint[] = [
    { x: fromDoor.x, y: fromDoor.y },
    { x: fromDoor.x, y: 8 * VTILE },
    { x: toDoor.x, y: 8 * VTILE },
    { x: toDoor.x, y: toDoor.y },
    { x: destX, y: destY },
  ];
  return pts;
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
    openRumorGame,
  } = useEchoStore();

  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const actorAnimRef = useRef<Record<string, RenderActorState>>({});
  const hoverRef = useRef<{ actorId?: string; locId?: string }>({});
  const [hoveredTip, setHoveredTip] = useState<string>("");

  const stateRef = useRef({ locations, actors, me, phase, speechBubbles });
  stateRef.current = { locations, actors, me, phase, speechBubbles };

  useEffect(() => {
    let rafId = 0;
    let lastTs = performance.now();

    // Pre-seeded ambient particles (fireflies / petals / chimney steam)
    const particles = Array.from({ length: 18 }, (_, i) => ({
      x: (i * 23 + 17) % VIRT_W,
      y: (i * 37 + 11) % VIRT_H,
      phase: i * 0.9,
      speed: 4 + (i % 4) * 2,
    }));

    const render = (now: number) => {
      const dt = Math.min(0.05, (now - lastTs) / 1000);
      lastTs = now;
      const sec = now / 1000;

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

      if (canvas.width !== CANVAS_W || canvas.height !== CANVAS_H) {
        canvas.width = CANVAS_W;
        canvas.height = CANVAS_H;
      }

      const { locations: locs, actors: acts, me: self, phase: curPhase, speechBubbles: bubbles } =
        stateRef.current;

      ctx.save();
      ctx.imageSmoothingEnabled = false;
      ctx.scale(SCALE, SCALE);

      // 1. Draw cached 16-bit Pixel-Art Static Town Map (384x256)
      const baseMap = getStaticPixelTown(curPhase);
      ctx.drawImage(baseMap, 0, 0);

      // 2. Animated Pixel World Details (Fountain sparkles + Café chimney steam)
      // Fountain animated ripples at (192, 128)
      const fTick = Math.floor(sec * 5) % 3;
      ctx.fillStyle = "#E0F2FE";
      ctx.fillRect(191, 123 - fTick, 2, 2);
      ctx.fillStyle = "#BAE6FD";
      ctx.fillRect(187 + fTick, 127, 2, 1);
      ctx.fillRect(195 - fTick, 129, 2, 1);

      // Steaming coffee chimney wisps above Café (px 124, 8)
      for (let i = 0; i < 3; i++) {
        const lift = ((sec * 8 + i * 5) % 14);
        const alpha = Math.max(0, 0.65 - lift / 16);
        ctx.fillStyle = `rgba(255, 250, 240, ${alpha.toFixed(2)})`;
        ctx.fillRect(Math.round(123 + Math.sin(sec * 2 + i) * 2), Math.round(7 - lift), 3, 2);
      }

      // Hover outline on hovered venue
      if (hoverRef.current.locId) {
        const hLoc = locs.find((l) => l.id === hoverRef.current.locId);
        if (hLoc) {
          ctx.strokeStyle = "#FDE047";
          ctx.lineWidth = 1.5;
          ctx.strokeRect(
            hLoc.rect.x * VTILE - 1,
            hLoc.rect.y * VTILE - 1,
            hLoc.rect.w * VTILE + 2,
            hLoc.rect.h * VTILE + 2
          );
        }
      }

      // 3. Update & Draw 16-bit Pixel Characters (Y-depth sorted)
      const sortedActors = [...acts].sort((a, b) => {
        const ay = actorAnimRef.current[a.id]?.y ?? a.grid_y * VTILE;
        const by = actorAnimRef.current[b.id]?.y ?? b.grid_y * VTILE;
        return ay - by;
      });

      for (const actor of sortedActors) {
        const destX = actor.grid_x * VTILE;
        const destY = actor.grid_y * VTILE;
        let st = actorAnimRef.current[actor.id];
        if (!st) {
          st = {
            x: destX,
            y: destY,
            targetLoc: actor.location,
            targetX: destX,
            targetY: destY,
            path: [],
            facingLeft: false,
            walkClock: 0,
            blinkOffset: Math.random() * 4,
          };
          actorAnimRef.current[actor.id] = st;
        } else if (
          Math.abs(st.targetX - destX) > 1 ||
          Math.abs(st.targetY - destY) > 1 ||
          st.targetLoc !== actor.location
        ) {
          st.path = buildStreetPath(st.x, st.y, st.targetLoc, actor.location, destX, destY);
          st.targetLoc = actor.location;
          st.targetX = destX;
          st.targetY = destY;
        }

        let isWalking = false;
        if (st.path.length > 0) {
          const wp = st.path[0];
          const dx = wp.x - st.x;
          const dy = wp.y - st.y;
          const dist = Math.hypot(dx, dy);
          const speed = 78 * dt;
          if (Math.abs(dx) > 0.5) {
            st.facingLeft = dx < 0;
          }
          if (dist <= speed) {
            st.x = wp.x;
            st.y = wp.y;
            st.path.shift();
          } else {
            st.x += (dx / dist) * speed;
            st.y += (dy / dist) * speed;
            isWalking = true;
          }
        }

        if (isWalking) {
          st.walkClock += dt * 9;
        } else {
          st.walkClock = 0;
        }

        let frame: SpriteFrame = "idle0";
        if (isWalking) {
          const step = Math.floor(st.walkClock) % 4;
          frame = step === 1 ? "walkL" : step === 3 ? "walkR" : "idle0";
        } else {
          // Subtle natural blink every ~3.4s
          const blinkCycle = (sec + st.blinkOffset) % 3.4;
          if (blinkCycle > 3.22) frame = "idle1";
        }

        const drawX = Math.round(st.x - SPRITE_W / 2);
        const drawY = Math.round(st.y - SPRITE_H + 3);
        const isMe = self?.id === actor.id;
        const isHover = hoverRef.current.actorId === actor.id;

        // Ground shadow oval (pixel style)
        ctx.fillStyle = "rgba(0,0,0,0.42)";
        ctx.fillRect(Math.round(st.x - 5), Math.round(st.y + 1), 10, 3);

        // Selection / self ground indicator ring
        if (isMe || isHover) {
          ctx.fillStyle = isMe ? "rgba(253, 224, 71, 0.8)" : "rgba(56, 189, 248, 0.85)";
          ctx.fillRect(Math.round(st.x - 7), Math.round(st.y + 2), 14, 1);
          ctx.fillRect(Math.round(st.x - 5), Math.round(st.y + 4), 10, 1);
        }

        // Draw crisp 16x20 pixel character sprite!
        const sprite = getPixelSprite(actor.avatar_key, frame, st.facingLeft);
        ctx.drawImage(sprite, drawX, drawY);

        // Self pointer arrow bouncing gently above head
        if (isMe) {
          const arrowBounce = Math.round(Math.sin(sec * 5) * 1.5);
          ctx.fillStyle = "#FDE047";
          ctx.fillRect(Math.round(st.x - 2), drawY - 5 + arrowBounce, 5, 1);
          ctx.fillRect(Math.round(st.x - 1), drawY - 4 + arrowBounce, 3, 1);
          ctx.fillRect(Math.round(st.x), drawY - 3 + arrowBounce, 1, 1);
        }
      }

      // 4. Atmospheric Evening/Night Lighting & Ambient Pixel Particles (on virtual 384x256 layer)
      drawPixelAtmosphere(ctx, curPhase, sec, particles);

      ctx.restore();

      // 5. Crisp High-DPI Text Labels, Venue Signs & Speech Bubbles (drawn in full 768x512 space for crystal readability)
      ctx.save();
      for (const loc of locs) {
        const rx = loc.rect.x * VTILE * SCALE;
        const ry = loc.rect.y * VTILE * SCALE;
        const rw = loc.rect.w * VTILE * SCALE;
        const badge = VENUE_BADGES[loc.id] ?? VENUE_BADGES.cafe;
        const hereCount = acts.filter((a) => a.location === loc.id).length;

        // Crisp wooden sign plate floating cleanly at roof top
        ctx.fillStyle = "rgba(18, 22, 34, 0.86)";
        ctx.beginPath();
        ctx.roundRect(rx + 6, ry - 8, 126, 22, 6);
        ctx.fill();
        ctx.strokeStyle = badge.color;
        ctx.lineWidth = 1.4;
        ctx.stroke();

        ctx.fillStyle = "#FEF3C7";
        ctx.font = "bold 11px 'PingFang SC', 'Microsoft YaHei', sans-serif";
        ctx.textAlign = "left";
        ctx.fillText(`${badge.icon} ${loc.name}`, rx + 13, ry + 7);

        // Resident count dot
        ctx.fillStyle = "rgba(18, 22, 34, 0.86)";
        ctx.beginPath();
        ctx.roundRect(rx + rw - 42, ry - 8, 36, 20, 6);
        ctx.fill();
        ctx.fillStyle = "#FDE68A";
        ctx.font = "bold 10px sans-serif";
        ctx.textAlign = "center";
        ctx.fillText(`${hereCount}人`, rx + rw - 24, ry + 6);
      }

      const nowMs = Date.now();
      for (const actor of sortedActors) {
        const st = actorAnimRef.current[actor.id];
        if (!st) continue;
        const sx = st.x * SCALE;
        const sy = st.y * SCALE;
        const isMe = self?.id === actor.id;

        // Mood tiny icon at top-right of pixel head
        const moodIcon = MOOD_META[actor.mood]?.icon ?? "😌";
        ctx.font = "11px sans-serif";
        ctx.textAlign = "center";
        ctx.fillText(moodIcon, sx + 17, sy - 27);

        // Crisp nameplate pill underneath feet
        const label = isMe ? `${actor.name}(我)` : actor.name;
        ctx.font = "bold 11px 'PingFang SC', sans-serif";
        const tw = ctx.measureText(label).width + 12;
        ctx.fillStyle = actor.type === "human" ? "rgba(217, 119, 6, 0.92)" : "rgba(15, 20, 32, 0.86)";
        ctx.beginPath();
        ctx.roundRect(sx - tw / 2, sy + 8, tw, 17, 6);
        ctx.fill();
        ctx.fillStyle = "#FFFBEB";
        ctx.textAlign = "center";
        ctx.fillText(label, sx, sy + 20);

        // Floating Speech Bubble
        const bubble = bubbles[actor.id];
        if (bubble && bubble.expiresAt > nowMs) {
          const text = bubble.text.slice(0, 18);
          ctx.font = "11px 'PingFang SC', sans-serif";
          const bw = Math.min(210, Math.max(78, ctx.measureText(text).width + 18));
          const bx = Math.max(8, Math.min(CANVAS_W - bw - 8, sx - bw / 2));
          const by = Math.max(10, sy - 66);

          ctx.fillStyle = "rgba(255, 251, 235, 0.96)";
          ctx.beginPath();
          ctx.roundRect(bx, by, bw, 24, 7);
          ctx.fill();
          ctx.strokeStyle = "#D97706";
          ctx.lineWidth = 1.5;
          ctx.stroke();

          ctx.fillStyle = "#1E293B";
          ctx.textAlign = "center";
          ctx.fillText(text, bx + bw / 2, by + 16);
        }
      }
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
    const vx = ((clientX - rect.left) / rect.width) * VIRT_W;
    const vy = ((clientY - rect.top) / rect.height) * VIRT_H;

    // Check pixel characters first
    for (const a of actors) {
      const st = actorAnimRef.current[a.id];
      const ax = st ? st.x : a.grid_x * VTILE;
      const ay = (st ? st.y : a.grid_y * VTILE) - 8;
      if (Math.hypot(vx - ax, vy - ay) <= 13) {
        return { actor: a };
      }
    }
    // Check 4 venues
    for (const loc of locations) {
      const rx = loc.rect.x * VTILE;
      const ry = loc.rect.y * VTILE;
      const rw = loc.rect.w * VTILE;
      const rh = loc.rect.h * VTILE;
      if (vx >= rx && vx <= rx + rw && vy >= ry && vy <= ry + rh) {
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
          : `点击像素小人【${a.name}】直接搭话 · ${a.current_activity}`
      );
    } else if (hit.location) {
      const l = hit.location as LocationDef;
      setHoveredTip(`点击沿街步行前往【${l.name}】(${l.subtitle})`);
    } else {
      setHoveredTip("");
    }
  };

  const handleClick = (e: React.MouseEvent<HTMLCanvasElement>) => {
    const hit = hitTest(e.clientX, e.clientY);
    if (hit.actor) {
      const a = hit.actor as Actor;
      if (a.id !== me?.id) void openDmWith(a.id);
      return;
    }
    if (hit.location) {
      const l = hit.location as LocationDef;
      moveMeToLocation(l.id);
    }
  };

  return (
    <div className="flex h-full flex-col justify-between p-3 gap-2.5">
      {/* Main 16-bit Pixel Town Stage */}
      <div className="relative flex-1 min-h-0 flex items-center justify-center rounded-2xl border border-amber-200/20 bg-[#0d111c] overflow-hidden shadow-inner">
        <canvas
          ref={canvasRef}
          onMouseMove={handleMouseMove}
          onMouseLeave={() => {
            hoverRef.current = {};
            setHoveredTip("");
          }}
          onClick={handleClick}
          className="max-h-full max-w-full object-contain cursor-pointer select-none"
          style={{ aspectRatio: `${CANVAS_W} / ${CANVAS_H}`, imageRendering: "pixelated" }}
        />

        {hoveredTip && (
          <div className="pointer-events-none absolute top-3 left-1/2 -translate-x-1/2 rounded-full border border-amber-300/40 bg-[#121622]/92 px-3.5 py-1 text-xs text-amber-100 shadow-lg backdrop-blur">
            {hoveredTip}
          </div>
        )}
      </div>

      {/* Quick Venue Travel & Mini-Game Shortcuts */}
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-amber-200/10 bg-[#151a28]/90 px-3 py-2">
        <div className="flex flex-wrap items-center gap-1.5">
          <span className="text-[11px] text-slate-400 mr-1">漫步据点：</span>
          {locations.map((loc) => {
            const vb = VENUE_BADGES[loc.id] ?? VENUE_BADGES.cafe;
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
                {vb.icon} {loc.name}
              </button>
            );
          })}
        </div>

        <div className="flex items-center gap-1.5">
          <button
            onClick={() => void openNewspaper()}
            className="rounded-lg border border-slate-700 bg-[#0f1420] px-2.5 py-1 text-[11px] text-amber-200 hover:border-amber-400/50 cursor-pointer"
          >
            📰 早报
          </button>
          <button
            onClick={() => void openOrStartGame()}
            className="rounded-lg border border-violet-400/40 bg-violet-500/15 px-2.5 py-1 text-[11px] text-violet-100 hover:bg-violet-500/25 cursor-pointer"
          >
            🎲 谁在说谎
          </button>
          <button
            onClick={() => openRumorGame()}
            className="rounded-lg border border-amber-400/40 bg-amber-500/15 px-2.5 py-1 text-[11px] text-amber-100 hover:bg-amber-500/25 cursor-pointer"
          >
            📢 偏见传话筒
          </button>
        </div>
      </div>
    </div>
  );
}

function drawPixelAtmosphere(
  ctx: CanvasRenderingContext2D,
  phase: WorldPhase,
  sec: number,
  particles: Array<{ x: number; y: number; phase: number; speed: number }>
) {
  if (phase === "evening") {
    ctx.fillStyle = "rgba(235, 118, 52, 0.13)";
    ctx.fillRect(0, 0, VIRT_W, VIRT_H);
  } else if (phase === "night") {
    ctx.fillStyle = "rgba(10, 16, 40, 0.24)";
    ctx.fillRect(0, 0, VIRT_W, VIRT_H);
    // Warm streetlamp & venue glows
    const lights = [
      [152, 100, 34],
      [232, 100, 34],
      [152, 140, 34],
      [232, 140, 34],
      [88, 54, 48],
      [296, 54, 52],
      [88, 185, 36],
    ];
    for (const [lx, ly, lr] of lights) {
      const grad = ctx.createRadialGradient(lx, ly, 2, lx, ly, lr);
      grad.addColorStop(0, "rgba(253, 224, 71, 0.22)");
      grad.addColorStop(1, "rgba(253, 224, 71, 0)");
      ctx.fillStyle = grad;
      ctx.beginPath();
      ctx.arc(lx, ly, lr, 0, Math.PI * 2);
      ctx.fill();
    }
  }

  // Ambient pixel fireflies (night) / sunlit blossom petals (morning/evening)
  for (const pt of particles) {
    const px = Math.round((pt.x + sec * pt.speed) % VIRT_W);
    const py = Math.round(
      (pt.y + Math.sin(sec * 1.4 + pt.phase) * 6 + VIRT_H) % VIRT_H
    );
    if (phase === "night") {
      const glow = 0.35 + 0.65 * Math.abs(Math.sin(sec * 2.2 + pt.phase));
      ctx.fillStyle = `rgba(253, 224, 71, ${glow.toFixed(2)})`;
      ctx.fillRect(px, py, 2, 2);
    } else if (phase === "morning") {
      ctx.fillStyle = "rgba(255, 241, 242, 0.55)";
      ctx.fillRect(px, py, 2, 1);
    } else {
      ctx.fillStyle = "rgba(253, 186, 116, 0.45)";
      ctx.fillRect(px, py, 1, 1);
    }
  }
}
