"""Premium dark theme CSS for the mining control dashboard."""

PREMIUM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap');

:root {
  color-scheme: dark;
  --bg: #080A0E;
  --surface: #10141B;
  --card: #151922;
  --elevated: #1B212C;
  --accent: #F7931A;
  --accent-soft: #FFAA32;
  --text: #F4F5F7;
  --muted: #9299A5;
  --success: #22C55E;
  --warning: #F59E0B;
  --danger: #EF4444;
  --border: #242B36;
}

html, body, .stApp {
  background: var(--bg);
  color: var(--text);
  font-family: Inter, sans-serif;
}

.stApp {
  background-image:
    radial-gradient(circle at 78% 0%, rgba(247,147,26,.055), transparent 26%),
    radial-gradient(circle at 10% 88%, rgba(255,170,50,.035), transparent 24%);
  background-attachment: fixed;
}

footer[data-testid="stFooter"],
#MainMenu {
  visibility: hidden;
}

header[data-testid="stHeader"] {
  visibility: visible;
  background: rgba(8,10,14,.92);
  border-bottom: 1px solid rgba(146,153,165,.12);
  backdrop-filter: blur(12px);
}

header[data-testid="stHeader"] [data-testid="stToolbar"],
header[data-testid="stHeader"] [data-testid="stDecoration"],
header[data-testid="stHeader"] [data-testid="stStatusWidget"] {
  visibility: hidden;
}

header[data-testid="stHeader"] [data-testid="stExpandSidebarButton"],
button[data-testid="stSidebarCollapseButton"] {
  visibility: visible;
  z-index: 1002;
  color: var(--accent);
  background: var(--card);
  border: 1px solid var(--border);
  border-radius: 8px;
  transition: border-color .18s ease, background .18s ease;
}

[data-testid="stSidebar"] {
  background: var(--bg);
  border-right: 1px solid rgba(146,153,165,.12);
}

[data-testid="stSidebar"] > div {
  padding: 1.25rem 1rem 1.5rem;
}

[data-testid="stSidebar"] [data-testid="stImage"] {
  display: flex;
  justify-content: center;
  margin-bottom: 18px;
}

[data-testid="stSidebar"] [data-testid="stImage"] img {
  width: 174px !important;
  height: 174px !important;
  object-fit: contain;
  border-radius: 16px;
  border: 1px solid rgba(247,147,26,.28);
  box-shadow: 0 10px 32px rgba(0,0,0,.38);
}

[data-testid="stVerticalBlockBorderWrapper"] {
  background: var(--card);
  border: 1px solid rgba(146,153,165,.16) !important;
  border-radius: 14px !important;
  box-shadow: 0 12px 34px rgba(0,0,0,.22);
  overflow: hidden;
  transition: border-color .18s ease, transform .18s ease;
}

[data-testid="stVerticalBlockBorderWrapper"] > div {
  background: transparent;
}

[data-testid="stVerticalBlockBorderWrapper"]:hover {
  border-color: rgba(247,147,26,.30) !important;
  transform: translateY(-1px);
}

[data-testid="stMetric"] {
  background: transparent;
  border: 0;
  min-height: 112px;
  padding: 10px 12px;
}

[data-testid="stMetric"]:hover {
  background: rgba(27,33,44,.42);
}

[data-testid="stMetricLabel"] {
  color: var(--muted);
  font-size: 12px;
  letter-spacing: .035em;
  text-transform: uppercase;
}

[data-testid="stMetricValue"],
[data-testid="stMetricDelta"] {
  color: var(--text);
  font-family: "JetBrains Mono", monospace;
  font-variant-numeric: tabular-nums;
}

[data-testid="stMetricValue"] {
  font-weight: 600;
}

[data-testid="stMetricDelta"] {
  font-size: 12px;
}

[data-testid="stPlotlyChart"] {
  background: var(--card);
  border-radius: 12px;
  overflow: hidden;
}

[data-testid="stPlotlyChart"] > div {
  border-radius: 12px;
}

[data-testid="stDataFrame"] {
  border: 1px solid var(--border);
  border-radius: 12px;
  overflow: hidden;
}

[data-testid="stDataFrame"],
[data-testid="stDataFrame"] * {
  font-family: "JetBrains Mono", monospace;
  font-variant-numeric: tabular-nums;
}

[data-testid="stExpander"] {
  background: var(--surface);
  border: 1px solid rgba(146,153,165,.14);
  border-radius: 12px;
  overflow: hidden;
}

[data-testid="stExpander"]:hover {
  border-color: rgba(247,147,26,.26);
}

[data-testid="stExpander"] summary {
  color: var(--text);
  font-weight: 600;
}

