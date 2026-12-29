import streamlit as st

CSS = """<style>
.stApp {background-image: radial-gradient(at 10% 0%, rgba(56,189,248,.20), transparent 45%),
  radial-gradient(at 90% 10%, rgba(167,139,250,.18), transparent 40%);}
[data-testid="stMetric"], [data-testid="stForm"] {background: rgba(127,160,190,.10);
  border: 1px solid rgba(127,180,220,.30); border-radius: 18px; padding: 1rem;
  backdrop-filter: blur(14px); box-shadow: 0 8px 28px rgba(5,30,50,.14);
  transition: transform .2s ease, border-color .2s ease;}
[data-testid="stMetric"] {animation: rise .5s ease both;}
[data-testid="stMetric"]:hover {transform: translateY(-3px); border-color: #38bdf8;}
@keyframes rise {from {opacity: 0; transform: translateY(8px);}}
@media (prefers-reduced-motion: reduce) {* {animation: none !important; transition: none !important;}}
</style>"""


def apply_style():
    st.markdown(CSS, unsafe_allow_html=True)
