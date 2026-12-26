import json
import streamlit as st
import streamlit.components.v1 as components


def apply_dna_background(motif_label: str = "NANCY") -> None:
    """Injects high-contrast lab typography and a DNA + ligand + peptide-motif canvas."""
    safe_label = json.dumps((motif_label or "NANCY").strip().upper()[:16])

    st.markdown(
        """
        <style>
        :root {
            --bg-deep: #050b16;
            --surface-glass: rgba(10, 21, 40, 0.84);
            --border-cyan: rgba(56, 189, 248, 0.34);
            --text-primary: #f1f5f9;
            --text-secondary: #cbd5e1;
            --accent-cyan: #38bdf8;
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
            background: rgba(5, 11, 22, 0.80);
            backdrop-filter: blur(10px);
            border-bottom: 1px solid rgba(148, 163, 184, 0.16);
        }

        .stApp, .stApp p, .stApp span, .stApp label, .stApp div, .stMarkdown {
            color: var(--text-primary);
        }
        .stApp h1, .stApp h2, .stApp h3 {
            color: #f8fafc !important;
            letter-spacing: -0.01em;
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
            color: #cbd5e1 !important;
            font-weight: 600;
            border-radius: 8px;
            padding: 6px 14px;
        }
        .stTabs [data-baseweb="tab"]:hover {
            color: #ffffff !important;
            background: rgba(56, 189, 248, 0.14);
        }
        .stTabs [aria-selected="true"] {
            color: #38bdf8 !important;
            background: rgba(56, 189, 248, 0.18) !important;
        }

        .stTextInput input, .stNumberInput input, .stSelectbox div[data-baseweb="select"] > div {
            background-color: #0d1b31 !important;
            color: #f8fafc !important;
            border: 1px solid rgba(56, 189, 248, 0.42) !important;
        }
        .stNumberInput button {
            background-color: #132642 !important;
            color: #e2e8f0 !important;
            border-color: rgba(56, 189, 248, 0.35) !important;
        }
        .stRadio label p, .stCheckbox label p {
            color: #e2e8f0 !important;
            font-weight: 500;
        }

        .stButton > button {
            background: linear-gradient(135deg, rgba(14, 165, 233, 0.25), rgba(16, 185, 129, 0.22)) !important;
            color: #f8fafc !important;
            border: 1px solid rgba(56, 189, 248, 0.55) !important;
            font-weight: 600;
        }
        .stButton > button:hover {
            border-color: #7dd3fc !important;
            background: linear-gradient(135deg, rgba(14, 165, 233, 0.4), rgba(16, 185, 129, 0.32)) !important;
        }

        iframe[title="st.iframe"] {
            position: fixed;
            inset: 0;
            width: 100vw !important;
            height: 100vh !important;
            z-index: 0;
            pointer-events: none;
            opacity: 0.62;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    components.html(
        f"""
        <!DOCTYPE html>
        <html>
        <head>
        <style>
          html, body {{
            margin: 0; padding: 0; overflow: hidden; background: transparent;
            width: 100%; height: 100%;
          }}
          canvas {{ display: block; width: 100vw; height: 100vh; }}
        </style>
        </head>
        <body>
        <canvas id="dna"></canvas>
        <script>
          const MOTIF = {safe_label};
          const canvas = document.getElementById('dna');
          const ctx = canvas.getContext('2d');
          let w, h, t = 0;
          const bases = ['A', 'T', 'G', 'C'];

          function resize() {{
            w = canvas.width = window.innerWidth;
            h = canvas.height = window.innerHeight;
          }}
          window.addEventListener('resize', resize);
          resize();

          const nodes = 34;
          const ligands = Array.from({{ length: 26 }}, () => ({{
            x: Math.random() * window.innerWidth,
            y: Math.random() * window.innerHeight,
            r: Math.random() * 2.1 + 1.0,
            vx: (Math.random() - 0.5) * 0.38,
            vy: (Math.random() - 0.5) * 0.38,
          }}));

          function drawPeptideMotif() {{
            const chars = MOTIF.split('');
            if (!chars.length) return;

            const baseX = w * 0.14;
            const baseY = h * 0.80;
            const step = Math.min(72, Math.max(44, (w * 0.42) / chars.length));
            const ribbonPts = [];

            // Header tag like a PDB chain annotation
            ctx.save();
            ctx.font = '600 11px monospace';
            ctx.fillStyle = 'rgba(125, 211, 252, 0.24)';
            ctx.textAlign = 'left';
            ctx.fillText(`MOTIF · CHAIN_N (${{MOTIF}} · Cα BACKBONE)`, baseX, baseY - 58);

            // Compute undulating C-alpha residue anchors
            for (let i = 0; i < chars.length; i++) {{
              const phase = t * 1.15 + i * 0.72;
              const x = baseX + i * step + Math.cos(phase) * 4;
              const y = baseY + Math.sin(phase) * 14;
              ribbonPts.push({{ x, y, ch: chars[i], phase }});
            }}

            // Peptide backbone ribbon
            ctx.beginPath();
            ribbonPts.forEach((p, idx) => {{
              if (idx === 0) ctx.moveTo(p.x, p.y);
              else ctx.lineTo(p.x, p.y);
            }});
            ctx.strokeStyle = 'rgba(45, 212, 191, 0.22)';
            ctx.lineWidth = 2.2;
            ctx.stroke();

            // Side-chain ticks & residue spheres + letter motif
            ribbonPts.forEach((p, idx) => {{
              const sideY = p.y + (idx % 2 === 0 ? -24 : 24);
              ctx.beginPath();
              ctx.moveTo(p.x, p.y);
              ctx.lineTo(p.x, sideY);
              ctx.strokeStyle = 'rgba(192, 132, 252, 0.20)';
              ctx.lineWidth = 1.2;
              ctx.stroke();

              ctx.beginPath();
              ctx.arc(p.x, sideY, 3.2, 0, Math.PI * 2);
              ctx.fillStyle = 'rgba(192, 132, 252, 0.34)';
              ctx.fill();

              // C-alpha glow halo
              const pulse = 0.14 + 0.05 * Math.sin(t * 2.0 + idx);
              ctx.beginPath();
              ctx.arc(p.x, p.y, 26, 0, Math.PI * 2);
              ctx.fillStyle = `rgba(56, 189, 248, ${{pulse * 0.35}})`;
              ctx.fill();

              // Residue letter styled as a structural watermark
              ctx.font = '700 44px "Segoe UI", system-ui, sans-serif';
              ctx.textAlign = 'center';
              ctx.textBaseline = 'middle';
              ctx.strokeStyle = 'rgba(56, 189, 248, 0.26)';
              ctx.lineWidth = 1.2;
              ctx.strokeText(p.ch, p.x, p.y);
              ctx.fillStyle = 'rgba(226, 232, 240, 0.11)';
              ctx.fillText(p.ch, p.x, p.y);
            }});
            ctx.restore();
          }}

          function draw() {{
            ctx.clearRect(0, 0, w, h);

            drawPeptideMotif();

            // Ligand bond network
            for (let i = 0; i < ligands.length; i++) {{
              const a = ligands[i];
              a.x += a.vx; a.y += a.vy;
              if (a.x < 0 || a.x > w) a.vx *= -1;
              if (a.y < 0 || a.y > h) a.vy *= -1;

              for (let j = i + 1; j < ligands.length; j++) {{
                const b = ligands[j];
                const dist = Math.hypot(a.x - b.x, a.y - b.y);
                if (dist < 130) {{
                  ctx.beginPath();
                  ctx.moveTo(a.x, a.y);
                  ctx.lineTo(b.x, b.y);
                  ctx.strokeStyle = `rgba(56, 189, 248, ${{(1 - dist / 130) * 0.14}})`;
                  ctx.lineWidth = 1;
                  ctx.stroke();
                }}
              }}

              ctx.beginPath();
              ctx.arc(a.x, a.y, a.r, 0, Math.PI * 2);
              ctx.fillStyle = 'rgba(125, 211, 252, 0.42)';
              ctx.fill();
            }}

            // DNA double helix with base-pair rungs
            const cx = w * 0.82;
            const amp = Math.min(w * 0.08, 100);
            const spacing = h / (nodes - 4);
            ctx.font = '600 10px monospace';
            ctx.textAlign = 'center';
            ctx.textBaseline = 'middle';

            for (let i = 0; i < nodes; i++) {{
              const y = i * spacing - spacing * 2;
              const phase = t + i * 0.34;
              const x1 = cx + Math.sin(phase) * amp;
              const x2 = cx + Math.sin(phase + Math.PI) * amp;
              const z1 = Math.cos(phase);

              ctx.beginPath();
              ctx.moveTo(x1, y);
              ctx.lineTo(x2, y);
              ctx.strokeStyle = `rgba(45, 212, 191, ${{0.16 + 0.14 * Math.abs(z1)}})`;
              ctx.lineWidth = 1.4;
              ctx.stroke();

              const bIdx = i % 4;
              const pair = ['T', 'A', 'C', 'G'][bIdx];
              const mx = (x1 + x2) / 2;
              ctx.fillStyle = 'rgba(226, 232, 240, 0.30)';
              ctx.fillText(`${{bases[bIdx]}}·${{pair}}`, mx, y - 6);

              ctx.beginPath();
              ctx.arc(x1, y, 3.5 + (z1 + 1) * 1.7, 0, Math.PI * 2);
              ctx.fillStyle = 'rgba(56, 189, 248, 0.78)';
              ctx.fill();

              ctx.beginPath();
              ctx.arc(x2, y, 3.5 + (-z1 + 1) * 1.7, 0, Math.PI * 2);
              ctx.fillStyle = 'rgba(192, 132, 252, 0.76)';
              ctx.fill();
            }}

            t += 0.02;
            requestAnimationFrame(draw);
          }}
          draw();
        </script>
        </body>
        </html>
        """,
        height=0,
        scrolling=False,
    )