[data-testid="stExpander"] summary:hover {
  color: var(--accent-soft);
}

[data-testid="stSelectbox"],
[data-testid="stTextInput"],
[data-testid="stNumberInput"],
[data-testid="stTextArea"] {
  background: var(--surface);
  border-radius: 9px;
}

div[data-baseweb="select"] > div,
div[data-baseweb="input"] {
  background: var(--surface) !important;
  border-color: rgba(146,153,165,.22) !important;
  border-radius: 9px !important;
  color: var(--text) !important;
  transition: border-color .18s ease, box-shadow .18s ease;
}

div[data-baseweb="select"] > div:hover,
div[data-baseweb="input"]:hover {
  border-color: rgba(247,147,26,.42) !important;
}

div[data-baseweb="select"] > div:focus-within,
div[data-baseweb="input"]:focus-within,
textarea:focus,
input:focus {
  border-color: var(--accent) !important;
  box-shadow: 0 0 0 2px rgba(247,147,26,.14) !important;
  outline: none !important;
}

[data-testid="stSlider"] [data-baseweb="slider"] div {
  background: var(--accent);
}

[data-testid="stToggle"] [role="checkbox"] {
  border-radius: 999px;
}

[data-testid="stPopover"] {
  background: var(--elevated);
  border: 1px solid rgba(146,153,165,.18);
  border-radius: 12px;
  box-shadow: 0 18px 46px rgba(0,0,0,.42);
}

[data-testid="stNotification"] {
  background: var(--elevated);
  border: 1px solid rgba(146,153,165,.18);
  border-radius: 12px;
  color: var(--text);
  box-shadow: 0 16px 40px rgba(0,0,0,.36);
}

[data-testid="stAlert"] {
  background: var(--surface);
  border: 1px solid rgba(146,153,165,.18);
  border-radius: 12px;
  color: var(--text);
}

[data-testid="stAlert"][kind="success"] {
  border-color: rgba(34,197,94,.35);
}

[data-testid="stAlert"][kind="warning"] {
  border-color: rgba(245,158,11,.38);
}

[data-testid="stAlert"][kind="error"] {
  border-color: rgba(239,68,68,.42);
}

.stButton > button,
.stDownloadButton > button {
  border: 1px solid rgba(146,153,165,.18);
  border-radius: 9px;
  background: var(--surface);
  color: var(--text);
  font-weight: 600;
  transition: border-color .18s ease, background .18s ease, transform .18s ease;
}

.stButton > button:focus-visible,
.stDownloadButton > button:focus-visible,
button[data-baseweb="tab"]:focus-visible {
  outline: 2px solid var(--accent-soft);
  outline-offset: 2px;
}

.stButton > button:hover,
.stDownloadButton > button:hover {
  border-color: rgba(247,147,26,.55);
  background: #181D26;
  transform: translateY(-1px);
}

.stButton > button[kind="primary"] {
  background: var(--accent);
  border-color: var(--accent);
  color: #080A0E;
  box-shadow: 0 8px 24px rgba(247,147,26,.14);
}

button[data-baseweb="tab"] {
  border-radius: 9px 9px 0 0;
  color: var(--muted);
  font-weight: 600;
}

button[data-baseweb="tab"][aria-selected="true"] {
  color: var(--accent);
  border-bottom-color: var(--accent);
}

button[data-baseweb="tab"] {
  transition: color .18s ease, border-color .18s ease, background .18s ease;
}

[data-testid="stButtonGroup"] button,
[data-testid="stButtonGroup"] [role="button"] {
  min-width: 86px;
  padding: 7px 12px;
  white-space: nowrap;
}

[data-testid="stButtonGroup"] button:hover,
[data-testid="stButtonGroup"] [role="button"]:hover {
  border-color: rgba(247,147,26,.52);
  color: var(--accent-soft);
}

.premium-header {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 20px;
  margin: 8px 0 20px;
  padding: 21px 24px;
  border: 1px solid rgba(146,153,165,.14);
  border-radius: 14px;
  background:
    linear-gradient(105deg, rgba(247,147,26,.055), transparent 42%),
    var(--surface);
  overflow: hidden;
}

.premium-header::after {
  content: "";
  position: absolute;
  inset: auto -40px -70px auto;
  width: 180px;
  height: 180px;
  border: 1px solid rgba(247,147,26,.16);
  border-radius: 50%;
  animation: premium-pulse 7s ease-in-out infinite;
}

@keyframes premium-pulse {
  0%, 100% { transform: scale(.94); opacity: .45; }
  50% { transform: scale(1.08); opacity: .78; }
}

.premium-header h1 {
  margin: 0;
  color: var(--text);
  font-size: clamp(26px, 3vw, 38px);
  line-height: 1.12;
  letter-spacing: -.035em;
}

