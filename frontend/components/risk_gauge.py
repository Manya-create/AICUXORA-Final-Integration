import plotly.graph_objects as go
import streamlit as st

LEVEL_COLOURS = {"LOW": "#22C55E", "MEDIUM": "#FBBF24", "HIGH": "#FB923C", "CRITICAL": "#F43F5E"}


def risk_gauge(score, level):
    fig = go.Figure(go.Indicator(mode="gauge+number", value=score, title={"text": f"{level} risk"},
                                 gauge={"axis": {"range": [0, 100]},
                                        "bar": {"color": LEVEL_COLOURS[level]}}))
    fig.update_layout(height=280, paper_bgcolor="rgba(0,0,0,0)", font_color="#E6EDF7",
                      margin=dict(l=30, r=30, t=60, b=10))
    st.plotly_chart(fig)
