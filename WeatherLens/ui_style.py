import streamlit as st

CSS = """<style>
[data-testid="stMetric"], [data-testid="stForm"], [data-testid="stPlotlyChart"] {
  border: 1px solid rgba(125,160,190,.28); border-radius: 14px; padding: .8rem;
  background: rgba(125,160,190,.07); box-shadow: 0 4px 16px rgba(5,20,35,.12);}
[data-testid="stMetric"] {animation: rise .45s ease both; transition: transform .2s, border-color .2s;}
[data-testid="stMetric"]:hover {transform: translateY(-2px); border-color: #38bdf8;}
.stButton button, .stDownloadButton button {border-radius: 10px; transition: transform .15s;}
.stButton button:hover, .stDownloadButton button:hover {transform: translateY(-1px);}
h2, h3 {letter-spacing: -.01em;}
@keyframes rise {from {opacity: 0; transform: translateY(6px);}}
@media (prefers-reduced-motion: reduce) {* {animation: none !important; transition: none !important;}}
</style>"""


def apply_style():
    st.markdown(CSS, unsafe_allow_html=True)
    st.sidebar.caption("WeatherLens build v4")
