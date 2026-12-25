from html import escape
import streamlit as st


def metric_row(items):
    """items: list of (label, value, colour)"""
    for col, (label, value, colour) in zip(st.columns(len(items)), items):
        col.markdown(f'<div class="card" style="border-top-color:{colour}"><small>{escape(label)}</small>'
                     f'<strong>{escape(str(value))}</strong></div>', unsafe_allow_html=True)
