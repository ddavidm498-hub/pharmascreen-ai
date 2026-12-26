import json
import streamlit as st
import streamlit.components.v1 as components

_HTML_TEMPLATE = """<!DOCTYPE html>
<html>
<head>
<style>
  html, body {
    margin: 0; padding: 0; overflow: hidden; background: transparent;
    width: 100%; height: 100%;
  }
  canvas { display: block; width: 100vw; height: 100vh; }
</style>
</head>
<body>
<canvas id="dna"></canvas>
<script>
  const MOTIF = __MOTIF__;
  const canvas = document.getElementById('dna');
  const ctx = canvas.getContext('2d');
  let w, h, t = 0;
  const bases = ['A', 'T', 'G', 'C'];
  const palette = [
    { dot: '#38bdf8', bond: '56, 189, 248' },
    { dot: '#2dd4bf', bond: '45, 212, 191' },
    { dot: '#c084fc', bond: '192, 132, 252' },
    { dot: '#f472b6', bond: '244, 114, 182' },
  ];

  let motifDots = [];

  function buildMotifDots() {
    motifDots = [];
    const off = document.createElement('canvas');
    const boxW = Math.min(Math.floor(w * 0.68), 860);
    const boxH = 170;
    off.width = boxW;
    off.height = boxH;

    const octx = off.getContext('2d');
    octx.clearRect(0, 0, boxW, boxH);
    const fontSize = Math.max(88, Math.min(132, Math.floor(boxW / Math.max(MOTIF.length * 0.72, 4))));
    octx.font = `900 ${fontSize}px "Segoe UI", Arial, sans-serif`;
    octx.textAlign = 'center';
    octx.textBaseline = 'middle';
    octx.fillStyle = '#ffffff';
    octx.fillText(MOTIF, boxW / 2, boxH / 2);

    const img = octx.getImageData(0, 0, boxW, boxH).data;
    const step = 9;
    const originX = Math.max(36, w * 0.08);
    const originY = Math.max(120, h * 0.64);

    for (let y = 0; y < boxH; y += step) {
      for (let x = 0; x < boxW; x += step) {
        const alpha = img[(y * boxW + x) * 4 + 3];
        if (alpha > 140) {
          const color = palette[(Math.floor(x / 65) + Math.floor(y / 38)) % palette.length];
          motifDots.push({
            bx: originX + x,
            by: originY + y,
            r: 2.8 + ((x + y) % 3) * 0.7,
            phase: (x * 0.025) + (y * 0.04),
            color,
          });
        }
      }
    }
  }

  function resize() {
    w = canvas.width = window.innerWidth;
    h = canvas.height = window.innerHeight;
    buildMotifDots();
  }
  window.addEventListener('resize', resize);
  resize();

  const nodes = 32;
  const ligands = Array.from({ length: 22 }, () => ({
    x: Math.random() * window.innerWidth,
    y: Math.random() * window.innerHeight,
    r: Math.random() * 2.0 + 1.0,
    vx: (Math.random() - 0.5) * 0.35,
    vy: (Math.random() - 0.5) * 0.35,
  }));

  function drawMotifConstellation() {
    if (!motifDots.length) return;
    const pts = motifDots.map((d) => ({
      x: d.bx + Math.sin(t * 1.4 + d.phase) * 2.2,
      y: d.by + Math.cos(t * 1.4 + d.phase) * 2.2,
      r: d.r,
      color: d.color,
      phase: d.phase,
    }));

    ctx.save();
    for (let i = 0; i < pts.length; i++) {
      const a = pts[i];
      for (let j = i + 1; j < pts.length; j++) {
        const b = pts[j];
        const dist = Math.hypot(a.x - b.x, a.y - b.y);
        if (dist > 0 && dist < 17.5) {
          const strength = 1 - dist / 17.5;
          ctx.beginPath();
          ctx.moveTo(a.x, a.y);
          ctx.lineTo(b.x, b.y);
          ctx.strokeStyle = `rgba(${a.color.bond}, ${(0.24 + strength * 0.45).toFixed(3)})`;
          ctx.lineWidth = 1.2;
          ctx.stroke();
        }
      }
    }

    for (let i = 0; i < pts.length; i++) {
      const p = pts[i];
      const pulse = 0.78 + 0.22 * Math.sin(t * 2.4 + p.phase);

      ctx.beginPath();
      ctx.arc(p.x, p.y, p.r * 2.2, 0, Math.PI * 2);
      ctx.fillStyle = `rgba(${p.color.bond}, 0.22)`;
      ctx.fill();

      ctx.beginPath();
      ctx.arc(p.x, p.y, p.r * pulse, 0, Math.PI * 2);
      ctx.fillStyle = p.color.dot;
      ctx.fill();
    }

    ctx.font = '700 12px monospace';
    ctx.fillStyle = 'rgba(186, 230, 253, 0.85)';
    ctx.textAlign = 'left';
    ctx.fillText(`CONSTELLATION · ${MOTIF} (CONNECTED NODE LATTICE)`, pts[0].x, pts[0].y - 18);
    ctx.restore();
  }

  function draw() {
    ctx.clearRect(0, 0, w, h);

    for (let i = 0; i < ligands.length; i++) {
      const a = ligands[i];
      a.x += a.vx; a.y += a.vy;
      if (a.x < 0 || a.x > w) a.vx *= -1;
      if (a.y < 0 || a.y > h) a.vy *= -1;

      for (let j = i + 1; j < ligands.length; j++) {
        const b = ligands[j];
        const dist = Math.hypot(a.x - b.x, a.y - b.y);
        if (dist < 125) {
          ctx.beginPath();
          ctx.moveTo(a.x, a.y);
          ctx.lineTo(b.x, b.y);
          ctx.strokeStyle = `rgba(56, 189, 248, ${(1 - dist / 125) * 0.14})`;
          ctx.lineWidth = 1;
          ctx.stroke();
        }
      }

      ctx.beginPath();
      ctx.arc(a.x, a.y, a.r, 0, Math.PI * 2);
      ctx.fillStyle = 'rgba(125, 211, 252, 0.42)';
      ctx.fill();
    }

    drawMotifConstellation();

    const cx = w * 0.86;
    const amp = Math.min(w * 0.07, 86);
    const spacing = h / (nodes - 4);
    ctx.font = '600 10px monospace';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';

    for (let i = 0; i < nodes; i++) {
      const y = i * spacing - spacing * 2;
      const phase = t + i * 0.34;
      const x1 = cx + Math.sin(phase) * amp;
      const x2 = cx + Math.sin(phase + Math.PI) * amp;
      const z1 = Math.cos(phase);

      ctx.beginPath();
      ctx.moveTo(x1, y);
      ctx.lineTo(x2, y);
      ctx.strokeStyle = `rgba(45, 212, 191, ${0.18 + 0.14 * Math.abs(z1)})`;
      ctx.lineWidth = 1.4;
      ctx.stroke();

      const bIdx = i % 4;
      const pair = ['T', 'A', 'C', 'G'][bIdx];
      const mx = (x1 + x2) / 2;
      ctx.fillStyle = 'rgba(226, 232, 240, 0.35)';
      ctx.fillText(`${bases[bIdx]}·${pair}`, mx, y - 6);

      ctx.beginPath();
      ctx.arc(x1, y, 3.5 + (z1 + 1) * 1.7, 0, Math.PI * 2);
      ctx.fillStyle = '#38bdf8';
      ctx.fill();

      ctx.beginPath();
      ctx.arc(x2, y, 3.5 + (-z1 + 1) * 1.7, 0, Math.PI * 2);
      ctx.fillStyle = '#c084fc';
      ctx.fill();
    }

    t += 0.02;
    requestAnimationFrame(draw);
  }
  draw();
</script>
</body>
</html>"""


