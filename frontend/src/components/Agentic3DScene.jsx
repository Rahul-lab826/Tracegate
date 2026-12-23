import { useEffect, useRef } from "react";

const STAGES = [
  { label: "DETECT", color: "#38bdf8" },
  { label: "INVESTIGATE", color: "#60a5fa" },
  { label: "HYPOTHESIZE", color: "#2dd4bf" },
  { label: "HYBRID RCA", color: "#10b981" },
  { label: "VALIDATE", color: "#38bdf8" },
  { label: "HUMAN GATE", color: "#f59e0b" },
];

function createSphereVertices(latSteps = 6, lonSteps = 10) {
  const pts = [];
  for (let i = 0; i <= latSteps; i++) {
    const theta = (i * Math.PI) / latSteps;
    for (let j = 0; j < lonSteps; j++) {
      const phi = (j * 2 * Math.PI) / lonSteps;
      pts.push({
        x: Math.sin(theta) * Math.cos(phi),
        y: Math.cos(theta),
        z: Math.sin(theta) * Math.sin(phi),
      });
    }
  }
  return pts;
}

const SPHERE_PTS = createSphereVertices(5, 10);

export default function Agentic3DScene({ loading, report }) {
  const canvasRef = useRef(null);
  const pointerRef = useRef({ x: 0, y: 0 });

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    let animId = 0;
    let t = 0;

    function resize() {
      const rect = canvas.getBoundingClientRect();
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      canvas.width = Math.max(1, Math.floor(rect.width * dpr));
      canvas.height = Math.max(1, Math.floor(rect.height * dpr));
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    }

    resize();
    window.addEventListener("resize", resize);

    function project(x, y, z, w, h, fov = 320) {
      const scale = fov / (fov + z);
      return {
        x: w / 2 + x * scale,
        y: h / 2 + y * scale,
        scale,
        z,
      };
    }

    function rotatePoint(p, rx, ry) {
      const cosY = Math.cos(ry);
      const sinY = Math.sin(ry);
      const x1 = p.x * cosY - p.z * sinY;
      const z1 = p.x * sinY + p.z * cosY;

      const cosX = Math.cos(rx);
      const sinX = Math.sin(rx);
      const y2 = p.y * cosX - z1 * sinX;
      const z2 = p.y * sinX + z1 * cosX;
      return { x: x1, y: y2, z: z2 };
    }

    function render() {
      const rect = canvas.getBoundingClientRect();
      const w = rect.width;
      const h = rect.height;
      const speed = loading ? 0.028 : 0.009;
      t += speed;

      ctx.clearRect(0, 0, w, h);

      const rx = 0.35 + pointerRef.current.y * 0.45;
      const ry = t + pointerRef.current.x * 0.65;
      const radius = Math.min(w, h) * 0.25;

      // Ambient core glow
      const glowColor = loading
        ? "rgba(56, 189, 248, 0.22)"
        : report
          ? "rgba(16, 185, 129, 0.18)"
          : "rgba(56, 189, 248, 0.14)";
      const grad = ctx.createRadialGradient(w / 2, h / 2, 4, w / 2, h / 2, radius * 1.85);
      grad.addColorStop(0, glowColor);
      grad.addColorStop(1, "rgba(9, 13, 20, 0)");
      ctx.fillStyle = grad;
      ctx.fillRect(0, 0, w, h);

      // Draw 3D wireframe sphere points & meridian links
      const projectedSphere = SPHERE_PTS.map((pt) => {
        const r = rotatePoint(
          { x: pt.x * radius, y: pt.y * radius, z: pt.z * radius },
          rx,
          ry
        );
        return project(r.x, r.y, r.z, w, h);
      });

      ctx.lineWidth = 0.7;
      for (let i = 0; i < projectedSphere.length; i++) {
        const a = projectedSphere[i];
        const nextLon = projectedSphere[i + 1];
        if (nextLon && (i + 1) % 10 !== 0) {
          const alpha = Math.max(0.05, Math.min(0.38, (1 - a.z / (radius * 2)) * 0.30));
          ctx.strokeStyle = `rgba(56, 189, 248, ${alpha})`;
          ctx.beginPath();
          ctx.moveTo(a.x, a.y);
          ctx.lineTo(nextLon.x, nextLon.y);
          ctx.stroke();
        }
        if (i + 10 < projectedSphere.length) {
          const b = projectedSphere[i + 10];
          const alpha = Math.max(0.04, Math.min(0.28, (1 - a.z / (radius * 2)) * 0.22));
          ctx.strokeStyle = `rgba(148, 163, 184, ${alpha})`;
          ctx.beginPath();
          ctx.moveTo(a.x, a.y);
          ctx.lineTo(b.x, b.y);
          ctx.stroke();
        }
      }

      // Draw 3D orbiting stage nodes
      const orbitR = radius * 1.65;
      const stageNodes = STAGES.map((stage, idx) => {
        const angle = (idx / STAGES.length) * Math.PI * 2 + t * 0.75;
        const pos = rotatePoint(
          {
            x: Math.cos(angle) * orbitR,
            y: Math.sin(angle * 2) * (radius * 0.28),
            z: Math.sin(angle) * orbitR,
          },
          rx * 0.65,
          0
        );
        return {
          ...stage,
          ...project(pos.x, pos.y, pos.z, w, h),
        };
      });

      // Connect orbiting ring
      ctx.lineWidth = 1.2;
      ctx.strokeStyle = loading ? "rgba(168, 124, 255, 0.45)" : "rgba(102, 167, 255, 0.28)";
      ctx.beginPath();
      stageNodes.forEach((n, idx) => {
        if (idx === 0) ctx.moveTo(n.x, n.y);
        else ctx.lineTo(n.x, n.y);
      });
      ctx.closePath();
      ctx.stroke();

      // Sort back-to-front by z for proper 3D occlusion
      stageNodes.sort((a, b) => b.z - a.z);
      for (const node of stageNodes) {
        const r = Math.max(3.5, 5.5 * node.scale);
        ctx.beginPath();
        ctx.arc(node.x, node.y, r + 4, 0, Math.PI * 2);
        ctx.fillStyle = `${node.color}26`;
        ctx.fill();

        ctx.beginPath();
        ctx.arc(node.x, node.y, r, 0, Math.PI * 2);
        ctx.fillStyle = node.color;
        ctx.fill();

        ctx.font = "600 9px Inter, system-ui, sans-serif";
        ctx.fillStyle = "rgba(229, 234, 245, 0.88)";
        ctx.textAlign = "center";
        ctx.fillText(node.label, node.x, node.y - r - 6);
      }

      animId = requestAnimationFrame(render);
    }

    animId = requestAnimationFrame(render);

    return () => {
      cancelAnimationFrame(animId);
      window.removeEventListener("resize", resize);
    };
  }, [loading, report]);

  return (
    <div
      className="scene-3d-card"
      onMouseMove={(e) => {
        const rect = e.currentTarget.getBoundingClientRect();
        pointerRef.current = {
          x: ((e.clientX - rect.left) / rect.width - 0.5) * 2,
          y: ((e.clientY - rect.top) / rect.height - 0.5) * 2,
        };
      }}
      onMouseLeave={() => {
        pointerRef.current = { x: 0, y: 0 };
      }}
    >
      <canvas ref={canvasRef} className="scene-3d-canvas" />
      <div className="scene-3d-hud">
        <span className="hud-pill">
          <span className={`status-dot ${loading ? "checking" : "online"}`} />
          {loading ? "LANGGRAPH ACTIVE" : report ? "DIAGNOSIS READY" : "3D CORE STANDBY"}
        </span>
        <span className="hud-meta">MOVE CURSOR TO ORBIT</span>
      </div>
    </div>
  );
}
