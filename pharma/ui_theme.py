import json
import streamlit as st
import streamlit.components.v1 as components

_PEPTIDE_RESIDUES = [
    {"code": "N", "name": "Asn", "full": "Asparagine", "color": "#38bdf8", "bond": "56, 189, 248"},
    {"code": "A", "name": "Ala", "full": "Alanine",    "color": "#2dd4bf", "bond": "45, 212, 191"},
    {"code": "N", "name": "Asn", "full": "Asparagine", "color": "#38bdf8", "bond": "56, 189, 248"},
    {"code": "C", "name": "Cys", "full": "Cysteine",   "color": "#f59e0b", "bond": "245, 158, 11"},
    {"code": "Y", "name": "Tyr", "full": "Tyrosine",   "color": "#c084fc", "bond": "192, 132, 252"},
]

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
  const RESIDUES = __RESIDUES__;
  const canvas = document.getElementById('dna');
  const ctx = canvas.getContext('2d');
  let w, h, t = 0;
  const bases = ['A', 'T', 'G', 'C'];

  function resize() {
    w = canvas.width = window.innerWidth;
    h = canvas.height = window.innerHeight;
  }
  window.addEventListener('resize', resize);
  resize();

  const nodes = 30;
  const ligands = Array.from({ length: 16 }, () => ({
    x: Math.random() * window.innerWidth,
    y: Math.random() * window.innerHeight,
    r: Math.random() * 1.6 + 0.8,
    vx: (Math.random() - 0.5) * 0.25,
    vy: (Math.random() - 0.5) * 0.25,
  }));

  function drawPeptideChain() {
    if (!RESIDUES.length) return;
    ctx.save();

    const startX = Math.max(48, w * 0.08);
    const baseY = Math.max(240, h * 0.74);
    const spacing = Math.min(132, Math.max(84, (w * 0.56) / Math.max(RESIDUES.length - 1, 1)));

    // Subtle sequence header indicating N-A-N-C-Y
    const seqStr = RESIDUES.map((r) => r.code).join('-');
    ctx.font = '600 11px monospace';
    ctx.textAlign = 'left';
    ctx.fillStyle = 'rgba(148, 163, 184, 0.68)';
    ctx.fillText(`PEPTIDE · ${seqStr}  (N-term -> Asn-Ala-Asn-Cys-Tyr -> C-term)`, startX, baseY - 68);

    const pts = RESIDUES.map((res, i) => {
      const wave = Math.sin(t * 1.25 + i * 0.9) * 14;
      return {
        x: startX + i * spacing,
        y: baseY + wave,
        res,
        idx: i,
      };
    });

    // Peptide N-C-alpha backbone bonds
    for (let i = 0; i < pts.length - 1; i++) {
      const a = pts[i];
      const b = pts[i + 1];
      const grad = ctx.createLinearGradient(a.x, a.y, b.x, b.y);
      grad.addColorStop(0, `rgba(${a.res.bond}, 0.45)`);
      grad.addColorStop(1, `rgba(${b.res.bond}, 0.45)`);

      ctx.beginPath();
      ctx.moveTo(a.x, a.y);
      ctx.lineTo(b.x, b.y);
      ctx.strokeStyle = grad;
      ctx.lineWidth = 2.4;
      ctx.stroke();

      // Peptide bond midpoint tick
      const mx = (a.x + b.x) / 2;
      const my = (a.y + b.y) / 2;
      ctx.beginPath();
      ctx.arc(mx, my, 2.2, 0, Math.PI * 2);
      ctx.fillStyle = 'rgba(226, 232, 240, 0.42)';
      ctx.fill();
    }

    // Residues, side-chain R-group stems, and compact 1-letter + 3-letter tags
    pts.forEach((p) => {
      const dir = p.idx % 2 === 0 ? -1 : 1;
      const sideX = p.x + dir * 18;
      const sideY = p.y + dir * 34;

      // R-group side chain
      ctx.beginPath();
      ctx.moveTo(p.x, p.y);
      ctx.lineTo(sideX, sideY);
      ctx.strokeStyle = `rgba(${p.res.bond}, 0.34)`;
      ctx.lineWidth = 1.4;
      ctx.stroke();

      ctx.beginPath();
      ctx.arc(sideX, sideY, 3.5, 0, Math.PI * 2);
      ctx.fillStyle = `rgba(${p.res.bond}, 0.65)`;
      ctx.fill();

      // Soft halo around C-alpha node
      const pulse = 0.85 + 0.15 * Math.sin(t * 2.1 + p.idx);
      ctx.beginPath();
      ctx.arc(p.x, p.y, 18 * pulse, 0, Math.PI * 2);
      ctx.fillStyle = `rgba(${p.res.bond}, 0.14)`;
      ctx.fill();

      // Main residue node
      ctx.beginPath();
      ctx.arc(p.x, p.y, 7.5, 0, Math.PI * 2);
      ctx.fillStyle = p.res.color;
      ctx.fill();

      // Letter inside node
      ctx.font = '700 10px monospace';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillStyle = '#04101f';
      ctx.fillText(p.res.code, p.x, p.y + 0.5);

      // Compact residue label below/above
      ctx.font = '600 11px monospace';
      ctx.fillStyle = 'rgba(226, 232, 240, 0.72)';
      ctx.fillText(`${p.res.name}${p.idx + 1}`, p.x, p.y + (dir > 0 ? -22 : 24));
    });

    ctx.restore();
  }

  function draw() {
    ctx.clearRect(0, 0, w, h);

    // Ambient molecular drift
    for (let i = 0; i < ligands.length; i++) {
      const a = ligands[i];
      a.x += a.vx; a.y += a.vy;
      if (a.x < 0 || a.x > w) a.vx *= -1;
      if (a.y < 0 || a.y > h) a.vy *= -1;

      for (let j = i + 1; j < ligands.length; j++) {
        const b = ligands[j];
        const dist = Math.hypot(a.x - b.x, a.y - b.y);
        if (dist < 110) {
          ctx.beginPath();
          ctx.moveTo(a.x, a.y);
          ctx.lineTo(b.x, b.y);
          ctx.strokeStyle = `rgba(56, 189, 248, ${(1 - dist / 110) * 0.09})`;
          ctx.lineWidth = 1;
          ctx.stroke();
        }
      }

      ctx.beginPath();
      ctx.arc(a.x, a.y, a.r, 0, Math.PI * 2);
      ctx.fillStyle = 'rgba(125, 211, 252, 0.25)';
      ctx.fill();
    }

    drawPeptideChain();

    // DNA double helix on the right edge
    const cx = w * 0.88;
    const amp = Math.min(w * 0.06, 78);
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
      ctx.strokeStyle = `rgba(45, 212, 191, ${0.14 + 0.12 * Math.abs(z1)})`;
      ctx.lineWidth = 1.2;
      ctx.stroke();

      const bIdx = i % 4;
      const pair = ['T', 'A', 'C', 'G'][bIdx];
      ctx.fillStyle = 'rgba(203, 213, 225, 0.26)';
      ctx.fillText(`${bases[bIdx]}·${pair}`, (x1 + x2) / 2, y - 6);

      ctx.beginPath();
      ctx.arc(x1, y, 3.0 + (z1 + 1) * 1.4, 0, Math.PI * 2);
      ctx.fillStyle = 'rgba(56, 189, 248, 0.65)';
      ctx.fill();

      ctx.beginPath();
      ctx.arc(x2, y, 3.0 + (-z1 + 1) * 1.4, 0, Math.PI * 2);
      ctx.fillStyle = 'rgba(192, 132, 252, 0.62)';
      ctx.fill();
    }

    t += 0.018;
    requestAnimationFrame(draw);
  }
  draw();
