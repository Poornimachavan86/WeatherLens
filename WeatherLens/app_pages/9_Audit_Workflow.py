import streamlit as st

from admin_auth import current_admin_session
from audit import recent_events

if not current_admin_session():
    st.error("Sign in as Admin to view this page.")
    st.stop()

st.title("Workflow and audit log", anchor=False)
st.subheader("How data moves", anchor=False)
st.graphviz_chart("""digraph { rankdir=LR; node [shape=box, style=rounded];
 "Open-Meteo API" -> "GitHub Actions" -> "PostgreSQL" -> "Admin analytics";
 "Open-Meteo API" -> "Public dashboard";
 "Airport METAR" -> "Accuracy check"; "Open-Meteo API" -> "Accuracy check";
 "Admin sign-in" -> "Audit log" -> "PostgreSQL"; }""")
st.subheader("Recent admin activity", anchor=False)
try:
    events = recent_events()
    st.dataframe(events, width="stretch") if events else st.info("No events recorded yet.")
except Exception:
    st.error("The audit log is unavailable. Check the database settings and write permission.")
