"""Entrée Streamlit Cloud : démo statique, sans connexion à PostgreSQL."""

import os
import runpy

os.environ["DASHBOARD_MODE"] = "demo"

# Exécute la même application à chaque rerun Streamlit.
runpy.run_module("dashboard.app", run_name="__main__")