</script>
</body>
</html>"""


def apply_dna_background(peptide_sequence: str = "NANCY") -> None:
    """Injects high-contrast lab typography, alert contrast fixes, and an N-A-N-C-Y peptide canvas."""
    seq_clean = "".join(ch for ch in (peptide_sequence or "NANCY").upper() if ch.isalpha())[:8]
    by_code = {item["code"]: item for item in _PEPTIDE_RESIDUES}
    fallback = {"code": "X", "name": "Res", "full": "Residue", "color": "#94a3b8", "bond": "148, 163, 184"}
    residues = [dict(by_code.get(ch, fallback)) for ch in (seq_clean or "NANCY")]
    residues_json = json.dumps(residues)

    st.markdown(
        """
        <style>
        :root {
            --surface-glass: rgba(10, 21, 40, 0.88);
            --border-cyan: rgba(56, 189, 248, 0.40);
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
            background: rgba(5, 11, 22, 0.85);
            backdrop-filter: blur(10px);
            border-bottom: 1px solid rgba(148, 163, 184, 0.16);
        }
        .stApp, .stApp p, .stApp span, .stApp label, .stApp div, .stMarkdown {
            color: var(--text-primary);
        }
        .stApp h1, .stApp h2, .stApp h3 {
            color: #ffffff !important;
            letter-spacing: -0.01em;
            text-shadow: 0 2px 12px rgba(2, 6, 23, 0.85);
        }
        .stApp .stCaption, [data-testid="stCaptionContainer"] {
            color: var(--text-secondary) !important;
        }
        /* Keep info/warning/error banners dark-glass with readable text */
        [data-testid="stAlert"], .stAlert {
            background: rgba(15, 29, 53, 0.92) !important;
            color: #f8fafc !important;
            border: 1px solid rgba(56, 189, 248, 0.45) !important;
        }
        [data-testid="stAlert"] p, [data-testid="stAlert"] div {
            color: #f8fafc !important;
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
            opacity: 0.88;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    html = _HTML_TEMPLATE.replace("__RESIDUES__", residues_json)
    components.html(html, height=0, scrolling=False)
