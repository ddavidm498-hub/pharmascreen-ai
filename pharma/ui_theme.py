import streamlit as st
import streamlit.components.v1 as components


def apply_dna_background() -> None:
    """Injects high-contrast lab typography and an interactive DNA + ligand-bond canvas."""
    st.markdown(
        """
        <style>
        :root {
            --bg-deep: #050b16;
            --surface-glass: rgba(10, 21, 40, 0.82);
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
            background: rgba(5, 11, 22, 0.78);
            backdrop-filter: blur(10px);
            border-bottom: 1px solid rgba(148, 163, 184, 0.16);
        }

        /* High-contrast typography across all Streamlit widgets */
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

        /* Tabs: make unselected tabs clearly readable */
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

        /* Inputs, number boxes, and radio labels */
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

        /* Buttons */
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

        /* Subtle readability scrim over canvas */
        iframe[title="st.iframe"] {
            position: fixed;
            inset: 0;
            width: 100vw !important;
            height: 100vh !important;
            z-index: 0;
            pointer-events: none;
            opacity: 0.58;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    components.html(
        """
        <!DOCTYPE html>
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

          const nodes = 34;
          const ligands = Array.from({ length: 28 }, () => ({
            x: Math.random() * window.innerWidth,
            y: Math.random() * window.innerHeight,
            r: Math.random() * 2.2 + 1.0,
            vx: (Math.random() - 0.5) * 0.42,
            vy: (Math.random() - 0.5) * 0.42,
          }));

          function draw() {
            ctx.clearRect(0, 0, w, h);

            // Ligand bond network (subtle constellation)
            for (let i = 0; i < ligands.length; i++) {
              const a = ligands[i];
              a.x += a.vx; a.y += a.vy;
              if (a.x < 0 || a.x > w) a.vx *= -1;
              if (a.y < 0 || a.y > h) a.vy *= -1;

              for (let j = i + 1; j < ligands.length; j++) {
                const b = ligands[j];
                const dist = Math.hypot(a.x - b.x, a.y - b.y);
                if (dist < 135) {
                  ctx.beginPath();
                  ctx.moveTo(a.x, a.y);
                  ctx.lineTo(b.x, b.y);
                  ctx.strokeStyle = `rgba(56, 189, 248, ${(1 - dist / 135) * 0.16})`;
                  ctx.lineWidth = 1;
                  ctx.stroke();
                }
              }

              ctx.beginPath();
              ctx.arc(a.x, a.y, a.r, 0, Math.PI * 2);
              ctx.fillStyle = 'rgba(125, 211, 252, 0.45)';
              ctx.fill();
            }

            // DNA double helix with base-pair code rungs
            const cx = w * 0.80;
            const amp = Math.min(w * 0.085, 105);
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

              // Rung + base-pair letters
              ctx.beginPath();
              ctx.moveTo(x1, y);
              ctx.lineTo(x2, y);
              ctx.strokeStyle = `rgba(45, 212, 191, ${0.18 + 0.16 * Math.abs(z1)})`;
              ctx.lineWidth = 1.4;
              ctx.stroke();

              const bIdx = i % 4;
              const pair = ['T', 'A', 'C', 'G'][bIdx];
              const mx = (x1 + x2) / 2;
              ctx.fillStyle = 'rgba(226, 232, 240, 0.35)';
              ctx.fillText(`${bases[bIdx]}·${pair}`, mx, y - 6);

              // Strand A
              ctx.beginPath();
              ctx.arc(x1, y, 3.6 + (z1 + 1) * 1.8, 0, Math.PI * 2);
              ctx.fillStyle = 'rgba(56, 189, 248, 0.82)';
              ctx.fill();

              // Strand B
              ctx.beginPath();
              ctx.arc(x2, y, 3.6 + (-z1 + 1) * 1.8, 0, Math.PI * 2);
              ctx.fillStyle = 'rgba(192, 132, 252, 0.80)';
              ctx.fill();
            }

            t += 0.02;
            requestAnimationFrame(draw);
          }
          draw();
        </script>
        </body>
        </html>
        """,
        height=0,
        scrolling=False,
    )