def apply_dna_background(motif_label: str = "NANCY") -> None:
    """Injects high-contrast lab typography and a dot-constellation NANCY + DNA canvas."""
    safe_label = json.dumps((motif_label or "NANCY").strip().upper()[:12])

    st.markdown(
        """
        <style>
        :root {
            --bg-deep: #050b16;
            --surface-glass: rgba(10, 21, 40, 0.88);
            --border-cyan: rgba(56, 189, 248, 0.42);
            --text-primary: #f8fafc;
            --text-secondary: #cbd5e1;
        }
        .stApp {
            background: radial-gradient(circle at 15% 15%, #0e2240 0%, #071122 52%, #040811 100%);
            color: var(--text-primary) !important;
        }
        [data-testid="stAppViewContainer"] > .main {
            position: relative;
            z-index: 1;
            background: transparent;
        }
        [data-testid="stHeader"] {
            background: rgba(5, 11, 22, 0.84);
            backdrop-filter: blur(10px);
            border-bottom: 1px solid rgba(148, 163, 184, 0.18);
        }
        .stApp, .stApp p, .stApp span, .stApp label, .stApp div, .stMarkdown {
            color: var(--text-primary);
        }
        .stApp h1, .stApp h2, .stApp h3 {
            color: #ffffff !important;
            letter-spacing: -0.01em;
            text-shadow: 0 2px 14px rgba(2, 6, 23, 0.85);
        }
        .stApp .stCaption, [data-testid="stCaptionContainer"] {
            color: var(--text-secondary) !important;
        }
        .stTabs [data-baseweb="tab-list"] {
            gap: 10px;
            background: var(--surface-glass);
            padding: 6px 12px;
            border-radius: 12px;
            border: 1px solid var(--border-cyan);
            backdrop-filter: blur(10px);
        }
        .stTabs [data-baseweb="tab"] {
            color: #e2e8f0 !important;
            font-weight: 600;
            border-radius: 8px;
            padding: 6px 14px;
        }
        .stTabs [data-baseweb="tab"]:hover {
            color: #ffffff !important;
            background: rgba(56, 189, 248, 0.18);
        }
        .stTabs [aria-selected="true"] {
            color: #38bdf8 !important;
            background: rgba(56, 189, 248, 0.22) !important;
        }
        .stTextInput input, .stNumberInput input, .stSelectbox div[data-baseweb="select"] > div {
            background-color: rgba(11, 24, 46, 0.94) !important;
            color: #ffffff !important;
            border: 1px solid rgba(56, 189, 248, 0.5) !important;
        }
        .stNumberInput button {
            background-color: #132642 !important;
            color: #f8fafc !important;
            border-color: rgba(56, 189, 248, 0.38) !important;
        }
        .stRadio label p, .stCheckbox label p {
            color: #f1f5f9 !important;
            font-weight: 500;
        }
        .stButton > button {
            background: linear-gradient(135deg, rgba(14, 165, 233, 0.35), rgba(16, 185, 129, 0.28)) !important;
            color: #ffffff !important;
            border: 1px solid rgba(56, 189, 248, 0.65) !important;
            font-weight: 600;
        }
        .stButton > button:hover {
            border-color: #7dd3fc !important;
            background: linear-gradient(135deg, rgba(14, 165, 233, 0.5), rgba(16, 185, 129, 0.4)) !important;
        }
        iframe[title="st.iframe"] {
            position: fixed;
            inset: 0;
            width: 100vw !important;
            height: 100vh !important;
            z-index: 0;
            pointer-events: none;
            opacity: 0.92;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    html = _HTML_TEMPLATE.replace("__MOTIF__", safe_label)
    components.html(html, height=0, scrolling=False)
