"""
Aplicación Principal Streamlit: Sistema de Investigación Científica en Deep Learning y Visión Artificial.
Estructurado según el Plan de Desarrollo Fases 0 a 7.
"""

from __future__ import annotations

import streamlit as st
from modules.data_module import render_data_module
from modules.training_module import render_training_module
from modules.evaluation_module import render_evaluation_module
from modules.explainability_module import render_explainability_module
from modules.reports_module import render_reports_module
from modules.inference_module import render_inference_module
from modules.optuna_ui_module import render_optuna_ui_module

# Configuración de página con diseño ancho y título formal
st.set_page_config(
    page_title="DeepVision Lab - Streamlit Research Platform",
    page_icon="🔬",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Sidebar de Navegación por Fases
with st.sidebar:
    st.image("https://img.icons8.com/fluency/96/shield.png", width=64)
    st.markdown("### 🛡️ CIS Hardening Lab")
    st.markdown("<span class='badge-q1'>Q1 Framework</span> <span class='badge-q1'>Nested CV 5x3</span>", unsafe_allow_html=True)
    st.markdown("---")

    lang_choice = st.radio(
        "🌐 Idioma / Language:",
        ["🇪🇸 Español", "🇺🇸 English"],
        horizontal=True,
        key="streamlit_lab_lang",
    )
    is_en = lang_choice == "🇺🇸 English"
    st.session_state["lang"] = "en" if is_en else "es"

    theme_choice = st.radio(
        "🎨 Background theme:" if is_en else "🎨 Fondo de pantalla:",
        (["☀️ Light", "🌙 Dark"] if is_en else ["☀️ Claro", "🌙 Oscuro"]),
        horizontal=True,
        key="streamlit_lab_theme",
    )
    is_dark = theme_choice in ("🌙 Oscuro", "🌙 Dark")
    st.markdown("---")

    phase_options = [
        ("phase1", "Phase 1: Data Module (MVP)" if is_en else "Fase 1: Módulo de Datos (MVP)"),
        ("phase2", "Phase 2: Training Module" if is_en else "Fase 2: Módulo de Entrenamiento"),
        ("phase3", "Phase 3: Evaluation Module" if is_en else "Fase 3: Módulo de Evaluación"),
        ("phase4", "Phase 4: Explainability (Grad-CAM++)" if is_en else "Fase 4: Módulo de Explicabilidad (Grad-CAM++)"),
        ("phase5", "Phase 5: Reports Module (600 DPI)" if is_en else "Fase 5: Módulo de Reportes (600 DPI)"),
        ("phase6", "Phase 6: Inference Module" if is_en else "Fase 6: Módulo de Inferencia"),
        ("phase7", "Phase 7: Optuna Optimization UI" if is_en else "Fase 7: Optimización Optuna UI"),
    ]
    phase_labels = {k: v for k, v in phase_options}
    phase_key = st.radio(
        "Project Phases:" if is_en else "Fases del Proyecto:",
        [k for k, _ in phase_options],
        format_func=lambda k: phase_labels[k],
        index=0,
    )

    st.markdown("---")
    st.markdown("#### ⚙️ Environment Parameters:" if is_en else "#### ⚙️ Parámetros de Entorno:")
    st.caption(
        "• **Platform:** Python 3.11 + Streamlit\n• **Engine:** PyTorch / Optuna\n• **Split:** 70% Dev / 15% Val / 15% Test\n• **CV:** 5 Outer Folds × 3 Inner"
        if is_en
        else "• **Plataforma:** Python 3.11 + Streamlit\n• **Motor:** PyTorch / Optuna\n• **División:** 70% Dev / 15% Val / 15% Test\n• **CV:** 5 Folds Externos × 3 Inner"
    )

# Estilos CSS dinámicos (Fondo Claro / Oscuro)
if is_dark:
    theme_css = """
    <style>
    :root { color-scheme: dark; }
    .stApp, [data-testid="stAppViewContainer"] {
        background:
            radial-gradient(circle at 100% 0%, rgba(6, 182, 212, 0.12), transparent 34rem),
            radial-gradient(circle at 0% 100%, rgba(37, 99, 235, 0.10), transparent 36rem),
            #070d18 !important;
        color: #e2e8f0 !important;
    }
    [data-testid="stHeader"] {
        background: rgba(7, 13, 24, 0.85) !important;
    }
    [data-testid="stSidebar"] {
        background: #0b1220 !important;
        border-right: 1px solid #1e293b;
    }
    [data-testid="stSidebar"] *,
    .stMarkdown, .stMarkdown p, .stMarkdown li,
    h1, h2, h3, h4, h5, h6,
    label, [data-testid="stWidgetLabel"] p {
        color: #e2e8f0 !important;
    }
    [data-testid="stCaptionContainer"], small {
        color: #94a3b8 !important;
    }
    .main-header {
        font-size: 2.2rem;
        font-weight: 700;
        color: #38bdf8;
        margin-bottom: 0.2rem;
    }
    .sub-header {
        font-size: 1.05rem;
        color: #94a3b8;
        margin-bottom: 1.5rem;
    }
    .badge-q1 {
        background-color: rgba(6, 182, 212, 0.16);
        color: #67e8f9;
        border: 1px solid rgba(103, 232, 249, 0.3);
        padding: 4px 10px;
        border-radius: 9999px;
        font-size: 0.8rem;
        font-weight: 600;
        display: inline-block;
        margin-right: 6px;
    }
    .phase-card {
        padding: 1.2rem;
        background: #0f172a;
        border: 1px solid #1e293b;
        border-left: 4px solid #06b6d4;
        border-radius: 6px;
        margin-bottom: 1rem;
        color: #e2e8f0;
    }
    [data-testid="stMetric"] {
        background: #0f172a;
        border: 1px solid #1e293b;
        border-radius: 10px;
        padding: 0.75rem 1rem;
    }
    [data-testid="stMetricValue"] { color: #f8fafc !important; }
    [data-testid="stMetricLabel"] { color: #94a3b8 !important; }
    [data-testid="stExpander"] {
        background: #0f172a !important;
        border: 1px solid #1e293b !important;
        border-radius: 10px;
    }
    .stButton > button, .stDownloadButton > button {
        background-color: #111c30 !important;
        color: #e2e8f0 !important;
        border: 1px solid #334155 !important;
    }
    .stButton > button:hover, .stDownloadButton > button:hover {
        border-color: #06b6d4 !important;
        color: #67e8f9 !important;
    }
    .stButton > button[kind="primary"], .stDownloadButton > button[kind="primary"] {
        background-color: #06b6d4 !important;
        color: #060d19 !important;
        border-color: #06b6d4 !important;
    }
    .stTabs [data-baseweb="tab"] { color: #94a3b8 !important; }
    .stTabs [aria-selected="true"] { color: #38bdf8 !important; }
    input, textarea, [data-baseweb="select"] > div {
        background-color: #0b1220 !important;
        color: #f1f5f9 !important;
        border-color: #334155 !important;
    }
    </style>
    """
else:
    theme_css = """
    <style>
    :root { color-scheme: light; }
    .stApp, [data-testid="stAppViewContainer"] {
        background:
            radial-gradient(circle at 100% 0%, rgba(6, 182, 212, 0.05), transparent 32rem),
            radial-gradient(circle at 0% 100%, rgba(37, 99, 235, 0.035), transparent 36rem),
            #f8fafc !important;
        color: #0f172a !important;
    }
    [data-testid="stHeader"] {
        background: rgba(248, 250, 252, 0.85) !important;
    }
    [data-testid="stSidebar"] {
        background: #f1f5f9 !important;
        border-right: 1px solid #e2e8f0;
    }
    .main-header {
        font-size: 2.2rem;
        font-weight: 700;
        color: #1e3a8a;
        margin-bottom: 0.2rem;
    }
    .sub-header {
        font-size: 1.05rem;
        color: #4b5563;
        margin-bottom: 1.5rem;
    }
    .badge-q1 {
        background-color: #dbeafe;
        color: #1e40af;
        padding: 4px 10px;
        border-radius: 9999px;
        font-size: 0.8rem;
        font-weight: 600;
        display: inline-block;
        margin-right: 6px;
    }
    .phase-card {
        padding: 1.2rem;
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-left: 4px solid #3b82f6;
        border-radius: 6px;
        margin-bottom: 1rem;
    }
    </style>
    """

st.markdown(theme_css, unsafe_allow_html=True)

# Contenido Principal
if is_en:
    st.markdown("<div class='main-header'>Linux Server Hardening Research Platform (CIS Benchmarks)</div>", unsafe_allow_html=True)
    st.markdown("<div class='sub-header'>Reproducible pipeline for Linux security auditing with 5×3 nested CV, Grad-CAM++ explainability, and Q1 publication reports.</div>", unsafe_allow_html=True)
else:
    st.markdown("<div class='main-header'>Plataforma de Investigación en Hardening de Servidores (CIS Benchmarks)</div>", unsafe_allow_html=True)
    st.markdown("<div class='sub-header'>Pipeline reproducible para auditoría de seguridad Linux con CV anidada 5x3, explicabilidad Grad-CAM++ y reportes para revistas Q1.</div>", unsafe_allow_html=True)

if phase_key == "phase1":
    render_data_module()

elif phase_key == "phase2":
    render_training_module()

elif phase_key == "phase3":
    render_evaluation_module()

elif phase_key == "phase4":
    render_explainability_module()

elif phase_key == "phase5":
    render_reports_module()

elif phase_key == "phase6":
    render_inference_module()

elif phase_key == "phase7":
    render_optuna_ui_module()

