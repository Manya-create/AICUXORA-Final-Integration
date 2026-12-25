import plotly.graph_objects as go
import streamlit as st

COLOURS = {"ALLOW": "#22C55E", "REVIEW": "#FBBF24", "REDACT": "#A855F7", "BLOCK": "#F43F5E"}


def _show(fig, title):
    fig.update_layout(title=title, height=300, paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)", font_color="#E6EDF7",
                      margin=dict(l=20, r=20, t=50, b=20))
    st.plotly_chart(fig)


def decision_donut(counts):
    _show(go.Figure(go.Pie(labels=list(counts), values=list(counts.values()), hole=0.65,
                           marker_colors=[COLOURS.get(k, "#64748B") for k in counts])), "Decisions")


def bar(labels, values, title):
    _show(go.Figure(go.Bar(x=values, y=labels, orientation="h", marker_color="#22D3EE")), title)
