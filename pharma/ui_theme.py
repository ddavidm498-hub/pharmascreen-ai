import streamlit as st
import streamlit.components.v1 as components


def apply_dna_background() -> None:
    """Injects a dark-lab aesthetic theme and an animated DNA helix canvas behind Streamlit."""
    st.markdown(
        """
        <style>
        .stApp {
            background: radial-gradient(circle at 20% 20%, #0b1628 0%, #060b14 55%, #03060c 100%);
            color: #e6f1ff;
        }
        /* Keep main content crisp & readable above the animated canvas */
        [data-testid="stAppViewContainer"] > .main {
            position: relative;
            z-index: 1;
            background: transparent;
        }
        [data-testid="stHeader"] {
            background: rgba(6, 11, 20, 0.55);
            backdrop-filter: blur(8px);
        }
        /* Subtle glass cards for tabs/expanders/alerts */
        .stTabs [data-baseweb="tab-list"] {
            gap: 12px;
            background: rgba(12, 24, 44, 0.55);
            padding: 6px 12px;
            border-radius: 12px;
            border: 1px solid rgba(56, 189, 248, 0.2);
            backdrop-filter: blur(8px);
        }
        .stTabs [data-baseweb="tab"] {
            color: #94a3b8;
            font-weight: 600;
        }
        .stTabs [aria-selected="true"] {
            color: #38bdf8 !important;
        }
        /* Hide the tiny iframe container height while letting canvas fill viewport */
        iframe[title="st.iframe"] {
            position: fixed;
            inset: 0;
            width: 100vw !important;
            height: 100vh !important;
            z-index: 0;
            pointer-events: none;
            opacity: 0.42;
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

          function resize() {
            w = canvas.width = window.innerWidth;
            h = canvas.height = window.innerHeight;
          }
          window.addEventListener('resize', resize);
          resize();

          const nodes = 38;
          const particles = Array.from({ length: 36 }, () => ({
            x: Math.random() * window.innerWidth,
            y: Math.random() * window.innerHeight,
            r: Math.random() * 1.8 + 0.6,
            vx: (Math.random() - 0.5) * 0.35,
            vy: (Math.random() - 0.5) * 0.35,
          }));

          function draw() {
            ctx.clearRect(0, 0, w, h);

            // Floating molecular nodes
            for (const p of particles) {
              p.x += p.vx; p.y += p.vy;
              if (p.x < 0 || p.x > w) p.vx *= -1;
              if (p.y < 0 || p.y > h) p.vy *= -1;
              ctx.beginPath();
              ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
              ctx.fillStyle = 'rgba(56, 189, 248, 0.35)';
              ctx.fill();
            }

            // Diagonal glowing DNA double helix
            const cx = w * 0.78;
            const amp = Math.min(w * 0.08, 95);
            const spacing = h / (nodes - 4);

            for (let i = 0; i < nodes; i++) {
              const y = i * spacing - spacing * 2;
              const phase = t + i * 0.32;
              const x1 = cx + Math.sin(phase) * amp;
              const x2 = cx + Math.sin(phase + Math.PI) * amp;
              const z1 = Math.cos(phase);
              const z2 = Math.cos(phase + Math.PI);

              // Base-pair rung
              ctx.beginPath();
              ctx.moveTo(x1, y);
              ctx.lineTo(x2, y);
              ctx.strokeStyle = `rgba(94, 234, 212, ${0.14 + 0.14 * Math.abs(z1)})`;
              ctx.lineWidth = 1.4;
              ctx.stroke();

              // Strand A node
              ctx.beginPath();
              ctx.arc(x1, y, 3.2 + (z1 + 1) * 2.0, 0, Math.PI * 2);
              ctx.fillStyle = `rgba(56, 189, 248, ${0.35 + (z1 + 1) * 0.3})`;
              ctx.fill();

              // Strand B node
              ctx.beginPath();
              ctx.arc(x2, y, 3.2 + (z2 + 1) * 2.0, 0, Math.PI * 2);
              ctx.fillStyle = `rgba(167, 139, 250, ${0.35 + (z2 + 1) * 0.3})`;
              ctx.fill();
            }

            t += 0.022;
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
