"""FYP viewer: one app with two pages (choose the page in the left panel).

  Signals, flags and decisions   the original signals step by step, the checker's flags, the decision
                                 taken for each flag and the reason written with it
  Datasets A and B               what datasets A and B look like: labels of B, clean pieces of A, lists

Start it with FYP_tools.bat (option 2), or from this folder: streamlit run viewer.py
Nothing is changed or saved.
"""
import streamlit as st

st.set_page_config(page_title="FYP viewer", layout="wide")
page = st.navigation([
    st.Page("view_signals.py", title="Signals, flags and decisions", default=True),
    st.Page("view_datasets.py", title="Datasets A and B"),
])
page.run()
