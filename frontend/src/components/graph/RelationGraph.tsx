import { useEffect, useRef } from "react";
import cytoscape, { type Core } from "cytoscape";
import { MessageCircle, Eye, EyeOff, Zap } from "lucide-react";
import { useEchoStore } from "../../stores/useEchoStore";
import { getAvatarStyle } from "../../utils/avatars";
import { getPixelPortraitUrl } from "../../utils/pixelSprites";
import type { SocialEdge } from "../../types";

function edgeSemanticColor(e: SocialEdge): string {
  if (e.trust >= 75 && e.affinity >= 50) return "#F4C95D"; // Gold: ally
  if (e.tension >= 60 || e.trust < 30) return "#F43F5E"; // Crimson: hostile/suspicious
  if (e.tension >= 45) return "#FB923C"; // Amber: tense
  if (e.trust >= 55) return "#4ADE80"; // Emerald: trusted
  return "#64748B"; // Slate: neutral
}

export function RelationGraph() {
  const {
    actors,
    edges,
    me,
    graphView,
    setGraphView,
    selectedEdge,
    setSelectedEdge,
    activePulses,
    openDmWith,
  } = useEchoStore();

  const containerRef = useRef<HTMLDivElement | null>(null);
  const cyRef = useRef<Core | null>(null);

  useEffect(() => {
    if (!containerRef.current) return;
    const cy = cytoscape({
      container: containerRef.current,
      elements: [],
      style: [
        {
          selector: "node",
          style: {
            label: "data(label)",
            "text-valign": "bottom",
            "text-halign": "center",
            "text-margin-y": 6,
            color: "#F8FAFC",
            "font-size": 11,
            "font-weight": 600,
            "background-color": "data(bg)",
            "background-image": "data(portrait)",
            "background-fit": "contain",
            "background-clip": "node",
            "border-width": "data(borderW)",
            "border-color": "data(ring)",
            width: "data(size)",
            height: "data(size)",
          },
        },
        {
          selector: "edge",
          style: {
            width: "data(weight)",
            "line-color": "data(color)",
            "target-arrow-color": "data(color)",
            "target-arrow-shape": "triangle",
            "arrow-scale": 0.9,
            "curve-style": "bezier",
            "control-point-step-size": 34,
            opacity: 0.85,
            label: "data(shortTag)",
            "font-size": 9,
            color: "#CBD5E1",
            "text-background-color": "#0F1420",
            "text-background-opacity": 0.78,
            "text-background-padding": "2px",
            "text-rotation": "autorotate",
          },
        },
        {
          selector: "edge:selected",
          style: {
            width: 4.5,
            opacity: 1,
            "line-color": "#FDE047",
            "target-arrow-color": "#FDE047",
          },
        },
        {
          selector: "edge.pulsing",
          style: {
            width: 5,
            opacity: 1,
            "line-color": "#FDE047",
            "target-arrow-color": "#FDE047",
          },
        },
      ],
      layout: { name: "circle", padding: 34 },
      wheelSensitivity: 0.25,
    });

    cy.on("tap", "edge", (evt) => {
      const d = evt.target.data("rawEdge") as SocialEdge | undefined;
      if (d) setSelectedEdge(d);
    });

    cy.on("tap", "node", (evt) => {
      const nodeId = evt.target.id();
      if (nodeId && nodeId !== me?.id) {
        const outgoing = useEchoStore
          .getState()
          .edges.find((e) => e.source === nodeId && e.target === me?.id);
        if (outgoing) setSelectedEdge(outgoing);
      }
    });

    cyRef.current = cy;
    return () => {
      cy.destroy();
      cyRef.current = null;
    };
  }, [me?.id, setSelectedEdge]);

  // Sync nodes & edges cleanly
  useEffect(() => {
    const cy = cyRef.current;
    if (!cy) return;

    const existingNodeIds = new Set(cy.nodes().map((n) => n.id()));
    const incomingNodeIds = new Set(actors.map((a) => a.id));
    let structureChanged = false;

    for (const a of actors) {
      const st = getAvatarStyle(a.avatar_key);
      const data = {
        id: a.id,
        label: a.id === me?.id ? `${a.name}(我)` : a.name,
        bg: `${st.bg}55`,
        portrait: getPixelPortraitUrl(a.avatar_key),
        ring: a.id === me?.id ? "#FDE047" : st.ring,
        borderW: a.type === "human" ? 3 : 2,
        size: a.type === "human" ? 44 : 40,
      };
      if (!existingNodeIds.has(a.id)) {
        cy.add({ group: "nodes", data });
        structureChanged = true;
      } else {
        cy.getElementById(a.id).data(data);
      }
    }

    cy.nodes().forEach((n) => {
      if (!incomingNodeIds.has(n.id())) {
        n.remove();
        structureChanged = true;
      }
    });

    // Rebuild edges smoothly
    cy.edges().remove();
    const validIds = new Set(actors.map((a) => a.id));
    for (const e of edges) {
      if (!validIds.has(e.source) || !validIds.has(e.target)) continue;
      const eid = `${e.source}__${e.target}`;
      const weight = Math.max(1.6, Math.min(4.2, 1.5 + Math.abs(e.affinity) / 40 + e.tension / 60));
      cy.add({
        group: "edges",
        data: {
          id: eid,
          source: e.source,
          target: e.target,
          color: edgeSemanticColor(e),
          weight,
          shortTag: e.relation_tag.slice(0, 7),
          rawEdge: e,
        },
      });
    }

    const allAtOrigin = cy
      .nodes()
      .toArray()
      .every((n) => n.isNode() && n.position().x === 0 && n.position().y === 0);
    if (structureChanged || allAtOrigin) {
      cy.layout({ name: "circle", padding: 36, animate: true, animationDuration: 350 }).run();
    }

    // Keep selectedEdge fresh
    if (selectedEdge) {
      const fresh = edges.find(
        (e) => e.source === selectedEdge.source && e.target === selectedEdge.target
      );
      if (fresh && fresh !== selectedEdge) {
        setSelectedEdge(fresh);
      }
    }
  }, [actors, edges, me?.id]);

  // Animate active ripple pulses
  useEffect(() => {
    const cy = cyRef.current;
    if (!cy) return;
    cy.edges().removeClass("pulsing");
    for (const p of activePulses) {
      const el = cy.getElementById(`${p.from_id}__${p.to_id}`);
      if (el.length > 0) {
        el.addClass("pulsing");
      }
    }
  }, [activePulses]);

  const actorName = (id: string) => actors.find((a) => a.id === id)?.name ?? id;

  return (
    <div className="flex h-full flex-col">
      {/* Header & Legend */}
      <div className="flex items-center justify-between border-b border-slate-800 px-3.5 py-2">
        <div className="flex items-center gap-2 text-[11px] text-slate-300">
          <span className="inline-flex items-center gap-1">
            <i className="h-2 w-2 rounded-full bg-[#F4C95D]" /> 挚友
          </span>
          <span className="inline-flex items-center gap-1">
            <i className="h-2 w-2 rounded-full bg-[#4ADE80]" /> 信任
          </span>
          <span className="inline-flex items-center gap-1">
            <i className="h-2 w-2 rounded-full bg-[#FB923C]" /> 摩擦
          </span>
          <span className="inline-flex items-center gap-1">
            <i className="h-2 w-2 rounded-full bg-[#F43F5E]" /> 猜忌
          </span>
        </div>

        <button
          onClick={() => void setGraphView(graphView === "god" ? "player" : "god")}
          className="flex items-center gap-1 rounded-lg border border-slate-700 bg-[#0f1420] px-2 py-1 text-[11px] text-amber-200 hover:border-amber-400/50 cursor-pointer"
        >
          {graphView === "god" ? <Eye className="h-3 w-3" /> : <EyeOff className="h-3 w-3" />}
          {graphView === "god" ? "上帝全图" : "迷雾视图"}
        </button>
      </div>

      {/* Live Pulse Banner */}
      {activePulses.length > 0 && (
        <div className="flex items-center gap-2 border-b border-amber-400/30 bg-amber-500/15 px-3.5 py-1.5 text-xs text-amber-100">
          <Zap className="h-3.5 w-3.5 shrink-0 text-amber-300 animate-pulse" />
          <span className="truncate">{activePulses[activePulses.length - 1].fact_summary}</span>
        </div>
      )}

      {/* Cytoscape Canvas */}
      <div className="relative flex-1 min-h-0 bg-[#0d111c]">
        <div ref={containerRef} className="h-full w-full" />
        <div className="pointer-events-none absolute bottom-2 left-3 text-[10px] text-slate-500">
          点击任意有向箭头查看双向不对称关系明细 · 滚轮可缩放
        </div>
      </div>

      {/* Selected Edge Inspector */}
      <div className="border-t border-slate-800 bg-[#141927] px-3.5 py-2.5">
        {selectedEdge ? (
          <div className="space-y-2">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-1.5 text-xs font-semibold text-amber-100">
                <span>{actorName(selectedEdge.source)}</span>
                <span className="text-amber-400">→</span>
                <span>{actorName(selectedEdge.target)}</span>
                <span className="rounded-full bg-slate-800 px-2 py-0.5 text-[10px] font-normal text-amber-200 border border-amber-300/20">
                  {selectedEdge.relation_tag}
                </span>
              </div>
              {selectedEdge.source !== me?.id && (
                <button
                  onClick={() => void openDmWith(selectedEdge.source)}
                  className="flex items-center gap-1 rounded-lg bg-amber-500/20 px-2 py-1 text-[11px] text-amber-200 hover:bg-amber-500/30 cursor-pointer"
                >
                  <MessageCircle className="h-3 w-3" /> 搭话
                </button>
              )}
            </div>

            <div className="grid grid-cols-3 gap-2 text-[11px]">
              <MetricBar label="亲密度" value={selectedEdge.affinity} min={-100} max={100} color="bg-emerald-400" />
              <MetricBar label="信任度" value={selectedEdge.trust} min={0} max={100} color="bg-sky-400" />
              <MetricBar label="张力摩擦" value={selectedEdge.tension} min={0} max={100} color="bg-rose-400" />
            </div>

            {selectedEdge.leverage_tags.length > 0 && (
              <div className="flex flex-wrap items-center gap-1 text-[10px]">
                <span className="text-slate-400">人情/把柄：</span>
                {selectedEdge.leverage_tags.map((t) => (
                  <span key={t} className="rounded bg-amber-400/15 px-1.5 py-0.5 text-amber-200">
                    {t}
                  </span>
                ))}
              </div>
            )}
          </div>
        ) : (
          <p className="text-xs text-slate-400">
            👆 点击星图中的任意一条箭头边，即可查看两位街坊之间隐藏的「亲密 / 信任 / 摩擦」四维档案。
          </p>
        )}
      </div>
    </div>
  );
}

function MetricBar({
  label,
  value,
  min,
  max,
  color,
}: {
  label: string;
  value: number;
  min: number;
  max: number;
  color: string;
}) {
  const pct = Math.max(4, Math.min(100, ((value - min) / (max - min)) * 100));
  return (
    <div>
      <div className="flex justify-between text-slate-300 mb-0.5">
        <span>{label}</span>
        <span className="font-mono font-semibold">{value}</span>
      </div>
      <div className="h-1.5 w-full rounded-full bg-slate-800 overflow-hidden">
        <div className={`h-full rounded-full ${color}`} style={{ width: `${pct}%` }} />
      </div>
    </div>
  );
}
