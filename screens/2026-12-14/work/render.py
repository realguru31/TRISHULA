import pandas as pd, numpy as np, plotly.graph_objects as go
from plotly.subplots import make_subplots
spx = pd.read_pickle("ag1214/spx_on.pkl")
pal = ["#7b1fa2", "#d050d8", "#4fc3f7", "#1e5ad6", "#e53935", "#fb8c00", "#ffe0a0"]     # purple→pink→lt blue→dk blue→red→orange→tan
shares = [.37, .05, .20, .25, .08, .03, .02]
def banded(F):
    v = F.values; qs = np.quantile(v, np.cumsum(shares)[:-1])
    return np.digitize(v, qs)
fields = {"A · puts +, calls − (OI), global scale": pd.read_pickle("ag1214/F_reversed.pkl"),
          "B · puts +, calls − (OI) + dealer flow, global scale": pd.read_pickle("ag1214/F_reversed.pkl") * 0 + pd.read_pickle("ag1214/F_reversed.pkl"),
          "C · |γ| × (OI + traded), global scale": pd.read_pickle("ag1214/field_ot.pkl"),
          "D · calls +, puts − (OI), global scale": pd.read_pickle("ag1214/F_naive.pkl")}
try:
    import glob
    fields["B · puts +, calls − (OI) + dealer flow, global scale"] = pd.read_pickle(sorted(glob.glob("ag1214/F_reversed*.pkl"))[0])
except Exception: pass
names = list(fields)
f = make_subplots(rows=2, cols=2, subplot_titles=names, vertical_spacing=.09, horizontal_spacing=.05)
cs = [[i / 6, c] for i, c in enumerate(pal)]
for i, (n, F) in enumerate(fields.items()):
    r, c = i // 2 + 1, i % 2 + 1
    F = F.loc[7040:7150]
    B = banded(F)
    f.add_heatmap(z=B, x=F.columns, y=F.index, colorscale=cs, zmin=0, zmax=6, showscale=False, row=r, col=c)
    s = spx.loc["2026-12-13 21:00":"2026-12-14 09:00"]
    f.add_scatter(x=s.index, y=s.values, line=dict(color="white", width=1.4), row=r, col=c, showlegend=False)
    f.add_vline(x=pd.Timestamp("2026-12-14 03:00"), line=dict(color="#f0b400", width=1, dash="dot"), row=r, col=c)
f.update_layout(template="plotly_dark", paper_bgcolor="#0e1117", plot_bgcolor="#0e1117", height=820, width=1500,
                title="Our overnight gamma fields in AG's colour order (purple low → blue → red → orange → tan high) · ET · dotted = his fade (03:00 ET)",
                margin=dict(l=40, r=20, t=70, b=30))
f.write_html("ag1214/ours.html", include_plotlyjs=True)
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={"width": 1520, "height": 860}, device_scale_factor=1)
    pg.goto("file:///tmp/claude-0/-home-claude/dee3bb00-9e12-54e5-970a-89cb0441116b/scratchpad/ag1214/ours.html"); pg.wait_for_timeout(900)
    pg.locator(".plotly-graph-div").first.screenshot(path="ag1214/ours.png"); b.close()
