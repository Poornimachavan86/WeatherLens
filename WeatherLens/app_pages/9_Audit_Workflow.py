import streamlit as st

from admin_auth import current_admin_session
from ui_blocks import audit_panel

if not current_admin_session():
    st.error("Sign in as Admin to view this page.")
    st.stop()

st.title("System workflow", anchor=False)
st.graphviz_chart("""digraph { rankdir=TB; bgcolor="transparent";
 node [shape=box, style="rounded,filled", fillcolor="#e0f2fe", color="#0284c7", fontname="Arial"];
 edge [color="#38bdf8"];
 subgraph cluster_a { label="1. Data sources"; fontcolor="#38bdf8"; om [label="Open-Meteo"]; metar [label="Airport METAR"]; osm [label="OpenStreetMap"]; }
 gha [label="2. GitHub Actions\\nevery 6 hours"]; db [label="3. PostgreSQL"];
 app [label="4. Streamlit app"]; user [label="Public user\\nmap, alerts, charts"];
 admin [label="Admin\\nanalytics, health, audit"];
 om -> gha -> db -> app; om -> app; metar -> app; osm -> app; app -> user; app -> admin;
 admin -> db [label="audit log"]; }""")
audit_panel()