.premium-header p {
  margin: 6px 0 0;
  color: var(--muted);
}

.live-status {
  display: flex;
  align-items: center;
  gap: 8px;
  color: var(--muted);
  font-family: "JetBrains Mono", monospace;
  font-size: 12px;
  white-space: nowrap;
}

.live-status__dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--success);
  box-shadow: 0 0 12px rgba(34,197,94,.42);
}

.kpi-icon {
  display: inline-grid;
  place-items: center;
  width: 36px;
  height: 36px;
  margin-bottom: 8px;
  border: 1px solid rgba(247,147,26,.38);
  border-radius: 50%;
  background: rgba(247,147,26,.10);
  color: var(--accent);
}

.kpi-icon svg {
  width: 18px;
  height: 18px;
  stroke: currentColor;
  fill: none;
  stroke-width: 1.8;
}

.hardware-overview {
  display: grid;
  grid-template-columns: 150px 1fr;
  gap: 20px;
  align-items: center;
  padding: 18px;
}

.hardware-overview__icon {
  width: 100%;
}

.hardware-overview__name {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 14px;
  color: var(--text);
  font-size: 18px;
  font-weight: 600;
}

.status-pill {
  padding: 4px 9px;
  border-radius: 999px;
  background: rgba(34,197,94,.12);
  color: var(--success);
  font-size: 11px;
  font-weight: 600;
}

.status-pill--warning {
  background: rgba(247,147,26,.12);
  color: var(--accent);
}

.hardware-spec {
  display: flex;
  justify-content: space-between;
  gap: 14px;
  padding: 7px 0;
  border-bottom: 1px solid rgba(146,153,165,.12);
  color: var(--muted);
  font-family: "JetBrains Mono", monospace;
  font-size: 12px;
  font-variant-numeric: tabular-nums;
}

.hardware-spec:last-child {
  border-bottom: 0;
}

.hardware-spec strong {
  color: var(--text);
  font-weight: 500;
  text-align: right;
}

.activity-feed {
  padding: 10px 18px 16px;
}

.activity-row {
  display: grid;
  grid-template-columns: 28px 1fr auto;
  gap: 10px;
  align-items: center;
  padding: 10px 0;
  border-bottom: 1px solid rgba(146,153,165,.12);
}

.activity-row:last-child {
  border-bottom: 0;
}

.activity-icon {
  display: grid;
  place-items: center;
  width: 26px;
  height: 26px;
  border-radius: 50%;
  background: rgba(247,147,26,.12);
  color: var(--accent);
}

.activity-copy {
  color: var(--text);
  font-size: 12px;
}

.activity-detail,
.activity-time {
  color: var(--muted);
  font-family: "JetBrains Mono", monospace;
  font-size: 11px;
}

.system-status-row {
  display: flex;
  align-items: center;
  gap: 9px;
  padding: 7px 0;
  color: var(--muted);
  font-size: 12px;
}

.system-status-row span {
  color: var(--success);
  font-weight: 700;
}

.system-status-row--warning span {
  color: var(--accent);
}

.sidebar-status {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 22px;
  padding: 13px 14px;
  border: 1px solid rgba(146,153,165,.14);
  border-radius: 12px;
  background: var(--surface);
  color: var(--muted);
  font-size: 12px;
}

.sidebar-status__dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--success);
}

@media (max-width: 1200px) {
  div[data-testid="stHorizontalBlock"] {
    flex-wrap: wrap;
  }
  div[data-testid="stColumn"] {
    min-width: 240px;
  }
  .premium-header {
    align-items: flex-start;
  }
  [data-testid="stSidebar"] > div {
    padding: 1rem .8rem 1.25rem;
  }
}

@media (max-width: 768px) {
  div[data-testid="stColumn"] {
    min-width: 100%;
  }
  .premium-header {
    flex-direction: column;
    padding: 18px;
  }
  [data-testid="stSidebar"] [data-testid="stImage"] img {
    width: 132px !important;
    height: 132px !important;
  }
  [data-testid="stMetric"] {
    min-height: 104px;
  }
  [data-testid="stVerticalBlockBorderWrapper"] {
    border-radius: 12px !important;
  }
  .hardware-overview {
    grid-template-columns: 1fr;
  }
  .hardware-overview__icon {
    max-width: 180px;
  }
  .activity-row {
    grid-template-columns: 28px 1fr;
  }
  .activity-time {
    grid-column: 2;
  }
}

@media (prefers-reduced-motion: reduce) {
  *,
  *::before,
  *::after {
    scroll-behavior: auto !important;
    animation-duration: .01ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: .01ms !important;
  }
}
</style>
"""
