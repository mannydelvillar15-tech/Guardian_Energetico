import base64
import hashlib
import html
import io
import json
import math
import os
import re
import secrets
import unicodedata
from datetime import datetime, timedelta, timezone
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from supabase import Client, create_client

st.set_page_config(
    page_title="Guardián Energético RD v2.0",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)


def limpiar_html(html: str) -> str:
    """Elimina sangrías y líneas vacías para evitar que Markdown interprete HTML/SVG como bloque de código."""
    return " ".join(linea.strip() for linea in html.splitlines() if linea.strip())


# ==================== ESTILOS CSS MODERNOS (RESPONSIVE MÓVIL + PC) ====================
CUSTOM_CSS = """
<style>
    /* Fondo general y espacio superior suficiente para no quedar debajo de la barra Deploy */
    .stApp {
        background-color: #F4F7FB;
    }
    .block-container {
        padding-top: 3.1rem;
        padding-bottom: 2.2rem;
        max-width: 1220px;
    }

    /* Tarjetas nativas de Streamlit (st.container(border=True)) con acabado blanco limpio */
    div[data-testid="stVerticalBlockBorderWrapper"] {
        background-color: #FFFFFF;
        border-radius: 18px;
        border: 1px solid #E2E8F0;
        box-shadow: 0 4px 16px rgba(15, 23, 42, 0.04);
    }

    /* Sidebar moderna oscura/profesional */
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0F172A 0%, #1E293B 100%);
        border-right: 1px solid #334155;
    }
    section[data-testid="stSidebar"] * {
        color: #E2E8F0;
    }
    section[data-testid="stSidebar"] code {
        background-color: rgba(15, 23, 42, 0.85) !important;
        color: #38BDF8 !important;
        border: 1px solid rgba(56, 189, 248, 0.35);
        padding: 2px 7px;
        border-radius: 6px;
        font-weight: 600;
    }
    section[data-testid="stSidebar"] .stButton > button {
        width: 100%;
        border-radius: 10px;
        border: 1px solid rgba(148, 163, 184, 0.22);
        background-color: rgba(30, 41, 59, 0.65);
        color: #F8FAFC;
        font-weight: 500;
        text-align: left;
        padding: 0.5rem 0.85rem;
        transition: all 0.18s ease;
    }
    section[data-testid="stSidebar"] .stButton > button:hover {
        background-color: rgba(56, 189, 248, 0.16);
        border-color: #38BDF8;
        color: #FFFFFF;
    }
    section[data-testid="stSidebar"] .stButton > button[kind="primary"] {
        background: linear-gradient(90deg, #2563EB 0%, #0EA5E9 100%);
        border: none;
        color: #FFFFFF;
        font-weight: 600;
        box-shadow: 0 4px 12px rgba(14, 165, 233, 0.30);
    }

    /* Banner superior de estado (estilo app móvil) */
    .status-banner {
        display: flex;
        align-items: center;
        justify-content: space-between;
        flex-wrap: wrap;
        gap: 8px;
        padding: 12px 18px;
        border-radius: 14px;
        font-weight: 600;
        font-size: 0.94rem;
        margin-bottom: 16px;
        border: 1px solid transparent;
    }
    .status-ok {
        background: #ECFDF5;
        color: #065F46;
        border-color: #A7F3D0;
    }
    .status-warn {
        background: #FFFBEB;
        color: #92400E;
        border-color: #FDE68A;
    }
    .status-danger {
        background: #FEF2F2;
        color: #991B1B;
        border-color: #FECACA;
    }
    .status-pill {
        font-size: 0.82rem;
        font-weight: 600;
        padding: 4px 10px;
        border-radius: 999px;
        background: rgba(255, 255, 255, 0.78);
    }

    /* Botones selectores modernos en el área principal (sustituyen radio buttons simples) */
    .block-container .stButton > button {
        border-radius: 12px;
        border: 1.5px solid #CBD5E1;
        background-color: #F8FAFC;
        color: #1E293B;
        font-weight: 600;
        font-size: 0.88rem;
        padding: 0.55rem 0.85rem;
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.05);
        transition: all 0.18s ease;
        white-space: normal;
        line-height: 1.25;
    }
    .block-container .stButton > button:hover {
        border-color: #2563EB;
        background-color: #EFF6FF;
        color: #1D4ED8;
        box-shadow: 0 3px 10px rgba(37, 99, 235, 0.14);
    }
    .block-container .stButton > button[kind="primary"] {
        background: linear-gradient(90deg, #2563EB 0%, #0EA5E9 100%);
        border: 1.5px solid transparent;
        color: #FFFFFF;
        box-shadow: 0 4px 12px rgba(37, 99, 235, 0.28);
    }
    .block-container .stButton > button[kind="primary"]:hover {
        background: linear-gradient(90deg, #1D4ED8 0%, #0284C7 100%);
        color: #FFFFFF;
    }
    /* Acento visual distintivo para el botón Proyección > 700 kWh */
    .st-key-btn_dial_sobre_700 button[kind="secondary"],
    .st-key-btn_dial_sobre_700 button[data-testid="stBaseButton-secondary"] {
        border-color: #FCA5A5;
        background-color: #FEF2F2;
        color: #B91C1C;
    }
    .st-key-btn_dial_sobre_700 button[kind="secondary"]:hover,
    .st-key-btn_dial_sobre_700 button[data-testid="stBaseButton-secondary"]:hover {
        border-color: #DC2626;
        background-color: #FEE2E2;
        color: #991B1B;
        box-shadow: 0 3px 10px rgba(220, 38, 38, 0.16);
    }
    .st-key-btn_dial_sobre_700 button[kind="primary"],
    .st-key-btn_dial_sobre_700 button[data-testid="stBaseButton-primary"] {
        background: linear-gradient(90deg, #DC2626 0%, #EA580C 100%);
        border: 1.5px solid transparent;
        color: #FFFFFF;
        box-shadow: 0 4px 12px rgba(220, 38, 38, 0.30);
    }
    .st-key-btn_dial_sobre_700 button[kind="primary"]:hover,
    .st-key-btn_dial_sobre_700 button[data-testid="stBaseButton-primary"]:hover {
        background: linear-gradient(90deg, #B91C1C 0%, #C2410C 100%);
        color: #FFFFFF;
    }
    .st-key-btn_dial_proyeccion button,
    .st-key-btn_dial_acumulado button,
    .st-key-btn_dial_sobre_700 button {
        padding: 0.52rem 0.55rem !important;
        font-size: 0.85rem !important;
        white-space: nowrap !important;
    }
    .dial-selector-hint {
        font-size: 0.76rem;
        font-weight: 700;
        color: #64748B;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        margin-bottom: 6px;
    }
    .sobre700-note {
        font-size: 0.80rem;
        color: #991B1B;
        background: #FEF2F2;
        border: 1px dashed #FCA5A5;
        border-radius: 10px;
        padding: 7px 11px;
        margin-top: -2px;
        margin-bottom: 10px;
        text-align: center;
        font-weight: 600;
    }

    /* Tarjetas KPI sin truncamiento de cifras */
    .kpi-grid {
        display: grid;
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 12px;
        margin-top: 6px;
        margin-bottom: 12px;
    }
    .kpi-single {
        display: grid;
        grid-template-columns: 1fr;
        margin-top: 6px;
        margin-bottom: 12px;
    }
    @media (max-width: 640px) {
        .kpi-grid {
            grid-template-columns: 1fr;
        }
    }
    .kpi-box {
        background: #F8FAFC;
        border: 1px solid #E2E8F0;
        border-radius: 16px;
        padding: 15px 12px;
        text-align: center;
    }
    .kpi-box.highlight-ok {
        background: #F0FDF4;
        border-color: #BBF7D0;
    }
    .kpi-box.highlight-danger {
        background: #FEF2F2;
        border-color: #FECACA;
    }
    .kpi-label {
        font-size: 0.84rem;
        font-weight: 600;
        color: #475569;
        margin-bottom: 6px;
    }
    .kpi-value {
        font-size: clamp(1.32rem, 2.1vw, 1.80rem);
        font-weight: 800;
        color: #0F172A;
        letter-spacing: -0.02em;
        line-height: 1.15;
        white-space: nowrap;
    }
    .kpi-sub {
        font-size: 0.82rem;
        color: #64748B;
        margin-top: 5px;
        font-weight: 500;
    }

    /* Tira de 4 indicadores para la vista Red Eléctrica */
    .grid-kpi-4 {
        display: grid;
        grid-template-columns: repeat(4, minmax(0, 1fr));
        gap: 12px;
        margin-bottom: 14px;
    }
    @media (max-width: 768px) {
        .grid-kpi-4 {
            grid-template-columns: repeat(2, minmax(0, 1fr));
        }
    }
    .grid-tile {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 14px;
        padding: 14px 12px;
        text-align: center;
        box-shadow: 0 2px 8px rgba(15, 23, 42, 0.03);
    }
    .grid-tile-label {
        font-size: 0.75rem;
        color: #64748B;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.03em;
    }
    .grid-tile-val {
        font-size: 1.32rem;
        font-weight: 800;
        color: #0F172A;
        margin-top: 4px;
    }
    .grid-tile-sub {
        font-size: 0.78rem;
        color: #64748B;
        margin-top: 3px;
        font-weight: 600;
    }

        /* Tira secundaria compacta de métricas técnicas */
    .mini-strip {
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        gap: 10px;
        margin-bottom: 12px;
    }
    .mini-tile {
        background: #F8FAFC;
        border: 1px solid #E2E8F0;
        border-radius: 12px;
        padding: 10px 10px;
        text-align: center;
    }
    .mini-tile-label {
        font-size: 0.72rem;
        color: #64748B;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.03em;
    }
    .mini-tile-val {
        font-size: 1.05rem;
        font-weight: 700;
        color: #0F172A;
        margin-top: 2px;
    }

    /* Banner inferior de Ahorro Estimado */
    .savings-banner {
        display: flex;
        align-items: center;
        gap: 12px;
        padding: 13px 15px;
        border-radius: 14px;
        margin-top: 6px;
        font-size: 0.90rem;
        font-weight: 500;
    }
    .savings-ok {
        background: #EFF6FF;
        border: 1px solid #BFDBFE;
        color: #1E3A8A;
    }
    .savings-risk {
        background: #FFF7ED;
        border: 1px solid #FED7AA;
        color: #9A3412;
    }

    /* Fila de circuito en Control de Circuitos */
    .circuit-title {
        font-weight: 700;
        color: #0F172A;
        font-size: 0.95rem;
        margin-bottom: 1px;
    }
    .circuit-sub-on {
        font-size: 0.82rem;
        font-weight: 600;
        color: #15803D;
    }
    .circuit-sub-off {
        font-size: 0.82rem;
        font-weight: 600;
        color: #64748B;
    }
    .circuit-sub-fault {
        font-size: 0.82rem;
        font-weight: 700;
        color: #B91C1C;
    }

    /* Diagnóstico compacto */
    .diag-row {
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 9px 0;
        border-bottom: 1px solid #F1F5F9;
        font-size: 0.91rem;
    }
    .diag-row:last-child {
        border-bottom: none;
    }
    .badge-ok {
        background: #DCFCE7; color: #166534;
        padding: 3px 10px; border-radius: 999px; font-size: 0.78rem; font-weight: 700;
    }
    .badge-warn {
        background: #FEF3C7; color: #92400E;
        padding: 3px 10px; border-radius: 999px; font-size: 0.78rem; font-weight: 700;
    }
    .badge-err {
        background: #FEE2E2; color: #991B1B;
        padding: 3px 10px; border-radius: 999px; font-size: 0.78rem; font-weight: 700;
    }

    /* Estilos para la Tabla de Referencia de Tarifas BTS-1 */
    .tariff-table-wrap {
        width: 100%;
        overflow-x: auto;
        margin-top: 6px;
    }
    .tariff-table {
        width: 100%;
        border-collapse: collapse;
        font-size: 0.96rem;
        color: #0F172A;
        background: #FFFFFF;
    }
    .tariff-table thead th {
        text-align: left;
        font-weight: 700;
        color: #0F172A;
        padding: 13px 14px;
        border-bottom: 1.5px solid #CBD5E1;
        white-space: nowrap;
        font-size: 0.94rem;
    }
    .tariff-table thead th.active-col-hdr {
        background: #EFF6FF;
        color: #1D4ED8;
        border-bottom: 2px solid #2563EB;
        border-radius: 10px 10px 0 0;
    }
    .tariff-table tbody td {
        padding: 14px 14px;
        border-bottom: 1px solid #E2E8F0;
        vertical-align: middle;
        white-space: nowrap;
    }
    .tariff-table tbody tr:last-child td {
        border-bottom: 1px solid #E2E8F0;
    }
    .tariff-table tbody td.tramo-col {
        font-weight: 700;
        color: #0F172A;
    }
    .tariff-table tbody td.tramo-col .tramo-note {
        font-weight: 400;
        font-style: italic;
        color: #334155;
        font-size: 0.89rem;
    }
    .tariff-table tbody td.active-col-cell {
        background: #F0F7FF;
        color: #1E3A8A;
        font-weight: 700;
    }
    .tariff-table tbody tr.active-tier-row td.tramo-col {
        box-shadow: inset 4px 0 0 #2563EB;
    }
    .tariff-table tbody tr.active-tier-row td {
        background: #F8FAFC;
    }
    .tariff-table tbody tr.active-tier-row td.active-col-cell {
        background: #DBEAFE;
    }
    .badge-active-dist {
        display: inline-block;
        margin-left: 6px;
        padding: 2px 8px;
        font-size: 0.72rem;
        font-weight: 700;
        border-radius: 999px;
        background: #2563EB;
        color: #FFFFFF;
        vertical-align: middle;
    }
    .badge-tier-now {
        display: inline-block;
        margin-left: 8px;
        padding: 2px 8px;
        font-size: 0.72rem;
        font-weight: 700;
        border-radius: 999px;
        background: #E0F2FE;
        color: #0369A1;
        vertical-align: middle;
    }
    .tariff-note-box {
        margin-top: 14px;
        padding: 12px 14px;
        border-radius: 12px;
        background: #F8FAFC;
        border: 1px solid #E2E8F0;
        color: #1E293B;
        font-style: italic;
        font-size: 0.91rem;
        line-height: 1.45;
    }
    .tariff-meta-pill {
        display: inline-block;
        padding: 4px 10px;
        border-radius: 999px;
        background: #EFF6FF;
        color: #1D4ED8;
        border: 1px solid #BFDBFE;
        font-size: 0.78rem;
        font-weight: 700;
        margin-bottom: 10px;
    }

    /* Estilos para la vista Historial y Hábitos de Consumo */
    .source-pill-demo {
        display: inline-block;
        padding: 4px 11px;
        border-radius: 999px;
        background: #EFF6FF;
        color: #1D4ED8;
        border: 1px solid #BFDBFE;
        font-size: 0.78rem;
        font-weight: 700;
        margin-bottom: 10px;
    }
    .source-pill-live {
        display: inline-block;
        padding: 4px 11px;
        border-radius: 999px;
        background: #ECFDF5;
        color: #065F46;
        border: 1px solid #A7F3D0;
        font-size: 0.78rem;
        font-weight: 700;
        margin-bottom: 10px;
    }
    .habitos-legend {
        display: flex;
        flex-direction: column;
        gap: 9px;
        margin-top: 8px;
        padding: 0 6px;
    }
    .habitos-legend-row {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 10px;
        font-size: 0.90rem;
        color: #475569;
    }
    .habitos-legend-left {
        display: flex;
        align-items: center;
        gap: 10px;
    }
    .habitos-dot {
        width: 12px;
        height: 12px;
        border-radius: 999px;
        flex-shrink: 0;
        display: inline-block;
    }
    .habitos-val {
        font-weight: 700;
        color: #0F172A;
        white-space: nowrap;
        font-size: 0.88rem;
    }
    .habitos-footer {
        margin-top: 14px;
        padding-top: 12px;
        border-top: 1px solid #E2E8F0;
        text-align: center;
        font-size: 0.88rem;
        font-weight: 700;
        color: #334155;
    }
    .hist-legend {
        display: flex;
        flex-wrap: wrap;
        justify-content: space-between;
        gap: 12px 18px;
        margin-top: 8px;
        padding: 10px 14px;
        border-radius: 10px;
        background: #F8FAFC;
        border: 1px solid #E2E8F0;
        font-size: 0.84rem;
        font-weight: 600;
        color: #475569;
    }
    .hist-legend-item {
        display: inline-flex;
        align-items: center;
        gap: 7px;
        white-space: nowrap;
    }
    .hist-swatch {
        width: 12px;
        height: 12px;
        border-radius: 3px;
        display: inline-block;
    }
    .habitos-kpi-2x2 {
        display: grid;
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 10px;
        margin-bottom: 12px;
    }
    @media (max-width: 640px) {
        .habitos-kpi-2x2 {
            grid-template-columns: 1fr;
        }
    }

    /* Indicador luminoso intermitente de fuente de energía (Red EDE vs Inversor) */
    @keyframes geBlinkGreen {
        0%, 100% {
            background-color: #22C55E;
            box-shadow: 0 0 0 0 rgba(34, 197, 94, 0.75), 0 0 12px rgba(34, 197, 94, 0.95);
            opacity: 1;
        }
        50% {
            background-color: #15803D;
            box-shadow: 0 0 0 6px rgba(34, 197, 94, 0.0), 0 0 3px rgba(34, 197, 94, 0.25);
            opacity: 0.35;
        }
    }
    @keyframes geBlinkAmber {
        0%, 100% {
            background-color: #F59E0B;
            box-shadow: 0 0 0 0 rgba(245, 158, 11, 0.75), 0 0 12px rgba(245, 158, 11, 0.95);
            opacity: 1;
        }
        50% {
            background-color: #B45309;
            box-shadow: 0 0 0 6px rgba(245, 158, 11, 0.0), 0 0 3px rgba(245, 158, 11, 0.25);
            opacity: 0.35;
        }
    }
    @keyframes geBlinkRed {
        0%, 100% {
            background-color: #EF4444;
            box-shadow: 0 0 0 0 rgba(239, 68, 68, 0.75), 0 0 12px rgba(239, 68, 68, 0.95);
            opacity: 1;
        }
        50% {
            background-color: #991B1B;
            box-shadow: 0 0 0 6px rgba(239, 68, 68, 0.0), 0 0 3px rgba(239, 68, 68, 0.25);
            opacity: 0.35;
        }
    }
    .source-lamp-grid {
        display: grid;
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 10px;
        margin-top: 4px;
        margin-bottom: 12px;
    }
    .source-lamp-box {
        display: flex;
        align-items: center;
        gap: 10px;
        padding: 10px 12px;
        border-radius: 13px;
        border: 1.5px solid #E2E8F0;
        background: #F8FAFC;
        transition: all 0.2s ease;
    }
    .source-lamp-box.active-ede {
        background: linear-gradient(135deg, #ECFDF5 0%, #F0FDF4 100%);
        border-color: #34D399;
        box-shadow: 0 3px 10px rgba(16, 185, 129, 0.14);
    }
    .source-lamp-box.active-inv {
        background: linear-gradient(135deg, #FFFBEB 0%, #FEF3C7 100%);
        border-color: #FBBF24;
        box-shadow: 0 3px 10px rgba(245, 158, 11, 0.16);
    }
    .source-lamp-box.inactive {
        opacity: 0.58;
        background: #F8FAFC;
        border-color: #E2E8F0;
    }
    .source-lamp-box.offline {
        background: #FEF2F2;
        border-color: #FCA5A5;
    }
    .source-bulb {
        width: 16px;
        height: 16px;
        border-radius: 999px;
        flex-shrink: 0;
        border: 2px solid rgba(15, 23, 42, 0.12);
    }
    .source-bulb.ede-on {
        background: #22C55E;
        border-color: #86EFAC;
        animation: geBlinkGreen 1.35s ease-in-out infinite;
    }
    .source-bulb.inv-on {
        background: #F59E0B;
        border-color: #FDE68A;
        animation: geBlinkAmber 1.2s ease-in-out infinite;
    }
    .source-bulb.err-on {
        background: #EF4444;
        border-color: #FECACA;
        animation: geBlinkRed 1.0s ease-in-out infinite;
    }
    .source-bulb.off {
        background: #CBD5E1;
        border-color: #E2E8F0;
        box-shadow: inset 0 1px 2px rgba(15, 23, 42, 0.18);
    }
    .source-lamp-text {
        min-width: 0;
        line-height: 1.2;
    }
    .source-lamp-title {
        font-size: 0.80rem;
        font-weight: 800;
        color: #0F172A;
        letter-spacing: 0.02em;
    }
    .source-lamp-sub {
        font-size: 0.72rem;
        font-weight: 600;
        color: #475569;
        margin-top: 2px;
    }
    .source-lamp-box.active-ede .source-lamp-sub { color: #047857; }
    .source-lamp-box.active-inv .source-lamp-sub { color: #B45309; }
    .source-lamp-box.offline .source-lamp-sub    { color: #B91C1C; }

    /* Contenedor ampliado y uniforme para el gráfico principal + facturación */
    .gauge-hero-wrap svg {
        max-width: 500px !important;
    }
    .kpi-hero-box {
        background: #F8FAFC;
        border: 1.5px solid #E2E8F0;
        border-radius: 16px;
        padding: 18px 20px;
        text-align: center;
        margin: 8px 0 12px 0;
    }
    .kpi-hero-box.highlight-ok {
        background: linear-gradient(135deg, #F0FDF4 0%, #ECFDF5 100%);
        border-color: #86EFAC;
    }
    .kpi-hero-box.highlight-danger {
        background: linear-gradient(135deg, #FEF2F2 0%, #FFF1F2 100%);
        border-color: #FCA5A5;
    }
    .kpi-hero-label {
        font-size: 0.96rem;
        font-weight: 700;
        color: #475569;
        margin-bottom: 6px;
        letter-spacing: 0.01em;
    }
    .kpi-hero-value {
        font-size: clamp(1.75rem, 2.8vw, 2.35rem);
        font-weight: 800;
        color: #0F172A;
        letter-spacing: -0.025em;
        line-height: 1.12;
        white-space: nowrap;
    }
    .kpi-hero-sub {
        font-size: 0.92rem;
        color: #475569;
        margin-top: 6px;
        font-weight: 600;
    }
    .savings-banner-wide {
        display: flex;
        align-items: center;
        justify-content: center;
        text-align: center;
        gap: 12px;
        padding: 14px 18px;
        border-radius: 14px;
        margin-top: 8px;
        font-size: 0.98rem;
        font-weight: 600;
    }

    /* Encabezado horizontal y cuadrícula ancha 4 columnas para Calidad de Energía (abajo a lo largo) */
    .pq-wide-header {
        display: flex;
        align-items: center;
        justify-content: space-between;
        flex-wrap: wrap;
        gap: 12px;
        margin-bottom: 12px;
    }
    .pq-wide-title {
        font-size: 1.18rem;
        font-weight: 800;
        color: #0F172A;
        margin: 0;
        line-height: 1.2;
    }
    .pq-wide-sub {
        font-size: 0.80rem;
        font-weight: 600;
        color: #64748B;
        margin-top: 2px;
    }
    .pq-grid {
        display: grid;
        grid-template-columns: repeat(4, minmax(0, 1fr));
        gap: 12px;
        margin-bottom: 12px;
    }
    @media (max-width: 900px) {
        .pq-grid {
            grid-template-columns: repeat(2, minmax(0, 1fr));
        }
    }
    @media (max-width: 560px) {
        .pq-grid, .source-lamp-grid {
            grid-template-columns: 1fr;
        }
    }
    .pq-footer-bar {
        display: flex;
        align-items: center;
        justify-content: space-between;
        flex-wrap: wrap;
        gap: 12px;
        padding: 10px 14px;
        border-radius: 12px;
        background: #F8FAFC;
        border: 1px solid #E2E8F0;
    }
    .pq-footer-temp {
        display: inline-flex;
        align-items: center;
        gap: 8px;
        font-size: 0.88rem;
        color: #1E293B;
    }
    .pq-card {
        background: #F8FAFC;
        border: 1px solid #E2E8F0;
        border-radius: 12px;
        padding: 9px 11px;
    }
    .pq-card.pq-warn {
        background: #FFFBEB;
        border-color: #FDE68A;
    }
    .pq-card.pq-err {
        background: #FEF2F2;
        border-color: #FECACA;
    }
    .pq-top {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 6px;
        margin-bottom: 4px;
    }
    .pq-lbl {
        font-size: 0.70rem;
        font-weight: 700;
        color: #64748B;
        text-transform: uppercase;
        letter-spacing: 0.03em;
    }
    .pq-val {
        font-size: 1.12rem;
        font-weight: 800;
        color: #0F172A;
        line-height: 1.22;
        white-space: nowrap;
    }
    .pq-sub {
        font-size: 0.72rem;
        font-weight: 600;
        color: #64748B;
        margin-top: 2px;
    }
    .pq-badge {
        padding: 2px 7px;
        border-radius: 999px;
        font-size: 0.67rem;
        font-weight: 700;
        white-space: nowrap;
    }
    .pq-badge.ok   { background: #DCFCE7; color: #166534; }
    .pq-badge.warn { background: #FEF3C7; color: #92400E; }
    .pq-badge.err  { background: #FEE2E2; color: #991B1B; }

    /* Pilotos LED físicos de puerta (J4) y estados 24/7 */
    .led-bar {
        display: flex;
        align-items: center;
        justify-content: space-between;
        flex-wrap: wrap;
        gap: 10px;
        padding: 10px 12px;
        border-radius: 12px;
        background: #F8FAFC;
        border: 1px solid #E2E8F0;
        margin-top: 8px;
    }
    .led-group {
        display: inline-flex;
        align-items: center;
        gap: 14px;
    }
    .led-item {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        font-size: 0.80rem;
        font-weight: 700;
        color: #334155;
    }
    .led-dot {
        width: 12px;
        height: 12px;
        border-radius: 999px;
        display: inline-block;
        border: 1px solid rgba(15, 23, 42, 0.15);
    }
    .led-green-on  { background: #22C55E; box-shadow: 0 0 8px rgba(34, 197, 94, 0.75); }
    .led-amber-on  { background: #F59E0B; box-shadow: 0 0 8px rgba(245, 158, 11, 0.75); }
    .led-red-on    { background: #EF4444; box-shadow: 0 0 8px rgba(239, 68, 68, 0.80); }
    .led-off       { background: #CBD5E1; opacity: 0.45; }
    .code-status-pill {
        font-family: monospace;
        font-size: 0.76rem;
        font-weight: 700;
        padding: 3px 9px;
        border-radius: 999px;
        background: #E2E8F0;
        color: #0F172A;
    }
    .badge-pending {
        display: inline-block;
        margin-left: 6px;
        padding: 2px 7px;
        border-radius: 999px;
        background: #FEF3C7;
        color: #92400E;
        font-size: 0.72rem;
        font-weight: 700;
        vertical-align: middle;
    }
    .status-offline {
        background: #FEF2F2;
        color: #7F1D1D;
        border-color: #F87171;
    }

    /* Títulos centrados de tarjetas */
    .card-title-center {
        text-align: center !important;
        font-size: 1.28rem !important;
        font-weight: 700 !important;
        color: #0F172A !important;
        margin: 2px 0 14px 0 !important;
        letter-spacing: -0.01em;
    }

    /* Pantalla de Acceso Equilibrada (Login / Crear Cuenta / Recuperar) */
    .auth-brand-card {
        background: linear-gradient(160deg, #FFFFFF 0%, #EFF6FF 65%, #ECFEFF 100%);
        border: 1px solid #DBEAFE;
        border-radius: 18px;
        padding: 34px 24px;
        text-align: center;
        box-shadow: 0 6px 22px rgba(15, 23, 42, 0.06);
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        min-height: 380px;
    }
    .auth-logo-img {
        width: 100%;
        max-width: 210px;
        height: auto;
        display: block;
        margin: 0 auto 12px auto;
    }
    .auth-divider {
        width: 62px;
        height: 3.5px;
        border-radius: 999px;
        background: linear-gradient(90deg, #0F172A 0%, #2563EB 55%, #10B981 100%);
        margin: 4px auto 12px auto;
    }
    .auth-app-name {
        font-size: 1.48rem;
        font-weight: 800;
        color: #0F172A;
        letter-spacing: -0.02em;
        line-height: 1.15;
        margin: 0;
    }
    .auth-app-sub {
        font-size: 0.84rem;
        font-weight: 600;
        color: #475569;
        margin-top: 6px;
        margin-bottom: 0;
    }
    .auth-form-title {
        font-size: 1.24rem;
        font-weight: 800;
        color: #0F172A;
        margin: 6px 0 3px 0;
        line-height: 1.25;
    }
    .auth-form-sub {
        font-size: 0.84rem;
        color: #64748B;
        margin: 0 0 8px 0;
        line-height: 1.35;
    }
    @media (max-width: 768px) {
        .auth-brand-card {
            min-height: auto;
            padding: 18px 16px;
            margin-bottom: 10px;
        }
        .auth-logo-img {
            max-width: 165px;
        }
    }
    /* Visibilidad clara del campo Usuario asignado (automático) aunque esté deshabilitado */
    .st-key-inp_reg_usuario_auto_preview label,
    .st-key-adm_new_usr_prev label {
        color: #1E293B !important;
        opacity: 1 !important;
    }
    .st-key-inp_reg_usuario_auto_preview div[data-baseweb="base-input"],
    .st-key-adm_new_usr_prev div[data-baseweb="base-input"] {
        background-color: #EFF6FF !important;
        border-color: #93C5FD !important;
        opacity: 1 !important;
    }
    .st-key-inp_reg_usuario_auto_preview input:disabled,
    .st-key-adm_new_usr_prev input:disabled {
        color: #1D4ED8 !important;
        -webkit-text-fill-color: #1D4ED8 !important;
        font-weight: 700 !important;
        opacity: 1 !important;
        cursor: default !important;
    }
    .st-key-inp_reg_usuario_auto_preview input:disabled::placeholder,
    .st-key-adm_new_usr_prev input:disabled::placeholder {
        color: #94A3B8 !important;
        -webkit-text-fill-color: #94A3B8 !important;
        font-weight: 400 !important;
    }

    /* Botón primario de formularios alineado a la paleta Energy & Control */
    .stFormSubmitButton > button[kind="primary"],
    .stFormSubmitButton > button[data-testid="stBaseButton-primaryFormSubmit"] {
        background: linear-gradient(90deg, #2563EB 0%, #0EA5E9 100%) !important;
        border: none !important;
        color: #FFFFFF !important;
        font-weight: 700 !important;
        border-radius: 10px !important;
        padding: 0.50rem 0.90rem !important;
        box-shadow: 0 4px 12px rgba(37, 99, 235, 0.26) !important;
    }
    .stFormSubmitButton > button[kind="primary"]:hover,
    .stFormSubmitButton > button[data-testid="stBaseButton-primaryFormSubmit"]:hover {
        background: linear-gradient(90deg, #1D4ED8 0%, #0284C7 100%) !important;
        color: #FFFFFF !important;
    }

    /* Logo Energy & Control en la barra lateral oscura */
    .sidebar-brand-box {
        background: linear-gradient(155deg, #FFFFFF 0%, #EFF6FF 72%, #ECFEFF 100%);
        border: 1px solid rgba(56, 189, 248, 0.42);
        border-radius: 14px;
        padding: 12px 12px 10px 12px;
        text-align: center;
        box-shadow: 0 6px 18px rgba(2, 6, 23, 0.28);
        margin-bottom: 10px;
    }
    .sidebar-brand-logo {
        width: 100%;
        max-width: 158px;
        height: auto;
        display: block;
        margin: 0 auto 6px auto;
    }
    .sidebar-brand-line {
        width: 46px;
        height: 3px;
        border-radius: 999px;
        background: linear-gradient(90deg, #0F172A 0%, #2563EB 55%, #10B981 100%);
        margin: 2px auto 6px auto;
    }
    .sidebar-brand-title {
        font-size: 0.88rem;
        font-weight: 800;
        color: #0F172A !important;
        letter-spacing: 0.01em;
        line-height: 1.15;
    }
    .sidebar-brand-sub {
        font-size: 0.67rem;
        font-weight: 700;
        color: #475569 !important;
        margin-top: 2px;
        letter-spacing: 0.02em;
    }

    /* Tarjeta mejorada de la persona en sesión en la barra lateral */
    .sidebar-session-card {
        background: linear-gradient(155deg, rgba(15, 23, 42, 0.88) 0%, rgba(30, 41, 59, 0.72) 100%);
        border: 1px solid rgba(56, 189, 248, 0.26);
        border-radius: 14px;
        padding: 10px 12px;
        margin-bottom: 12px;
        box-shadow: 0 4px 14px rgba(2, 6, 23, 0.24), inset 0 1px 0 rgba(255, 255, 255, 0.06);
    }
    .sidebar-session-meta {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 6px;
        margin-bottom: 9px;
    }
    .sidebar-session-kicker {
        font-size: 0.62rem;
        font-weight: 700;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        color: #94A3B8 !important;
    }
    .sidebar-status-pill {
        display: inline-flex;
        align-items: center;
        gap: 5px;
        font-size: 0.66rem;
        font-weight: 700;
        color: #6EE7B7 !important;
        white-space: nowrap;
    }
    .sidebar-online-dot {
        width: 7px;
        height: 7px;
        border-radius: 999px;
        background: #34D399;
        box-shadow: 0 0 6px rgba(52, 211, 153, 0.85);
        display: inline-block;
    }
    .sidebar-session-top {
        display: flex;
        align-items: center;
        gap: 10px;
    }
    .sidebar-avatar-wrap {
        position: relative;
        width: 40px;
        height: 40px;
        flex-shrink: 0;
    }
    .sidebar-avatar {
        width: 40px;
        height: 40px;
        border-radius: 999px;
        background: linear-gradient(135deg, #2563EB 0%, #06B6D4 100%);
        color: #FFFFFF !important;
        font-size: 0.86rem;
        font-weight: 800;
        display: flex;
        align-items: center;
        justify-content: center;
        border: 1.5px solid rgba(186, 230, 253, 0.65);
        letter-spacing: 0.03em;
        box-shadow: 0 2px 8px rgba(14, 165, 233, 0.30);
    }
    .sidebar-avatar-dot {
        position: absolute;
        right: 0;
        bottom: 0;
        width: 10px;
        height: 10px;
        border-radius: 999px;
        background: #22C55E;
        border: 2px solid #0F172A;
    }
    .sidebar-session-info {
        min-width: 0;
        flex: 1;
        line-height: 1.25;
    }
    .sidebar-session-name {
        font-size: 0.88rem;
        font-weight: 700;
        color: #F8FAFC !important;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
    }
    .sidebar-session-email {
        font-size: 0.71rem;
        color: #94A3B8 !important;
        margin-top: 2px;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
    }
    .sidebar-session-footer {
        display: flex;
        align-items: center;
        justify-content: space-between;
        flex-wrap: wrap;
        gap: 6px;
        margin-top: 9px;
        padding-top: 8px;
        border-top: 1px solid rgba(148, 163, 184, 0.16);
    }
    .sidebar-handle-chip {
        display: inline-flex;
        align-items: center;
        padding: 2px 8px;
        border-radius: 7px;
        font-size: 0.72rem;
        font-weight: 700;
        background: rgba(56, 189, 248, 0.12);
        border: 1px solid rgba(56, 189, 248, 0.30);
        color: #38BDF8 !important;
        max-width: 55%;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
    }
    .sidebar-role-badge {
        display: inline-flex;
        align-items: center;
        gap: 4px;
        padding: 2px 9px;
        border-radius: 999px;
        font-size: 0.69rem;
        font-weight: 700;
        background: rgba(37, 99, 235, 0.28);
        border: 1px solid rgba(96, 165, 250, 0.45);
        color: #DBEAFE !important;
        white-space: nowrap;
    }
    .sidebar-role-badge.principal {
        background: rgba(245, 158, 11, 0.20);
        border-color: rgba(251, 191, 36, 0.48);
        color: #FEF3C7 !important;
    }

    /* ==================== ESTILOS PANEL ADMINISTRADOR (DISEÑO PORTAL) ==================== */
    .admin-hero-bar {
        border-left: 4px solid #0284C7;
        padding: 4px 0 4px 14px;
        margin-bottom: 16px;
    }
    .admin-hero-title {
        font-size: 1.32rem;
        font-weight: 800;
        color: #0F172A;
        line-height: 1.2;
        margin: 0;
    }
    .admin-hero-sub {
        font-size: 0.88rem;
        color: #475569;
        margin-top: 4px;
        line-height: 1.35;
    }

    .admin-kpi-grid {
        display: grid;
        grid-template-columns: repeat(4, minmax(0, 1fr));
        gap: 14px;
        margin-bottom: 18px;
    }
    @media (max-width: 860px) {
        .admin-kpi-grid {
            grid-template-columns: repeat(2, minmax(0, 1fr));
        }
    }
    @media (max-width: 520px) {
        .admin-kpi-grid {
            grid-template-columns: 1fr;
        }
    }
    .admin-kpi-card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-top-width: 3.5px;
        border-radius: 14px;
        padding: 15px 16px 14px 16px;
        box-shadow: 0 3px 12px rgba(15, 23, 42, 0.04);
        display: flex;
        flex-direction: column;
        justify-content: space-between;
        min-height: 132px;
    }
    .admin-kpi-card.top-navy  { border-top-color: #0B2545; }
    .admin-kpi-card.top-blue  { border-top-color: #0284C7; }
    .admin-kpi-card.top-green { border-top-color: #059669; }
    .admin-kpi-card.top-teal  { border-top-color: #0F766E; }
    .admin-kpi-hdr {
        font-size: 0.83rem;
        font-weight: 700;
        color: #334155;
        display: flex;
        align-items: center;
        gap: 6px;
    }
    .admin-kpi-num {
        font-size: 1.55rem;
        font-weight: 800;
        color: #0F172A;
        line-height: 1.18;
        margin: 10px 0 10px 0;
        letter-spacing: -0.02em;
    }
    .admin-kpi-num.date-val {
        font-size: 1.16rem;
        line-height: 1.25;
    }
    .admin-kpi-pill {
        display: inline-block;
        padding: 4px 10px;
        border-radius: 8px;
        font-size: 0.77rem;
        font-weight: 700;
        width: fit-content;
        max-width: 100%;
    }
    .admin-kpi-pill.blue  { background: #EFF6FF; color: #0369A1; }
    .admin-kpi-pill.green { background: #ECFDF5; color: #047857; }

    /* Cabecera y filas limpias de Usuarios Registrados */
    .admin-tbl-hdr {
        font-size: 0.73rem;
        font-weight: 700;
        color: #64748B;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        padding: 4px 2px 2px 2px;
    }
    .admin-user-chip {
        display: inline-block;
        font-family: monospace;
        font-size: 0.84rem;
        font-weight: 700;
        padding: 3px 9px;
        border-radius: 7px;
        background: #F1F5F9;
        color: #0F172A;
        border: 1px solid #E2E8F0;
    }
    .admin-name-cell {
        font-size: 0.92rem;
        font-weight: 600;
        color: #0F172A;
        line-height: 1.25;
    }
    .admin-email-sub {
        font-size: 0.74rem;
        color: #64748B;
        margin-top: 1px;
    }
    .admin-pass-inline {
        font-family: monospace;
        font-size: 0.85rem;
        font-weight: 700;
        color: #334155;
        display: inline-flex;
        align-items: center;
        gap: 5px;
    }
    .admin-role-text {
        font-size: 0.84rem;
        font-weight: 700;
        color: #334155;
        display: inline-flex;
        align-items: center;
        gap: 5px;
        white-space: nowrap;
    }
    .admin-note-footer {
        font-size: 0.82rem;
        color: #475569;
        margin: 10px 2px 10px 2px;
        line-height: 1.45;
    }
    .admin-note-footer code {
        background: #F1F5F9;
        color: #0F172A;
        padding: 1px 6px;
        border-radius: 5px;
        font-size: 0.79rem;
    }
    .perm-pill-on {
        display: inline-block;
        padding: 2px 8px;
        border-radius: 999px;
        background: #DCFCE7;
        color: #166534;
        font-size: 0.72rem;
        font-weight: 700;
        margin-right: 4px;
    }
    .perm-pill-off {
        display: inline-block;
        padding: 2px 8px;
        border-radius: 999px;
        background: #F1F5F9;
        color: #64748B;
        font-size: 0.72rem;
        font-weight: 600;
        margin-right: 4px;
    }

    /* Botones de acción en filas de Usuarios Registrados (sin recorte de iconos) */
    [class*="st-key-adm_btn_"] .stButton > button,
    [class*="st-key-adm_btn_"] button {
        padding: 0.40rem 0.25rem !important;
        min-width: 44px !important;
        min-height: 40px !important;
        font-size: 1.08rem !important;
        line-height: 1.25 !important;
        display: inline-flex !important;
        align-items: center !important;
        justify-content: center !important;
        overflow: visible !important;
        white-space: nowrap !important;
    }
    [class*="st-key-adm_btn_"] button div,
    [class*="st-key-adm_btn_"] button p {
        overflow: visible !important;
        text-overflow: clip !important;
        margin: 0 !important;
        padding: 0 !important;
        line-height: 1.25 !important;
    }

    /* Tabla estilizada de Auditoría / Historial de Accesos (encabezado azul marino) */
    .audit-table-wrap {
        width: 100%;
        overflow-x: auto;
        border-radius: 12px;
        border: 1px solid #E2E8F0;
        background: #FFFFFF;
        margin-top: 4px;
        margin-bottom: 10px;
    }
    .audit-table {
        width: 100%;
        border-collapse: collapse;
        font-size: 0.88rem;
        color: #0F172A;
    }
    .audit-table thead th {
        background: #0B2545;
        color: #FFFFFF;
        font-weight: 700;
        text-align: left;
        padding: 11px 14px;
        border-right: 1px solid rgba(255, 255, 255, 0.14);
        white-space: nowrap;
        font-size: 0.84rem;
    }
    .audit-table thead th:last-child {
        border-right: none;
    }
    .audit-table tbody td {
        padding: 10px 14px;
        border-bottom: 1px solid #E2E8F0;
        color: #1E293B;
        vertical-align: middle;
        white-space: nowrap;
    }
    .audit-table tbody tr:last-child td {
        border-bottom: none;
    }
    .audit-table tbody tr:nth-child(even) td {
        background: #F8FAFC;
    }
    .audit-evt-ok   { color: #047857; font-weight: 700; }
    .audit-evt-warn { color: #B45309; font-weight: 700; }
    .audit-evt-err  { color: #B91C1C; font-weight: 700; }

    footer {visibility: hidden;}
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


# ==================== LOGO SVG CORPORATIVO ====================
def obtener_logo_svg(modo_oscuro: bool = True) -> str:
    txt_main = "#F8FAFC" if modo_oscuro else "#0F172A"
    txt_sub = "#94A3B8" if modo_oscuro else "#475569"
    html = f"""
    <div style="display:flex; align-items:center; gap:11px; padding:2px 2px 10px 2px;">
      <svg width="44" height="44" viewBox="0 0 64 64" fill="none" xmlns="http://www.w3.org/2000/svg">
        <defs>
          <linearGradient id="geShield" x1="8" y1="6" x2="56" y2="58" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stop-color="#2563EB"/>
            <stop offset="100%" stop-color="#06B6D4"/>
          </linearGradient>
          <linearGradient id="geBolt" x1="24" y1="14" x2="40" y2="50" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stop-color="#FEF08A"/>
            <stop offset="100%" stop-color="#F59E0B"/>
          </linearGradient>
        </defs>
        <path d="M32 4L54 13V30C54 45.2 44.6 56.5 32 60C19.4 56.5 10 45.2 10 30V13L32 4Z"
              fill="url(#geShield)" stroke="#38BDF8" stroke-width="2"/>
        <path d="M35.5 14L20.5 34.5H31.5L28.5 50L43.5 29.5H32.5L35.5 14Z"
              fill="url(#geBolt)"/>
      </svg>
      <div style="line-height:1.15;">
        <div style="font-size:1.02rem; font-weight:800; color:{txt_main}; letter-spacing:0.01em;">
          GUARDIÁN ENERGÉTICO
        </div>
        <div style="font-size:0.72rem; font-weight:600; color:{txt_sub}; margin-top:2px;">
          RD · CONTROL BTS1 v2.0
        </div>
      </div>
    </div>
    """
    return limpiar_html(html)


# ==================== LOGO EMPRESA ENERGY & CONTROL (LOGIN / CREAR CUENTA) ====================
LOGO_ENERGY_CONTROL_B64 = "iVBORw0KGgoAAAANSUhEUgAAAXwAAADhCAMAAAD8tv7RAAAA/1BMVEUKJ00LcuwNoXT3+fdrbG4fMj02SmYuRWKepK0iJG5jm6FNX3YWYmYrqoRkc4hGWXKp0NhfY54vhOU0R2IAAP8xunYveLuIlaZWt5oA//9Ok99vop1rpOAjd/8hN1V///9+f/5Cro5Xqv12xK2sucyKzLkKfxGGsdwA/wBV/6pEjN5//38tPlZjdIqh47Xb27sftLR2unZowacAKrg/iuCXz8H/AAD/AP/usbFJXXZ/AACCqNPItsj//wDK5uoAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAACdjPpGAAAAQHRSTlP9/v4JBQSo1R4DFmcK8lOUMBTrXgEDA1SeAaNlZwOrAgLMBGAhSgJMAQPQAkOXGwsDA4oDt0EBAQjGAocOAUkA4Z/D4wAAGDVJREFUeNrtXYl22ziylVMguJoUbdmOLK+J4qSTydI9M909b8P//9UDuGAHSMm2RNJEn9NJJIIiL4sXtwqFwoLM7WhtMbLrXUOCmlY+rGAGf25vA3yAKGpMv4y20Wz5h2sBycOF3EIMM/gHa3ihtYSgGfxDtL8I6NgvUvo6qA3BDP4rtJIkBvh4pp2XbsjKJTFJDfAXmp0/kOWW/m8Gf2/oHZ/HJuUvFpF6+AdyPYP/POjzjfUJmJTPSL+UjrgkN1/pQ5rB3xd6yKmBlyQzv4os4BfyiHtPlmc39AnM4O9r9bWULw3bt1K+MuLCLZydAH0EM/i7u6+UL3IsyDzRXSwL5bMRd90ecUuuT85gNaudvcw+keANf8q2DygO/raCXwatsr8kn09ORsQ6wwGfkX2hxg6gQR/KhtZDG/i5TPgnJ8vxsM6QLD83x1JC8a+BhyQtrIZPD8sjxjTrS0r4o2KdoYAPqMTOwRTyIlz4WiU3LynhM9a5ncHfGX0rvNT2oxQvOhpmsvQDI/xxsc5QwHcomUXRiXyldxB5iBnpjIt1hgJ+aTJ+71Z5BDXpjIt1hjPgwr7YFyycUJIbhv3ZUncOZvB7Nbwf9hiCNUWcqUzGOoTM4O/c7LGDHo1FNanK/MqwP7kekYc1IPDtUbPulrO4WkP4I9M6Q6IdCPci/ICrzLFpnQGBH5Bid+xDiFfkYVWpzNFpnQGBv5fYjCSVOT7WGZDU3ENspjXh35yMk3UGxPnBzmITM4VPVWaDPdU6tzP4e8odwLsSPntdLlvCHx/rDAb8bGfsdcIfH+sMBfyYRLsozTBkhB9LKnOEWudo4GtZUTG56oU5LvI8SrbAGusnVOYYWedI4LO0kABJ2G+6gS9y0CM3638K0hkh6xwHfEQ2USVw6qnvrBN7nEeNJIrLcgWt5X/gKnOUrHMU8BHzp8K0XtpQdnJOmG4r3Es9kUdSmRXrlDP4PbDfcoOu8I/8Rg8qRwm37FYifBfrwP3vv9/vFWiG5OIigamBn8neFGNyj87BpQN5oqjME0e+DlzUf/7aGcS25wWaFPiof+Q+zIk7Z1khfMY65hzWNwri8uPHJVR/3aUlomcyIfB3CNyn4IaePBCZdKyskxD447Rqf8BuGNKe7+ue74FcTAn8np5smHigJ6CSjm0Oi47Hj++advpjFwwz8umU9/z0era/ODj2ZW+zDzznuVVJx8I6FHuO4G4YJhL2tOfHV7P9A4O/ynpOWOXEu8xQVZm2mfNvCvYUw94OcKL3fDXbPzD4Qb/RFm+9Zk9gpRC+hXUgg8d3SnukH/XSORmcqj1P4ZXWmx4W/P/tN2NSdN2tRviMdT7o5vv+ndbek9/7Gb6lZzIB8PsZfif2VGWeaayzclLHKf/Lv/tgKPV8PH1l4jko+P2mCgt2oK9pKtPGOoJ03gO8F8TTQ+nwnh8B/hA912MHv5fhd2K/vm1SpNxa54Lrlffsn++5buk04N/sPT+9iuI5KPhZj/QQDB3Yk1864ZtaJyOPfKyMfpB2BH2Ep65L/NIaPj0W7p9Ezy9jB3/dPVcYdiqLhGw17A3WSci/G9A2zGJ/kU1f7havzCf6EtB/fjxte/42AQ8X95iY9RK+rjItWueC00UlL4V4fE+yrnfzvTw+rPkI0NlzBOBD7GeevPMeDZVpss4955lNTdWZeBj+Z4vanq1bK0wfXqGowKEtn+JUdKRedmB/c9LFOhecZqCOZhpPw806oic0+oz3zMZPO7SdezNxvO2+ScT3x3UEy/zSeKhj4PxisMwv6aX5MgHw3an4nWWjLCqzYp211U065U+Fhyn9EZ57s2ckfRRNwfIDR04s7kE6BuGbrCMGTW6rf/bjncz2gojX6GkK4LvQ71SZH8hnk3TMuE4LlxQLtjwQ64j0aDwieRhYTwF8sK7kT7sMH8Vgwf4MVg7WkeqPWD/0sc698eG7l0/KOgr41lz8EGLYg3SM3GQxuNpeh1MP73Ajt/bsUkrjoR1sk/jx7iqTtq2LdRSwOO94vKUn8mjp6XiYYwV/bQ1udslMq8o0o8lW7pACZqfO3xEeltazB2ONB3wr63QxPthUZoeHpUazTzviO7I3a2WsF5/MPY7ULHYP6txaCd9knSfBL09WGfneBeGFo+dFZ89xqZ3QvsTHrzKt2FMPS6Gdby475Xb96GCdlfRuKPONv0tvxHrs4FvTpnJ/mqstlmllnTX5sanb0qUjHe6ErEYdjLXcNfFteOBbKV8z4L6kc/JZ1zqe981P3XywMPQQZ6yXFptHAN9G+R2s41CZJutUKNZt7YodOKj7yQmx+7GMDXygfiq2aB0f+IldZTLWgYfE3ZRI2C+JusHmdYMr9uYkpFGBj5oygTtqHXm5p9ZudhlqwBfZlB2Btfu5JKMEH8W8TCC2BfJ3DitUrPN/S39TLfXRE2HwucDZK4nNg1p+5CoT6A0mGylSMvre9lURNh0RhiaiaRuPE8pYdcL4y5L+gcAHiHz1GX2Ub6ZI9W43CkskvgjDA6eWF+b144PfVUfKo/JXbtLpapoPIEcYfjhjC3Yf7MuIwe8qauEZb29dKrOzndGB2hV5uPDEFi7ItCy/I13HM3F+71SZndgb0kTE68EtND8dsD7hocC/81q+L5a5P+FfegII3w4k5Y8PPnQUUAv3UJndhH+7Q4RBcmKfyLTAX3ekhmOPytyb8FcPvqBxpscWHl9rrvDY4K/4mnN7u3PI/GepzA+22JkjwnD/Wj7sIDg/6rB8K/hrx+TV7irTCPZrScf0qfDprz8nB365D/iXzyCdW8ewaU86PorQHLTlfzAT8ftiv3VMdUu541ah+e7j2wPfyvnrfz6D8B2ld37rTm34NjXwV/uonWeFFVZOzWtL6nkSqTkHFJoD1vnPIXz3OoYLO8wiGfbizYG/sKnM5YuqTIvYvJfc211LBEwpvGD49JTwv76ka+sdWjP7MPxGAmtmVHN/wj+DS19yTWbyDpDe6+VGCr53LsWI5yfPiWV6c0kE73CKSaRlK8kkwWdt63wA2kwWIi8Yy3TxDjdzacEWmSbtQDt/nqe4U2uWcP0ahK/7WV9AiescNqh2aMtvM0c2HTuZJ2T79eTs7MQ9bb6PytT9rHbI7b1Id9zgV5ZfIpJ072QO7vYT4PM+KpMPufAoL09HT0cS+eQ4Wcqwx3ospf1rp1imOeS+k0xf0NDyNcorDA382KI79VzNtd6A/+0BYOdYpvLo162ps5IkorbR44F1JhnOIuj+U6eXqxtnLLNXxnLGTZ+V1OEk9OngrHOc/PxksWOmrNyc2eJ9y4hLFez+2LEM1QQ430b6uG/fBwJOwv+r3ymkupmnpweoXToo8G2k311opzV8B+tYZ8yd6B+sgOAAwU/3qfbiZ52b/ktURLa4VDrzCb0N8JE1maHfkIscrLPbfqBqwd6q1PI9eRvg2zeh7Cf1HXMsRl5mp5/7SS20/IO8FfDtScs/+5j+yso6u+8AnfEaeFTo/DjS/tFHAT+zgt+H9cHOOje7b0KcENicUrVz+vgRjrV393FoJ92vsqArYXyvDaCrzSE+fWJv2zfyVsBfubDvUWnKrnV2UZnyW9TYe3K0jdMPvxTUs+twZ9UX+yzLLipTjSDdJ8m3L4S8FfCRdzq3u3T7zQuRziDa4tDYewv6dhGPjXV2VZlvFnzUlcDjF/s2D+tseSytMjLw16RzxxQv7dtY52a0pHPoEu49dqvx6U0L67jzMmfwdQ+p1+baZX/W2VNlvkXL77VzhLuCvsXD2ltlvknO77Fnyp0LfTOucz1iwieH3y2oz9581PazXnGdEavMI4AP/XalDCOb5jFY52w7XpV5DCcrcBfP14q5B2AKzevpqMxjgN9vpyzr3ojGzPn12LE/Qmyn51bEBWj7ZemsM26VeRTwSdxzW9BqG+jAo3XGrTKPA741ZcoRZosk7tFZ57pnitQMvoq+HM/HaYL9G3E3I6/GOmNXmUcCX/K0cMoqX3p5KAVrXGfMscxjgk9Nvyrni/Oq2nGQdWj/HCysczMB0jlW0tQ5riENUPVP1CU7kRZNHnUs87jgN60E/jD86JekpB7v9aRU5hHBz4ISlFeh9Id6tGjy5/GrzGNbvhJ1iELvhonKiojxu7aDAp/yilvzsE37ZA+r3+qfGfxdBmFXWkMIajT5bHmUjOIpg89yJ92sI3tYN1MhnQGBj1Z5L9a5ng72wwHfNcnFWEfysKaiMocFvot1UpV1pqIyBwV+6Qp2MtYRcZ3rSYQVhga+K3eZsc49Z51JxDIHSDsOnc9Yh8d1qMp8IDP4Ly/zvazzr8lMXg0RfFcum6J1pkX4Q6KdbtY5gxjN4L8G60TunOVW63yeGOkMBXzXbkIpi/U3rDM50hkK+KsswtawTsZnzqcTyxyi1EwdZWBqrTOhWObwwKdWrRs/rtbsNtHkCcUyhxjbCYi6SXGzSKJmnespYj8g8BnUUBhrciutcwYrNIP/6vC33BM2C+Nq1vk8hRSpgYNPIG7hj5plcRXrTJN0hgZ+nRhL4Udthixjna9wu57BPxj8fElcFdeBCarMgYJfwd8uybokN2c3EyWdYYIvLUnJyNn1ZLEfKPhteyAfvk5TZY4A/Ev474mqzBGAT2BJJmv3gwe/Cu/M4B+N9Wfw5zaDP4M/txn8Gfy5zeDP4M9tBn8Gf24z+DP4c5vBn8Gf2wz+DP7cZvBn8Gfw53aIhh5YQ28KfFgN1PJR1jTEGvt/9Y/BLsNZo6BKauu5OhHV+W8xUYuLHcsKYMkajNTy5SK/nfC3u2sD9Ozw2tjXa15DlgrMwI/O/1G3c7nF59EgoadgQl7guztcpAnp2FNuFbNt+NICL8LwDqdVQclnWv/qeZ3bNa8ZvZGFp7jxZogJS0hZOseqXXsPJlGqLK/GyVGNf9zgI70OYWHd4oM/qMJWHhs97/erhuF1wb8aHvhgVidJnVcZkCS0F9PI9r6AiHzma8bWbwx8ZCnLEzloOCMbx42h/dFPOHqwz+CxG/iA6lYptoA2i7yDsvpGFXIJ71d1FPCV4tj6GDquR/XByt2g9kv1t3gB8k3KTT+2P6eNtzpzK0MD867q60qqW9O+tYFfXylbQwb0dOJiVubJPeDfqU0hR+SSd4j4lZ/r+31KiPC6v9Xi9Mi3fbdWSwMXWFBQmKyrH1/LHYOV79IRp7INf+EMI1SMACknhy7wrywUG11dXW02V+yXIqrYqLyLFHnHrrjScvSbjWS5cLWh/11dLeuO31nRourgLZOJuGCiL7mqGz24bpH0JrefgdWacxKXMfGDLxa04/qdhLzGHzdGi5qbuqvvigP8d/PTJetCv6eSVroKw/KXzcWXNRLfoXHpCFSIKSd3g7+Js1huIHZW+k6EYsOJquWwKeT4uBhGpL5jNixSos0lRKK2dji0gyjmj5UXPwoVc0pa8AsS8yqo1m1cS2k5u7TXYl6/NQ3MIMnQMOU75DT4hERsasEkLfuyCMVHrBX0h1r5RaJqPAqXVSHQ5l/SyTvAN8YhAT5WBUbMtZxeMKFaSChESfs9BR+Rn+rBObeh1NwSNLQRurhWdjO4xRa5PcnqpAGqKAXocSV9brV9xCQ3dJNq27l2Y/Q3ja0ECd974e5KLJ0Hs44HfVe/2MBv66dvkNxABj+0yjtkKf5dlUwQ4IdSj8i5+TYsVAaRQf7LimkIrVmGYCWdxCosM4ZgQ+7Ytj0USODrZpV5wedtSfWopTB0wczIZ/nEZflWuWDf15kSxdqU45QbnNuT0asqVCLl5WV1SkGGuVYl8CwXXvDaJZkWnGj+xI66zS7w2SsD/cAPrEW5cUVHLvC/X8mNjX7u3fRAu4EwlH/EBr57T0oKfqRsw434XRreKNJPk9udEX77+rOB5jTu0lbONzTqC76jRig9+bqnzmcbYivgh1hSaxHj8JwPRyBXK0pYSXAD/ESSfWlaSN8zaaBwCB9usSHhkVoKjw7oGaFCeq37MiBbiRmTlhDDxT8KLN1XqaAZ/ieU7oE+UvW+zk3ww620DwZOz6U7BYl7/eCnGvhMSEIuvs0k/lWtDdN+Evg4j6JSWGwbC8sV8HNpfxTxepem4TfqiW/klNk9jGjhenzK0602YWSHhxLxRMpGUeKe68pXpfpUlaEsLcukLPmt4q16p6n0ju8E/t8qZGz4SIScqO9ISGAJ/Fx1TZlzEsSxXNqoslRJbfJHYYylurq6YgwXFXmkHXhPlgthCD4txK6G+d/ymxJp8icSF0pbyg+MNfDbWFsktEdQnVz6YC/wa32DYpBuKpUNoqLTgt8RCJkTlMz3TvQBUNRsJ3J5wYrlsT1wYKqrvOkZ4hRU8EMP+A/SGJM1428qnAKOFYmBqJwIYmcj7qlF4rlVk4DSrZTNyQvxqLd7gM9HPtyONGIEDXkTFsPBr2eSSnFzWePzCLyJvFVrIbGoFrtCZBtaBjFskjvi92ilHcFy7W2tAcS1q6O/7PB5wW+eM39Wi9Y/RFkkWMAFfqi0nCImdD7HoWjBD0jo2cy2Bb9R7og/RR5RFB+p0g/4m63HDRDnHCzcx3OivX8ay9kGXAG+9K0g9kgVUgoIMvhrFfxWFotbN64mJzvEdvzg3zk3NBRXkLbMeK5LP8XyFSZw6EwRMcByNbbC6hHwNy8hpREsiyXi5s8Dt4EUfiWNx98X/E1VJWKt2518Nd/d4OcGP/rB9+xspYMvgGtZVvKsiEJooVNnCjXFpFZhFv6VLxwvrK9PzOCxWH7cmpJi+aUX/JUK/lUFvnBxij8NU/BYvjltKDifX6UEPicBpRVFsbFYvhjF6n35hCO10Oy6xVizhZX0RiTGDKH2pCRPOJJdXHqzIHso4pEBp7He4BMb+NL4zCNg68gcUHYIrLU/FVjAD32zfVywgFDS6mPklt/e/n/sbC3uMkIPlaeKFcMvHaS/+Fnvf1mH2EsWwEksaqc0adkP/k8H+IGkbdqTi2fNNbBJO/EO4GcSk5AgC4KMlQYsCdXwyARfcmuq6DpIexDrY4BTZ4qBkJ1B3l/IiOnL8YNq2qOeTMtrOR6AHPKMykD4zdDb8qmsDGITfGVoCsqojLkhMJ2/7T3gxooi0S0fjB2DE2YQyGb5a8ULx4qrxN8WPdbpCBkI3wtL8UjN8uW91nE9GdI+cNa/UJ6M8N2w5Cva1E4pW7HV8qWXrgDVfWbvWT+pyWYKAg/4sWTMYZojdJXi+grXNtpxhbLEuTN1f25jAIqFd5tGld+PlXD7yhVUrr6/u5OigHL8BudXeSHFSMsOqcl75lGUygGDFnx5F4yCnhxL9pT0dLJqVDzgO8KybNbBAr5zPyB+bjXgb0aKS5L7ds1dGjTlPjwlDlMo5KimjXa+GO+nafmZY5vHKqq5dUym7Ap+bA++FgTZwAdbBpN8bsk3FHESbzhZn8VZaZyZOrHP7IYTQtzB+XrySiqDH7miIPxdBudMVg/wiQw+sW9fnoIVfDWSWb2SBvi5ErTpkTGl7JVuCuXclziC7buEWMBPFfAjrc68Ab4dfVznib6U5ds3Ut1Uc3U28CGWpqwxZ5HQpg/BlgkFtum5MlcmYFXb32JbumBQX0xqziIi0gW+TmeRBXwbLgUTHRbwXZwfdoLPLjbB5g24LD+u8pDyTcrU5n8ZfoIYqgpHJFgN5zdCK3GlMLBLKVUUcC6F/iNlhC/bb/zgs/c9lGdzDM5v5h2wlp9bW76q81dkm55bGzOmUvy1Oa36QVX3O60yksI6Gwc1WRn1Yfq4ySGKA1CigUy6lzz850tmjdJ6Ri3EVT4NokNPeGd/WPUN5wXvIKfn1MnmOAz5NysiX/t51AYQWhBEin91yuaG/6e5VTnrqIr70AutjsJyrlN7cvQiiyMasKFefRC7ExjpeFoJ34ClB0kerjwLW/jmnyw/V2Fe+rImxfFgzHjVS1aAwI7LJlBzyj64+E5egd8kSQVaqyb09ARNS8Ymihuzk7M16WH0jHLHKuEJ5+2cYyHPbEJRmVXaw/ClPDweNvBnNpdtBzPRtP1O/aZJsQQxWNUfGNdQX0DM7jQwzQ4FnpMTcshlQdzlrONvclJJLUvEZ5i8jXYw8F0+T8g23dMkZDTlGr7HAN+103PJ0pVz082cwX9J7O0+d8lcbvW53EEMM/gv3Ups8fqYy70MdU9wBv/lW5RK+IdF1OZOSo5v/uy1mjP4bnkcoTxP87xSpRK/RNWnEXlL7bCWryyV4TJdUepoBv/12goh6s9lsV7ZAZX0Y4Rmy5/bYdr/A3ai1ph5kWs1AAAAAElFTkSuQmCC"


def obtener_logo_energy_control_data_uri() -> str:
    """Usa logo_energy_control.jpeg/.png local si existe junto al script; si no, usa el logo embebido."""
    base_dir = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else "."
    candidatos = [
        ("logo_energy_control.png", "image/png"),
        ("logo_energy_control.jpeg", "image/jpeg"),
        ("logo_energy_control.jpg", "image/jpeg"),
    ]
    for nombre_arch, mime in candidatos:
        ruta = os.path.join(base_dir, nombre_arch)
        if os.path.isfile(ruta):
            try:
                with open(ruta, "rb") as f_img:
                    b64_local = base64.b64encode(f_img.read()).decode("ascii")
                return f"data:{mime};base64,{b64_local}"
            except Exception:
                pass
    return f"data:image/png;base64,{LOGO_ENERGY_CONTROL_B64}"


# ==================== VELOCÍMETRO SVG DE AGUJA (ESTILO APP MÓVIL) ====================
def _punto_arco(cx: float, cy: float, r: float, ang_deg: float) -> tuple[float, float]:
    rad = math.radians(ang_deg)
    return cx + r * math.cos(rad), cy + r * math.sin(rad)


def _path_arco(cx: float, cy: float, r: float, v1: float, v2: float, vmax: float = 850.0) -> str:
    a1 = 145.0 + (v1 / vmax) * 250.0
    a2 = 145.0 + (v2 / vmax) * 250.0
    x1, y1 = _punto_arco(cx, cy, r, a1)
    x2, y2 = _punto_arco(cx, cy, r, a2)
    large_arc = 1 if (a2 - a1) > 180 else 0
    return f"M {x1:.2f} {y1:.2f} A {r:.2f} {r:.2f} 0 {large_arc} 1 {x2:.2f} {y2:.2f}"


def generar_svg_velocimetro(
    valor_kwh: float,
    titulo_linea1: str = "Proyección de Cierre",
    titulo_linea2: str = "de Mes (kWh)",
    subtitulo_pie: str = "",
) -> str:
    cx, cy = 190.0, 174.0
    r_outer = 130.0
    vmax = 850.0
    val_clamp = max(0.0, min(vmax, valor_kwh))

    segmentos = [
        (0, 425, "#2575B8"),
        (425, 520, "#1D8FA3"),
        (520, 650, "#EAB308"),
        (650, 700, "#F59E0B"),
        (700, 850, "#DC2626"),
    ]
    arcos_svg = []
    for v1, v2, color in segmentos:
        arcos_svg.append(
            f'<path d="{_path_arco(cx, cy, r_outer, v1, v2, vmax)}" '
            f'fill="none" stroke="{color}" stroke-width="22" stroke-linecap="butt"/>'
        )

    arcos_svg.append(
        f'<path d="{_path_arco(cx, cy, r_outer - 22, 600, 700, vmax)}" '
        f'fill="none" stroke="#FDE68A" stroke-width="18" opacity="0.65"/>'
    )

    marcas_svg = []
    for v in range(0, 851, 50):
        ang = 145.0 + (v / vmax) * 250.0
        x_out, y_out = _punto_arco(cx, cy, r_outer + 11, ang)
        x_in, y_in = _punto_arco(cx, cy, r_outer - 11, ang)
        stroke_c = "#FFFFFF" if v % 100 == 0 else "rgba(255,255,255,0.65)"
        stroke_w = "2.2" if v % 100 == 0 else "1.3"
        marcas_svg.append(
            f'<line x1="{x_in:.1f}" y1="{y_in:.1f}" x2="{x_out:.1f}" y2="{y_out:.1f}" '
            f'stroke="{stroke_c}" stroke-width="{stroke_w}"/>'
        )
        lx, ly = _punto_arco(cx, cy, r_outer - 27, ang)
        peso = "700" if v in (0, 700, 850) else "600"
        col_txt = "#B91C1C" if v >= 700 else "#334155"
        marcas_svg.append(
            f'<text x="{lx:.1f}" y="{ly + 4:.1f}" text-anchor="middle" '
            f'font-size="11.5" font-weight="{peso}" fill="{col_txt}" '
            f'font-family="Inter, system-ui, sans-serif">{v}</text>'
        )

    ang_aguja = 145.0 + (val_clamp / vmax) * 250.0
    nx, ny = _punto_arco(cx, cy, r_outer - 20, ang_aguja)
    bx, by = _punto_arco(cx, cy, -22, ang_aguja)
    px1, py1 = _punto_arco(cx, cy, 6.5, ang_aguja + 90)
    px2, py2 = _punto_arco(cx, cy, 6.5, ang_aguja - 90)

    color_val = "#DC2626" if valor_kwh > 700 else ("#B45309" if valor_kwh >= 600 else "#0F172A")

    partes = [
        '<div style="display:flex; justify-content:center; width:100%;">',
        '<svg viewBox="0 0 380 284" style="width:100%; max-width:395px; height:auto;" xmlns="http://www.w3.org/2000/svg">',
        f'<path d="{_path_arco(cx, cy, r_outer + 15, 0, 850, vmax)}" fill="none" stroke="#E2E8F0" stroke-width="3" stroke-linecap="round"/>',
        "".join(arcos_svg),
        "".join(marcas_svg),
        f'<text x="{cx}" y="{cy - 44}" text-anchor="middle" font-size="13.5" font-weight="700" fill="#334155" font-family="Inter, system-ui, sans-serif">{titulo_linea1}</text>',
        f'<text x="{cx}" y="{cy - 26}" text-anchor="middle" font-size="13.5" font-weight="700" fill="#334155" font-family="Inter, system-ui, sans-serif">{titulo_linea2}</text>',
        f'<polygon points="{nx:.1f},{ny:.1f} {px1:.1f},{py1:.1f} {bx:.1f},{by:.1f} {px2:.1f},{py2:.1f}" fill="#1E293B"/>',
        f'<circle cx="{cx}" cy="{cy}" r="11" fill="#1E293B"/>',
        f'<circle cx="{cx}" cy="{cy}" r="4.5" fill="#94A3B8"/>',
        f'<text x="{cx}" y="{cy + 72}" text-anchor="middle" font-size="31" font-weight="800" fill="{color_val}" font-family="Inter, system-ui, sans-serif">{valor_kwh:.0f} kWh</text>',
        f'<text x="{cx}" y="{cy + 94}" text-anchor="middle" font-size="12" font-weight="600" fill="#64748B" font-family="Inter, system-ui, sans-serif">{subtitulo_pie}</text>',
        "</svg>",
        "</div>",
    ]
    return "".join(partes)


# ==================== SUPABASE Y CÁLCULOS TARIFARIOS RD ====================
def obtener_credencial_default(clave: str) -> str:
    try:
        if clave in st.secrets:
            return str(st.secrets[clave])
    except Exception:
        pass
    return os.getenv(clave, "")


@st.cache_resource
def obtener_cliente_supabase(url: str, key: str) -> Client | None:
    if not url.strip() or not key.strip():
        return None
    try:
        return create_client(url.strip(), key.strip())
    except Exception:
        return None


# Tarifas referenciales BTS-1 por distribuidora (RD$/kWh)
TARIFAS_DISTRIBUIDORAS = {
    "Edesur": {
        "tarifa_t1": 6.09,
        "tarifa_t2": 8.59,
        "tarifa_t3": 12.89,
        "tarifa_alta_rd": 13.09,
    },
    "Edeeste": {
        "tarifa_t1": 6.17,
        "tarifa_t2": 8.71,
        "tarifa_t3": 13.04,
        "tarifa_alta_rd": 13.26,
    },
    "Edenorte": {
        "tarifa_t1": 5.97,
        "tarifa_t2": 8.51,
        "tarifa_t3": 13.83,
        "tarifa_alta_rd": 14.04,
    },
}

DEFAULT_TARIFA_BTS1 = {
    "distribuidora_activa": "Edesur",
    "limite_t1": 200.0,
    "tarifa_t1": 6.09,
    "limite_t2": 300.0,
    "tarifa_t2": 8.59,
    "umbral_bts1": 700.0,
    "tarifa_t3": 12.89,
    "tarifa_alta_rd": 13.09,
    "limite_cf_bajo": 100.0,
    "cargo_fijo_bajo": 40.0,
    "cargo_fijo_alto": 127.0,
}


def detectar_distribuidora(t1: float, t2: float, t3: float, t_alta: float) -> str:
    """Identifica si los precios actuales coinciden con una distribuidora referencial."""
    for nombre, vals in TARIFAS_DISTRIBUIDORAS.items():
        if (
            abs(t1 - vals["tarifa_t1"]) < 0.005
            and abs(t2 - vals["tarifa_t2"]) < 0.005
            and abs(t3 - vals["tarifa_t3"]) < 0.005
            and abs(t_alta - vals["tarifa_alta_rd"]) < 0.005
        ):
            return nombre
    return "Personalizada"


def obtener_etiquetas_tramos(cfg_tarifa: dict) -> dict:
    """Genera las etiquetas de los 4 tramos ajustadas a los límites configurados."""
    lim1 = int(round(float(cfg_tarifa["limite_t1"])))
    lim2 = int(round(float(cfg_tarifa["limite_t2"])))
    umbral = int(round(float(cfg_tarifa["umbral_bts1"])))
    t2_ini = lim1 + 1
    t3_ini = lim2 + 1
    t4_ini = umbral + 1
    return {
        "t1": f"0 a {lim1} kWh",
        "t2": f"{t2_ini} a {lim2} kWh" if t2_ini < lim2 else f"{lim2} kWh",
        "t3": f"{t3_ini} a {umbral} kWh" if t3_ini < umbral else f"{umbral} kWh",
        "t4": f"{t4_ini} kWh o más",
    }


def obtener_parametros_tarifa(source_state: dict | None = None) -> dict:
    """Devuelve el diccionario de tramos, precios y cargos fijos configurado por el usuario."""
    estado = source_state if source_state is not None else st.session_state
    t1 = float(estado.get("tarifa_t1", DEFAULT_TARIFA_BTS1["tarifa_t1"]))
    t2 = float(estado.get("tarifa_t2", DEFAULT_TARIFA_BTS1["tarifa_t2"]))
    t3 = float(estado.get("tarifa_t3", DEFAULT_TARIFA_BTS1["tarifa_t3"]))
    t_alta = float(estado.get("tarifa_alta_rd", DEFAULT_TARIFA_BTS1["tarifa_alta_rd"]))
    dist = str(estado.get("distribuidora_activa", detectar_distribuidora(t1, t2, t3, t_alta)))
    return {
        "distribuidora_activa": dist,
        "limite_t1": float(estado.get("limite_t1", DEFAULT_TARIFA_BTS1["limite_t1"])),
        "tarifa_t1": t1,
        "limite_t2": float(estado.get("limite_t2", DEFAULT_TARIFA_BTS1["limite_t2"])),
        "tarifa_t2": t2,
        "umbral_bts1": float(estado.get("umbral_bts1", DEFAULT_TARIFA_BTS1["umbral_bts1"])),
        "tarifa_t3": t3,
        "tarifa_alta_rd": t_alta,
        "limite_cf_bajo": float(estado.get("limite_cf_bajo", DEFAULT_TARIFA_BTS1["limite_cf_bajo"])),
        "cargo_fijo_bajo": float(estado.get("cargo_fijo_bajo", DEFAULT_TARIFA_BTS1["cargo_fijo_bajo"])),
        "cargo_fijo_alto": float(estado.get("cargo_fijo_alto", DEFAULT_TARIFA_BTS1["cargo_fijo_alto"])),
    }


def construir_cfg_distribuidora(nombre: str, cfg_base: dict) -> dict:
    """Combina los límites y cargo fijo configurados con los precios RD$/kWh de una distribuidora."""
    vals = TARIFAS_DISTRIBUIDORAS[nombre]
    cfg = dict(cfg_base)
    cfg["distribuidora_activa"] = nombre
    cfg["tarifa_t1"] = vals["tarifa_t1"]
    cfg["tarifa_t2"] = vals["tarifa_t2"]
    cfg["tarifa_t3"] = vals["tarifa_t3"]
    cfg["tarifa_alta_rd"] = vals["tarifa_alta_rd"]
    return cfg


def calcular_cargo_fijo_mensual(kwh: float, cfg_tarifa: dict) -> tuple[float, str]:
    """Determina el cargo fijo mensual aplicable según la nota de la tabla BTS-1."""
    if kwh <= 0:
        return 0.0, ""
    lim_cf = float(cfg_tarifa["limite_cf_bajo"])
    cf_bajo = float(cfg_tarifa["cargo_fijo_bajo"])
    cf_alto = float(cfg_tarifa["cargo_fijo_alto"])
    if kwh <= lim_cf:
        return cf_bajo, f"Cargo fijo mensual (hasta {lim_cf:.0f} kWh)"
    return cf_alto, f"Cargo fijo mensual (desde {lim_cf + 1:.0f} kWh)"


def desglosar_factura_bts1_rd(kwh: float, cfg_tarifa: dict) -> tuple[float, list[dict]]:
    """Calcula el total en RD$ y el desglose exacto por tramo más el cargo fijo mensual."""
    lim1 = float(cfg_tarifa["limite_t1"])
    lim2 = float(cfg_tarifa["limite_t2"])
    umbral = float(cfg_tarifa["umbral_bts1"])
    t1 = float(cfg_tarifa["tarifa_t1"])
    t2 = float(cfg_tarifa["tarifa_t2"])
    t3 = float(cfg_tarifa["tarifa_t3"])
    t_alta = float(cfg_tarifa["tarifa_alta_rd"])
    etiq = obtener_etiquetas_tramos(cfg_tarifa)

    if kwh <= 0:
        return 0.0, []

    filas: list[dict] = []
    if kwh <= umbral:
        k1 = min(kwh, lim1)
        if k1 > 0:
            filas.append({
                "Tramo": etiq["t1"],
                "kWh aplicados": round(k1, 2),
                "Tarifa (RD$/kWh)": round(t1, 2),
                "Subtotal (RD$)": round(k1 * t1, 2),
            })
        if kwh > lim1:
            k2 = min(kwh - lim1, max(0.0, lim2 - lim1))
            if k2 > 0:
                filas.append({
                    "Tramo": etiq["t2"],
                    "kWh aplicados": round(k2, 2),
                    "Tarifa (RD$/kWh)": round(t2, 2),
                    "Subtotal (RD$)": round(k2 * t2, 2),
                })
        if kwh > lim2:
            k3 = kwh - lim2
            if k3 > 0:
                filas.append({
                    "Tramo": etiq["t3"],
                    "kWh aplicados": round(k3, 2),
                    "Tarifa (RD$/kWh)": round(t3, 2),
                    "Subtotal (RD$)": round(k3 * t3, 2),
                })
    else:
        sub_energia = round(kwh * t_alta, 2)
        filas.append({
            "Tramo": f"{etiq['t4']} (tarifa plana)",
            "kWh aplicados": round(kwh, 2),
            "Tarifa (RD$/kWh)": round(t_alta, 2),
            "Subtotal (RD$)": sub_energia,
        })

    cf_monto, cf_label = calcular_cargo_fijo_mensual(kwh, cfg_tarifa)
    if cf_monto > 0:
        filas.append({
            "Tramo": cf_label,
            "kWh aplicados": 0.0,
            "Tarifa (RD$/kWh)": 0.0,
            "Subtotal (RD$)": round(cf_monto, 2),
        })

    total = round(sum(f["Subtotal (RD$)"] for f in filas), 2)
    return total, filas


def calcular_factura_bts1_rd(kwh: float, cfg_tarifa: dict) -> float:
    """Devuelve el costo total estimado en RD$ según la tabla de tarifas configurada."""
    total, _ = desglosar_factura_bts1_rd(kwh, cfg_tarifa)
    return total


# ==================== ZONA HORARIA RD (UTC-4) Y HEARTBEAT 24/7 ====================
TZ_RD = timezone(timedelta(hours=-4))


def ahora_rd() -> datetime:
    """Devuelve la fecha/hora actual en República Dominicana (America/Santo_Domingo, UTC-4)."""
    return datetime.now(TZ_RD)


def parsear_timestamp_rd(valor) -> datetime | None:
    """Convierte cualquier timestamp ISO/UTC o naive a datetime con zona horaria UTC-4."""
    if valor is None or valor == "":
        return None
    try:
        if isinstance(valor, datetime):
            dt = valor
        else:
            s = str(valor).strip().replace("Z", "+00:00")
            dt = datetime.fromisoformat(s)
        if dt.tzinfo is None:
            return dt.replace(tzinfo=TZ_RD)
        return dt.astimezone(TZ_RD)
    except Exception:
        try:
            ts = pd.to_datetime(valor, utc=True, errors="coerce")
            if pd.isna(ts):
                return None
            return ts.to_pydatetime().astimezone(TZ_RD)
        except Exception:
            return None


def formatear_timestamp_rd(valor) -> str:
    dt = parsear_timestamp_rd(valor)
    if dt is None:
        return str(valor) if valor else "N/D"
    return dt.strftime("%d/%m/%Y %H:%M:%S (RD)")


def calcular_antiguedad_segundos(valor, referencia: datetime | None = None) -> float | None:
    dt = parsear_timestamp_rd(valor)
    if dt is None:
        return None
    ref = referencia if referencia is not None else ahora_rd()
    return max(0.0, (ref - dt).total_seconds())


def formatear_antiguedad(segundos: float | None) -> str:
    if segundos is None:
        return "sin marca de tiempo"
    s = int(round(segundos))
    if s < 60:
        return f"hace {s} s"
    if s < 3600:
        return f"hace {s // 60} min {s % 60} s"
    horas = s // 3600
    mins = (s % 3600) // 60
    return f"hace {horas} h {mins} min"


def calcular_pilotos_led(
    falla_neutro_v: bool,
    falla_volt_v: bool,
    falla_motor_v: bool,
    fuente_v: str,
    kwh_v: float,
    umbral_v: float,
    falla_desb_v: bool,
    temp_alta_v: bool,
    offline_v: bool,
) -> tuple[bool, bool, bool, str]:
    """Replica el estado de los 3 pilotos LED físicos de la puerta (J4: Verde, Ámbar, Rojo)."""
    if offline_v:
        return False, True, True, "SIN_CONEXION"
    if falla_neutro_v:
        return False, True, True, "NEUTRO_FLOTANTE"
    if falla_volt_v:
        return False, False, True, "PROTECCION_VOLTAJE"
    if falla_motor_v:
        return (fuente_v == "EDE"), True, True, "ROTOR_BLOQUEADO"
    if temp_alta_v:
        return (fuente_v == "EDE"), True, True, "ALERTA_TEMPERATURA"
    if fuente_v != "EDE":
        return False, True, False, "MODO_INVERSOR"
    if kwh_v >= umbral_v:
        return True, True, False, "CORTE_UMBRAL_BTS1"
    if falla_desb_v or kwh_v >= umbral_v * 0.88:
        return True, True, False, ("DESBALANCE_FASES" if falla_desb_v else "ALERTA_UMBRAL_BTS1")
    return True, False, False, "NORMAL_EDE"


def leer_datos_supabase(
    cliente: Client, device_id: str, horas_ventana: int = 6
) -> tuple[dict | None, list[dict], list[dict], dict | None, dict | None, str | None]:
    """Consulta última telemetría, histórico por ventana temporal, eventos, relés y configuración del dispositivo."""
    try:
        res_last = (
            cliente.table("telemetria")
            .select("*")
            .eq("device_id", device_id)
            .order("timestamp", desc=True)
            .limit(1)
            .execute()
        )
        ultima = res_last.data[0] if res_last.data else None

        desde_utc = (datetime.now(timezone.utc) - timedelta(hours=max(1, int(horas_ventana)))).isoformat()
        res_tel = (
            cliente.table("telemetria")
            .select("timestamp,v_l1,v_l2,i_l1,i_l2,i_neutro_est,potencia_kw,temp_gabinete_c,fuente_energia")
            .eq("device_id", device_id)
            .gte("timestamp", desde_utc)
            .order("timestamp", desc=False)
            .limit(1500)
            .execute()
        )
        historico = res_tel.data or []
        if not historico and ultima is not None:
            historico = [ultima]

        res_evt = (
            cliente.table("eventos_control")
            .select("*")
            .eq("device_id", device_id)
            .order("timestamp", desc=True)
            .limit(20)
            .execute()
        )
        res_cfg = (
            cliente.table("configuracion_reles")
            .select("*")
            .eq("device_id", device_id)
            .limit(1)
            .execute()
        )
        res_dev = (
            cliente.table("dispositivos")
            .select("*")
            .eq("device_id", device_id)
            .limit(1)
            .execute()
        )
        eventos = res_evt.data or []
        config = res_cfg.data[0] if res_cfg.data else None
        dispositivo = res_dev.data[0] if res_dev.data else None
        return ultima, historico, eventos, config, dispositivo, None
    except Exception as exc:
        return None, [], [], None, None, str(exc)


def guardar_config_dispositivo_supabase(cliente: Client, device_id: str, payload: dict) -> tuple[bool, str | None]:
    """Persiste la configuración de tarifas, umbral y contactores en la tabla dispositivos de Supabase."""
    try:
        datos = dict(payload)
        datos["device_id"] = device_id
        datos["actualizado_en"] = datetime.now(timezone.utc).isoformat()
        cliente.table("dispositivos").upsert(datos, on_conflict="device_id").execute()
        return True, None
    except Exception as exc:
        return False, str(exc)


def aplicar_config_nube_a_sesion(dispositivo: dict | None) -> None:
    """Sincroniza en st.session_state la configuración persistida en la tabla dispositivos."""
    if not dispositivo:
        return
    mapeo_float = {
        "limite_t1": "limite_t1",
        "tarifa_t1": "tarifa_t1",
        "limite_t2": "limite_t2",
        "tarifa_t2": "tarifa_t2",
        "umbral_kwh": "umbral_bts1",
        "tarifa_t3": "tarifa_t3",
        "tarifa_alta_rd": "tarifa_alta_rd",
        "limite_cf_bajo": "limite_cf_bajo",
        "cargo_fijo_bajo": "cargo_fijo_bajo",
        "cargo_fijo_alto": "cargo_fijo_alto",
        "temp_alerta_c": "temp_alerta_c",
    }
    for col_db, key_ss in mapeo_float.items():
        if dispositivo.get(col_db) is not None:
            try:
                st.session_state[key_ss] = float(dispositivo[col_db])
            except Exception:
                pass
    if dispositivo.get("dia_corte_ciclo") is not None:
        try:
            st.session_state["dia_corte_ciclo"] = int(dispositivo["dia_corte_ciclo"])
        except Exception:
            pass
    for col_txt in ("distribuidora_activa", "nombre_k1", "nombre_k2", "nombre_k3", "nombre_k4"):
        if dispositivo.get(col_txt):
            st.session_state[col_txt] = str(dispositivo[col_txt])


def enviar_comando_supabase(cliente: Client, device_id: str, payload: dict) -> bool:
    try:
        datos = dict(payload)
        datos["actualizado_en"] = datetime.now(timezone.utc).isoformat()
        cliente.table("configuracion_reles").update(datos).eq("device_id", device_id).execute()
        return True
    except Exception as exc:
        st.error(f"Error enviando comando a Supabase: {exc}")
        return False


# ==================== HISTORIAL DIARIO Y HÁBITOS DE CONSUMO ====================
MESES_ES = {
    1: "Enero", 2: "Febrero", 3: "Marzo", 4: "Abril",
    5: "Mayo", 6: "Junio", 7: "Julio", 8: "Agosto",
    9: "Septiembre", 10: "Octubre", 11: "Noviembre", 12: "Diciembre",
}
DIAS_CORTO_ES = {0: "lun.", 1: "mar.", 2: "mié.", 3: "jue.", 4: "vie.", 5: "sáb.", 6: "dom."}
DIAS_LARGO_ES = {
    0: "Lunes", 1: "Martes", 2: "Miércoles", 3: "Jueves",
    4: "Viernes", 5: "Sábado", 6: "Domingo",
}

CATEGORIAS_HISTORIAL = {
    "cambio_medidor": {"label": "Cambio Medidor",      "color": "#FACC15", "border": "#B45309"},
    "diario":         {"label": "Consumo Diario",      "color": "#5674B1", "border": "#263D6E"},
    "fin_de_semana":  {"label": "Fin de Semana",       "color": "#04236C", "border": "#021238"},
    "ultima_factura": {"label": "Última Factura",      "color": "#FB8497", "border": "#BE3455"},
    "prorrateado":    {"label": "Consumo Prorrateado", "color": "#6CE0B3", "border": "#1F8A64"},
}

# Serie diaria de ejemplo (31 días: 05 Noviembre 2026 al 05 Diciembre 2026)
# Formato: (fecha_iso, kwh_ede, tipo, kwh_inversor, minutos_inversor)
HISTORIAL_DIARIO_DEMO = [
    ("2026-11-05", 25.0, "diario",         0.4,  25.0),
    ("2026-11-06", 22.0, "diario",         0.0,   0.0),
    ("2026-11-07", 10.0, "fin_de_semana",  0.0,   0.0),
    ("2026-11-08", 6.0,  "fin_de_semana",  1.2,  95.0),
    ("2026-11-09", 24.0, "diario",         0.0,   0.0),
    ("2026-11-10", 26.0, "ultima_factura", 0.0,   0.0),
    ("2026-11-11", 22.0, "diario",         0.8,  55.0),
    ("2026-11-12", 25.0, "diario",         0.0,   0.0),
    ("2026-11-13", 23.0, "diario",         0.0,   0.0),
    ("2026-11-14", 22.0, "fin_de_semana",  0.5,  40.0),
    ("2026-11-15", 23.0, "fin_de_semana",  0.0,   0.0),
    ("2026-11-16", 28.0, "diario",         0.0,   0.0),
    ("2026-11-17", 22.0, "prorrateado",    0.0,   0.0),
    ("2026-11-18", 22.0, "prorrateado",    1.5, 110.0),
    ("2026-11-19", 25.0, "diario",         0.0,   0.0),
    ("2026-11-20", 19.0, "diario",         0.0,   0.0),
    ("2026-11-21", 16.0, "fin_de_semana",  0.0,   0.0),
    ("2026-11-22", 19.0, "fin_de_semana",  0.9,  65.0),
    ("2026-11-23", 18.0, "diario",         0.0,   0.0),
    ("2026-11-24", 19.0, "diario",         0.0,   0.0),
    ("2026-11-25", 15.0, "diario",         2.1, 145.0),
    ("2026-11-26", 21.0, "diario",         0.0,   0.0),
    ("2026-11-27", 18.0, "diario",         0.0,   0.0),
    ("2026-11-28", 12.0, "fin_de_semana",  0.6,  45.0),
    ("2026-11-29", 17.0, "fin_de_semana",  0.0,   0.0),
    ("2026-11-30", 17.0, "diario",         0.0,   0.0),
    ("2026-12-01", 23.0, "diario",         0.0,   0.0),
    ("2026-12-02", 18.0, "diario",         1.1,  80.0),
    ("2026-12-03", 22.0, "diario",         0.0,   0.0),
    ("2026-12-04", 20.0, "diario",         0.0,   0.0),
    ("2026-12-05", 14.0, "fin_de_semana",  0.0,   0.0),
]


def _construir_df_diario(registros: list[tuple]) -> pd.DataFrame:
    """Convierte registros diarios en DataFrame enriquecido con etiquetas en español y métricas de inversor."""
    filas = []
    for reg in registros:
        fecha_iso = str(reg[0])
        kwh = float(reg[1])
        tipo = str(reg[2])
        kwh_inv_d = float(reg[3]) if len(reg) > 3 and reg[3] is not None else 0.0
        min_inv_d = float(reg[4]) if len(reg) > 4 and reg[4] is not None else 0.0
        dt = datetime.strptime(fecha_iso[:10], "%Y-%m-%d")
        wd = dt.weekday()
        etiqueta = f"{DIAS_CORTO_ES[wd]} {dt.day:02d}"
        meta = CATEGORIAS_HISTORIAL.get(tipo, CATEGORIAS_HISTORIAL["diario"])
        filas.append({
            "fecha": dt,
            "fecha_iso": fecha_iso[:10],
            "etiqueta": etiqueta,
            "dia_nombre": DIAS_LARGO_ES[wd],
            "es_fin_de_semana": wd >= 5,
            "kwh": kwh,
            "kwh_inversor": round(kwh_inv_d, 2),
            "minutos_inversor": round(min_inv_d, 1),
            "horas_inversor": round(min_inv_d / 60.0, 2),
            "tipo": tipo,
            "tipo_label": meta["label"],
            "color": meta["color"],
            "border_color": meta.get("border", "#1E293B"),
        })
    return pd.DataFrame(filas)


def _formatear_fecha_es(dt: datetime) -> str:
    return f"{dt.day:02d} {MESES_ES[dt.month]} {dt.year}"


def leer_historial_diario_supabase(
    cliente: Client, device_id: str
) -> tuple[pd.DataFrame | None, float | None, str]:
    """Lee primero la tabla agregada consumo_diario (UTC-4, 31 filas); si no existe, agrupa telemetria en UTC-4."""
    # 1. Ruta óptima 24/7: tabla agregada public.consumo_diario
    try:
        res_cd = (
            cliente.table("consumo_diario")
            .select("fecha,kwh_ede,kwh_inversor,minutos_inversor,ultima_lectura_kwh,tipo_dia")
            .eq("device_id", device_id)
            .order("fecha", desc=True)
            .limit(31)
            .execute()
        )
        rows_cd = res_cd.data or []
        if rows_cd:
            rows_cd = list(reversed(rows_cd))
            registros = []
            for r in rows_cd:
                fecha_str = str(r["fecha"])[:10]
                dt_d = datetime.strptime(fecha_str, "%Y-%m-%d")
                tipo_d = str(r.get("tipo_dia") or ("fin_de_semana" if dt_d.weekday() >= 5 else "diario"))
                registros.append((
                    fecha_str,
                    round(float(r.get("kwh_ede") or 0.0), 2),
                    tipo_d,
                    round(float(r.get("kwh_inversor") or 0.0), 2),
                    round(float(r.get("minutos_inversor") or 0.0), 1),
                ))
            ultima_lect = float(rows_cd[-1].get("ultima_lectura_kwh") or 0.0)
            return _construir_df_diario(registros), ultima_lect, "consumo_diario"
    except Exception:
        pass

    # 2. Respaldo: agrupar telemetria en hora local RD (America/Santo_Domingo, UTC-4)
    try:
        res = (
            cliente.table("telemetria")
            .select("timestamp,kwh_ciclo_ede,kwh_ciclo_inversor,fuente_energia")
            .eq("device_id", device_id)
            .order("timestamp", desc=True)
            .limit(2000)
            .execute()
        )
        rows = res.data or []
        if not rows:
            return None, None, "demo"
        df_raw = pd.DataFrame(rows)
        df_raw["dt_utc"] = pd.to_datetime(df_raw["timestamp"], utc=True, errors="coerce")
        df_raw = df_raw.dropna(subset=["dt_utc"]).sort_values("dt_utc")
        if df_raw.empty:
            return None, None, "demo"
        # Convertir a hora local de República Dominicana (UTC-4)
        df_raw["dt_rd"] = df_raw["dt_utc"] - pd.Timedelta(hours=4)
        df_raw["fecha_iso"] = df_raw["dt_rd"].dt.strftime("%Y-%m-%d")
        df_raw["kwh_ciclo_ede"] = pd.to_numeric(df_raw["kwh_ciclo_ede"], errors="coerce").fillna(0.0)
        df_raw["kwh_ciclo_inversor"] = pd.to_numeric(df_raw.get("kwh_ciclo_inversor", 0.0), errors="coerce").fillna(0.0)

        df_raw["delta_kwh"] = df_raw["kwh_ciclo_ede"].diff().fillna(0.0).clip(lower=0.0)
        df_raw["delta_inv"] = df_raw["kwh_ciclo_inversor"].diff().fillna(0.0).clip(lower=0.0)
        dt_min = (df_raw["dt_utc"].diff().dt.total_seconds().fillna(0.0) / 60.0).clip(lower=0.0, upper=5.0)
        df_raw["min_inv"] = dt_min.where(df_raw["fuente_energia"].astype(str) == "INVERSOR", 0.0)

        agrupado = (
            df_raw.groupby("fecha_iso", as_index=False)[["delta_kwh", "delta_inv", "min_inv"]]
            .sum()
            .tail(31)
        )
        if len(agrupado) < 1 or (agrupado["delta_kwh"].sum() <= 0 and agrupado["delta_inv"].sum() <= 0):
            return None, None, "demo"

        registros = []
        for _, row in agrupado.iterrows():
            dt_d = datetime.strptime(str(row["fecha_iso"]), "%Y-%m-%d")
            tipo_d = "fin_de_semana" if dt_d.weekday() >= 5 else "diario"
            registros.append((
                str(row["fecha_iso"]),
                round(float(row["delta_kwh"]), 2),
                tipo_d,
                round(float(row["delta_inv"]), 2),
                round(float(row["min_inv"]), 1),
            ))
        ultima_lectura = float(df_raw["kwh_ciclo_ede"].iloc[-1])
        return _construir_df_diario(registros), ultima_lectura, "telemetria"
    except Exception:
        return None, None, "demo"


def calcular_metricas_habitos(df_diario: pd.DataFrame) -> dict:
    """Calcula las 4 métricas de Hábitos de Consumo a partir del histórico diario."""
    if df_diario.empty:
        return {
            "max_kwh": 0.0, "max_label": "—", "max_fecha": "—",
            "prom_lv": 0.0, "prom_sd": 0.0, "prom_general": 0.0,
            "total_kwh": 0.0, "total_kwh_inversor": 0.0, "total_horas_inversor": 0.0, "n_dias": 0, "n_lv": 0, "n_sd": 0,
        }
    idx_max = df_diario["kwh"].idxmax()
    fila_max = df_diario.loc[idx_max]
    df_lv = df_diario[~df_diario["es_fin_de_semana"]]
    df_sd = df_diario[df_diario["es_fin_de_semana"]]
    return {
        "max_kwh": float(fila_max["kwh"]),
        "max_label": str(fila_max["etiqueta"]),
        "max_fecha": _formatear_fecha_es(fila_max["fecha"].to_pydatetime() if hasattr(fila_max["fecha"], "to_pydatetime") else fila_max["fecha"]),
        "prom_lv": float(df_lv["kwh"].mean()) if not df_lv.empty else 0.0,
        "prom_sd": float(df_sd["kwh"].mean()) if not df_sd.empty else 0.0,
        "prom_general": float(df_diario["kwh"].mean()),
        "total_kwh": float(df_diario["kwh"].sum()),
        "total_kwh_inversor": float(df_diario["kwh_inversor"].sum()) if "kwh_inversor" in df_diario.columns else 0.0,
        "total_horas_inversor": float(df_diario["minutos_inversor"].sum() / 60.0) if "minutos_inversor" in df_diario.columns else 0.0,
        "n_dias": int(len(df_diario)),
        "n_lv": int(len(df_lv)),
        "n_sd": int(len(df_sd)),
    }


# ==================== CONSUMO ESTIMADO POR CIRCUITO (DÍA / SEMANA / MES) ====================
COLORES_CIRCUITOS = {
    "K1":   {"fill": "#2563EB", "border": "#1E3A8A"},
    "K2":   {"fill": "#0EA5E9", "border": "#0369A1"},
    "K3":   {"fill": "#F59E0B", "border": "#B45309"},
    "BASE": {"fill": "#6CE0B3", "border": "#1F8A64"},
}


def calcular_consumo_por_circuito(
    df_diario: pd.DataFrame,
    periodo: str,
    nombres_circuitos: dict,
    potencias_kw: dict,
    estados_actuales: dict,
) -> tuple[pd.DataFrame, pd.DataFrame, str]:
    """
    Calcula el consumo estimado (kWh) por circuito para el período seleccionado ('dia', 'semana' o 'mes'),
    reconciliado con el total real medido por CT1/CT2 (kwh_ede).
    Devuelve: (df_resumen_circuitos, df_detalle_diario_circuitos, etiqueta_periodo).
    """
    if df_diario is None or df_diario.empty:
        return pd.DataFrame(), pd.DataFrame(), "Sin datos"

    df_ord = df_diario.sort_values("fecha").copy()
    if periodo == "dia":
        df_sub = df_ord.tail(1).copy()
        f_txt = _formatear_fecha_es(df_sub["fecha"].iloc[0].to_pydatetime())
        eti_periodo = f"Día ({df_sub['dia_nombre'].iloc[0]} · {f_txt})"
    elif periodo == "semana":
        df_sub = df_ord.tail(7).copy()
        f_ini = _formatear_fecha_es(df_sub["fecha"].iloc[0].to_pydatetime())
        f_fin = _formatear_fecha_es(df_sub["fecha"].iloc[-1].to_pydatetime())
        eti_periodo = f"Última Semana ({len(df_sub)} días · {f_ini} al {f_fin})"
    else:
        df_sub = df_ord.tail(31).copy()
        f_ini = _formatear_fecha_es(df_sub["fecha"].iloc[0].to_pydatetime())
        f_fin = _formatear_fecha_es(df_sub["fecha"].iloc[-1].to_pydatetime())
        eti_periodo = f"Mes Completo ({len(df_sub)} días · {f_ini} al {f_fin})"

    # Factores típicos de uso diario (h/día) ponderados por la potencia nominal (kW)
    p_k1 = max(0.0, float(potencias_kw.get("K1", 2.5)))
    p_k2 = max(0.0, float(potencias_kw.get("K2", 1.5)))
    p_k3 = max(0.0, float(potencias_kw.get("K3", 1.5)))
    p_base = max(0.1, float(potencias_kw.get("BASE", 1.2)))

    filas_diarias = []
    n_rows = len(df_sub)
    for pos, (_, r) in enumerate(df_sub.iterrows()):
        kwh_dia = max(0.0, float(r["kwh"]))
        es_fin = bool(r["es_fin_de_semana"])
        es_ultimo = (pos == n_rows - 1)

        # Variación realista entre días laborables y fines de semana
        f_k1 = 2.0 if es_fin else 2.5
        f_k2 = 3.8 if es_fin else 2.8
        f_k3 = 1.6 if es_fin else 2.0
        f_base = 5.5 if es_fin else 5.0

        # En el día en curso (o vista Día), reflejar inmediatamente los circuitos encendidos/apagados
        if es_ultimo and periodo == "dia":
            if not estados_actuales.get("K4", True):
                w1, w2, w3, wb = 0.0, 0.0, 0.0, 0.0
            else:
                w1 = (p_k1 * f_k1) if estados_actuales.get("K1", True) else 0.0
                w2 = (p_k2 * f_k2) if estados_actuales.get("K2", True) else 0.0
                w3 = (p_k3 * f_k3) if estados_actuales.get("K3", True) else 0.0
                wb = p_base * f_base
        else:
            w1 = p_k1 * f_k1
            w2 = p_k2 * f_k2
            w3 = p_k3 * f_k3
            wb = p_base * f_base

        w_tot = w1 + w2 + w3 + wb
        if w_tot > 0 and kwh_dia > 0:
            k1_d = kwh_dia * (w1 / w_tot)
            k2_d = kwh_dia * (w2 / w_tot)
            k3_d = kwh_dia * (w3 / w_tot)
            kb_d = kwh_dia * (wb / w_tot)
        else:
            k1_d = k2_d = k3_d = kb_d = 0.0

        filas_diarias.append({
            "fecha_iso": str(r["fecha_iso"]),
            "etiqueta": str(r["etiqueta"]),
            "dia_nombre": str(r["dia_nombre"]),
            "K1": round(k1_d, 2),
            "K2": round(k2_d, 2),
            "K3": round(k3_d, 2),
            "BASE": round(kb_d, 2),
            "Total": round(k1_d + k2_d + k3_d + kb_d, 2),
        })

    df_det = pd.DataFrame(filas_diarias)
    total_periodo = float(df_det["Total"].sum()) if not df_det.empty else 0.0
    denom = total_periodo if total_periodo > 0 else 1.0

    canales_meta = [
        ("K1",   nombres_circuitos.get("K1", "Relé K1"),                   p_k1,   bool(estados_actuales.get("K1", True))),
        ("K2",   nombres_circuitos.get("K2", "Relé K2"),                   p_k2,   bool(estados_actuales.get("K2", True))),
        ("K3",   nombres_circuitos.get("K3", "Relé K3"),                   p_k3,   bool(estados_actuales.get("K3", True))),
        ("BASE", f"Cargas Base ({nombres_circuitos.get('K4', 'K4 General')})", p_base, bool(estados_actuales.get("K4", True))),
    ]

    filas_res = []
    for clave, nombre_c, p_nom, est_on in canales_meta:
        val_kwh = round(float(df_det[clave].sum()), 2) if not df_det.empty else 0.0
        pct = round((val_kwh / denom) * 100.0, 1) if total_periodo > 0 else 0.0
        filas_res.append({
            "clave": clave,
            "Circuito": nombre_c,
            "Estado": "Encendido" if est_on else "Apagado",
            "Pot. Nominal (kW)": p_nom,
            "Energía (kWh)": val_kwh,
            "% del Total": pct,
            "color": COLORES_CIRCUITOS[clave]["fill"],
            "border_color": COLORES_CIRCUITOS[clave]["border"],
        })

    return pd.DataFrame(filas_res), df_det, eti_periodo


def _wedge_rounded_path(
    cx: float, cy: float, r_in: float, r_out: float,
    a_start_deg: float, a_end_deg: float, corner_r: float = 9.0,
) -> str:
    """Genera un sector anular SVG con esquinas redondeadas."""
    a0 = math.radians(a_start_deg)
    a1 = math.radians(a_end_deg)
    cr_out = min(corner_r, (r_out - r_in) * 0.30, r_out * abs(a1 - a0) * 0.22)
    cr_in = min(corner_r * 0.65, (r_out - r_in) * 0.25, r_in * abs(a1 - a0) * 0.25)
    da_out = cr_out / r_out
    da_in = cr_in / r_in

    def _pt(r: float, a: float) -> tuple[float, float]:
        return cx + r * math.cos(a), cy + r * math.sin(a)

    p_in_s_rad = _pt(r_in + cr_in, a0)
    p_in_s_arc = _pt(r_in, a0 + da_in)
    p_in_e_arc = _pt(r_in, a1 - da_in)
    p_in_e_rad = _pt(r_in + cr_in, a1)
    p_out_e_rad = _pt(r_out - cr_out, a1)
    p_out_e_arc = _pt(r_out, a1 - da_out)
    p_out_s_arc = _pt(r_out, a0 + da_out)
    p_out_s_rad = _pt(r_out - cr_out, a0)
    c_in_s, c_in_e = _pt(r_in, a0), _pt(r_in, a1)
    c_out_e, c_out_s = _pt(r_out, a1), _pt(r_out, a0)
    large_out = 1 if (a1 - da_out) - (a0 + da_out) > math.pi else 0
    large_in = 1 if (a1 - da_in) - (a0 + da_in) > math.pi else 0

    return (
        f"M {p_in_s_rad[0]:.2f} {p_in_s_rad[1]:.2f} "
        f"L {p_out_s_rad[0]:.2f} {p_out_s_rad[1]:.2f} "
        f"Q {c_out_s[0]:.2f} {c_out_s[1]:.2f} {p_out_s_arc[0]:.2f} {p_out_s_arc[1]:.2f} "
        f"A {r_out:.2f} {r_out:.2f} 0 {large_out} 1 {p_out_e_arc[0]:.2f} {p_out_e_arc[1]:.2f} "
        f"Q {c_out_e[0]:.2f} {c_out_e[1]:.2f} {p_out_e_rad[0]:.2f} {p_out_e_rad[1]:.2f} "
        f"L {p_in_e_rad[0]:.2f} {p_in_e_rad[1]:.2f} "
        f"Q {c_in_e[0]:.2f} {c_in_e[1]:.2f} {p_in_e_arc[0]:.2f} {p_in_e_arc[1]:.2f} "
        f"A {r_in:.2f} {r_in:.2f} 0 {large_in} 0 {p_in_s_arc[0]:.2f} {p_in_s_arc[1]:.2f} "
        f"Q {c_in_s[0]:.2f} {c_in_s[1]:.2f} {p_in_s_rad[0]:.2f} {p_in_s_rad[1]:.2f} Z"
    )


def generar_svg_habitos_consumo(val_max: float, val_lv: float, val_sd: float, val_gen: float) -> str:
    """Construye el gráfico circular segmentado de Hábitos de Consumo en SVG limpio (una línea)."""
    cx, cy = 155.0, 155.0
    r_in = 26.0
    r_min_out = 94.0
    r_max_out = 136.0
    vals = [max(0.0, float(v)) for v in (val_max, val_lv, val_sd, val_gen)]
    v_top = max(vals)
    v_bot = min(vals)
    span = v_top - v_bot

    def _calc_r(v: float) -> float:
        if span < 0.01:
            return (r_min_out + r_max_out) * 0.58
        norm = (max(0.0, float(v)) - v_bot) / span
        return r_min_out + (norm ** 0.85) * (r_max_out - r_min_out)

    # Orden horario fiel a la imagen: [Máximo, Lun-Vie, Sáb-Dom, General]
    specs = [
        (val_max, "#6CE0B3", 118.0),
        (val_lv,  "#FB8497", 92.0),
        (val_sd,  "#6A70BC", 68.0),
        (val_gen, "#2C4B93", 82.0),
    ]
    cur_ang = -86.0
    gap = 6.0
    paths: list[str] = []
    texts: list[str] = []
    for val, color, span_deg in specs:
        a0 = cur_ang + gap / 2.0
        a1 = cur_ang + span_deg - gap / 2.0
        r_out = _calc_r(val)
        d = _wedge_rounded_path(cx, cy, r_in, r_out, a0, a1, corner_r=9.0)
        paths.append(f'<path d="{d}" fill="{color}"/>')
        mid_a = math.radians((a0 + a1) / 2.0)
        r_txt = r_in + (r_out - r_in) * 0.58
        tx = cx + r_txt * math.cos(mid_a)
        ty = cy + r_txt * math.sin(mid_a) + 4.0
        txt_val = f"{round(val):.0f} kWh"
        fs = "10.5" if len(txt_val) >= 7 else ("11.2" if span_deg < 75 else "13")
        texts.append(
            f'<text x="{tx:.1f}" y="{ty:.1f}" text-anchor="middle" '
            f'font-size="{fs}" font-weight="700" fill="#FFFFFF" '
            f'font-family="Inter, system-ui, sans-serif">{txt_val}</text>'
        )
        cur_ang += span_deg

    return (
        '<div style="display:flex; justify-content:center; width:100%; padding:4px 0;">'
        '<svg viewBox="0 0 310 310" width="310" height="310" style="width:100%; max-width:305px; height:auto;" xmlns="http://www.w3.org/2000/svg">'
        + "".join(paths)
        + f'<circle cx="{cx}" cy="{cy}" r="{r_in - 1:.1f}" fill="#FFFFFF"/>'
        + "".join(texts)
        + "</svg>"
        "</div>"
    )


# ==================== EXPORTACIÓN DE REPORTES (EXCEL .XLSX Y PDF) ====================
def generar_excel_historial(
    df_export: pd.DataFrame,
    metricas: dict,
    cfg_tarifa: dict,
    device_id: str,
    fecha_ini_txt: str,
    fecha_fin_txt: str,
    filas_cat: list[dict],
    filtro_activo: str = "Todos los días",
) -> tuple[bytes | None, str | None]:
    """Genera un libro Excel (.xlsx) profesional con dos hojas: Resumen y Hábitos + Historial Diario."""
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
        from openpyxl.utils import get_column_letter
    except ImportError:
        return None, "Falta la librería `openpyxl`. Instálala con: `pip install openpyxl`"

    wb = Workbook()

    # Paleta sobria corporativa
    fill_navy   = PatternFill("solid", fgColor="0F172A")
    fill_hdr    = PatternFill("solid", fgColor="1E3A8A")
    fill_subhdr = PatternFill("solid", fgColor="EFF6FF")
    fill_zebra  = PatternFill("solid", fgColor="F8FAFC")
    fill_total  = PatternFill("solid", fgColor="E2E8F0")

    font_title  = Font(name="Calibri", size=14, bold=True, color="FFFFFF")
    font_sub    = Font(name="Calibri", size=10, italic=True, color="CBD5E1")
    font_sec    = Font(name="Calibri", size=11, bold=True, color="1E3A8A")
    font_hdr    = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
    font_bold   = Font(name="Calibri", size=10, bold=True, color="0F172A")
    font_reg    = Font(name="Calibri", size=10, color="1E293B")

    thin_side   = Side(style="thin", color="CBD5E1")
    med_navy    = Side(style="medium", color="1E3A8A")
    border_cell = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)
    border_tot  = Border(left=thin_side, right=thin_side, top=med_navy, bottom=med_navy)

    # ---------- HOJA 1: RESUMEN Y HÁBITOS ----------
    ws1 = wb.active
    ws1.title = "Resumen y Hábitos"
    ws1.views.sheetView[0].showGridLines = True

    ws1.merge_cells("A1:D1")
    ws1["A1"] = "GUARDIÁN ENERGÉTICO RD v2.0 — REPORTE DE CONSUMO Y HÁBITOS"
    ws1["A1"].font = font_title
    ws1["A1"].fill = fill_navy
    ws1["A1"].alignment = Alignment(horizontal="center", vertical="center")
    ws1.row_dimensions[1].height = 30

    ws1.merge_cells("A2:D2")
    ws1["A2"] = (
        f"Dispositivo: {device_id}  |  Período: {fecha_ini_txt} al {fecha_fin_txt}  |  "
        f"Filtro: {filtro_activo}  |  Generado: {ahora_rd().strftime('%d/%m/%Y %H:%M (RD)')}"
    )
    ws1["A2"].font = font_sub
    ws1["A2"].fill = fill_navy
    ws1["A2"].alignment = Alignment(horizontal="center", vertical="center")
    ws1.row_dimensions[2].height = 20

    # Sección A: Indicadores y Hábitos de Consumo
    ws1.merge_cells("A4:D4")
    ws1["A4"] = "INDICADORES DEL PERÍODO Y HÁBITOS DE CONSUMO"
    ws1["A4"].font = font_sec
    ws1["A4"].fill = fill_subhdr
    ws1["A4"].alignment = Alignment(horizontal="left", vertical="center")
    ws1.row_dimensions[4].height = 22

    headers_res = ["Indicador", "Valor", "Unidad / Referencia", "Detalle"]
    for col_idx, h_txt in enumerate(headers_res, 1):
        c = ws1.cell(row=5, column=col_idx, value=h_txt)
        c.font = font_hdr
        c.fill = fill_hdr
        c.alignment = Alignment(horizontal="center", vertical="center")
        c.border = border_cell
    ws1.row_dimensions[5].height = 22

    costo_est = calcular_factura_bts1_rd(metricas["total_kwh"], cfg_tarifa)
    proy_30 = metricas["prom_general"] * 30.0
    umbral_b = float(cfg_tarifa["umbral_bts1"])

    kpis_filas = [
        ("Consumo Total EDE", round(metricas["total_kwh"], 2), "kWh", f"{metricas['n_dias']} días analizados"),
        ("Factura Estimada del Período", round(costo_est, 2), "RD$", f"Distribuidora: {cfg_tarifa['distribuidora_activa']}"),
        ("Máximo Consumo Diario (Pico)", round(metricas["max_kwh"], 2), "kWh", metricas["max_fecha"]),
        ("Promedio Lunes a Viernes", round(metricas["prom_lv"], 2), "kWh/día", f"{metricas['n_lv']} días laborables"),
        ("Promedio Sábados y Domingos", round(metricas["prom_sd"], 2), "kWh/día", f"{metricas['n_sd']} días fin de semana"),
        ("Promedio Diario General", round(metricas["prom_general"], 2), "kWh/día", "Media diaria del período"),
        ("Proyección a 30 días", round(proy_30, 1), "kWh", f"Límite BTS-1: {umbral_b:.0f} kWh"),
        ("Energía en Inversor", round(metricas["total_kwh_inversor"], 2), "kWh", f"{metricas['total_horas_inversor']:.2f} horas acumuladas"),
    ]
    for i_k, (ind, val, uni, det) in enumerate(kpis_filas, start=6):
        r_fill = fill_zebra if i_k % 2 == 1 else PatternFill(fill_type=None)
        c1 = ws1.cell(row=i_k, column=1, value=ind)
        c2 = ws1.cell(row=i_k, column=2, value=val)
        c3 = ws1.cell(row=i_k, column=3, value=uni)
        c4 = ws1.cell(row=i_k, column=4, value=det)
        for c in (c1, c2, c3, c4):
            c.font = font_bold if c.column in (1, 2) else font_reg
            if r_fill.fill_type:
                c.fill = r_fill
            c.border = border_cell
        c1.alignment = Alignment(horizontal="left", vertical="center")
        c2.alignment = Alignment(horizontal="right", vertical="center")
        c2.number_format = '#,##0.00'
        c3.alignment = Alignment(horizontal="center", vertical="center")
        c4.alignment = Alignment(horizontal="left", vertical="center")
        ws1.row_dimensions[i_k].height = 20

    # Sección B: Desglose por Categoría
    row_cat_title = 6 + len(kpis_filas) + 1
    ws1.merge_cells(start_row=row_cat_title, start_column=1, end_row=row_cat_title, end_column=4)
    ws1.cell(row=row_cat_title, column=1, value="DESGLOSE POR CATEGORÍA").font = font_sec
    ws1.cell(row=row_cat_title, column=1).fill = fill_subhdr
    ws1.row_dimensions[row_cat_title].height = 22

    row_cat_hdr = row_cat_title + 1
    for col_idx, h_txt in enumerate(["Categoría", "Días", "Total (kWh)", "% del Total"], 1):
        c = ws1.cell(row=row_cat_hdr, column=col_idx, value=h_txt)
        c.font = font_hdr
        c.fill = fill_hdr
        c.alignment = Alignment(horizontal="center", vertical="center")
        c.border = border_cell
    ws1.row_dimensions[row_cat_hdr].height = 22

    for idx_c, f_cat in enumerate(filas_cat, start=row_cat_hdr + 1):
        c1 = ws1.cell(row=idx_c, column=1, value=f_cat["Categoría"])
        c2 = ws1.cell(row=idx_c, column=2, value=int(f_cat["Días"]))
        c3 = ws1.cell(row=idx_c, column=3, value=float(f_cat["Total (kWh)"]))
        c4 = ws1.cell(row=idx_c, column=4, value=f_cat["% del Total"])
        for c in (c1, c2, c3, c4):
            c.font = font_reg
            c.border = border_cell
            if idx_c % 2 == 1:
                c.fill = fill_zebra
        c1.alignment = Alignment(horizontal="left", vertical="center")
        c2.alignment = Alignment(horizontal="center", vertical="center")
        c3.alignment = Alignment(horizontal="right", vertical="center")
        c3.number_format = "#,##0.00"
        c4.alignment = Alignment(horizontal="right", vertical="center")
        ws1.row_dimensions[idx_c].height = 19

    for col_i, w_val in [(1, 34), (2, 18), (3, 20), (4, 34)]:
        ws1.column_dimensions[get_column_letter(col_i)].width = w_val

    # ---------- HOJA 2: HISTORIAL DIARIO ----------
    ws2 = wb.create_sheet(title="Historial Diario")
    ws2.views.sheetView[0].showGridLines = True

    n_cols = len(df_export.columns)
    ws2.merge_cells(start_row=1, start_column=1, end_row=1, end_column=n_cols)
    ws2["A1"] = f"HISTÓRICO DE CONSUMO DIARIO ({fecha_ini_txt} al {fecha_fin_txt})"
    ws2["A1"].font = font_title
    ws2["A1"].fill = fill_navy
    ws2["A1"].alignment = Alignment(horizontal="center", vertical="center")
    ws2.row_dimensions[1].height = 28

    for col_idx, col_name in enumerate(df_export.columns, 1):
        c = ws2.cell(row=2, column=col_idx, value=str(col_name))
        c.font = font_hdr
        c.fill = fill_hdr
        c.alignment = Alignment(horizontal="center", vertical="center")
        c.border = border_cell
    ws2.row_dimensions[2].height = 22

    first_data_row = 3
    for r_offset, (_, row_d) in enumerate(df_export.iterrows()):
        r_num = first_data_row + r_offset
        for col_idx, col_name in enumerate(df_export.columns, 1):
            val = row_d[col_name]
            c = ws2.cell(row=r_num, column=col_idx, value=val)
            c.font = font_reg
            c.border = border_cell
            if r_num % 2 == 1:
                c.fill = fill_zebra
            if col_name in ("EDE (kWh)", "Inversor (kWh)", "Inversor (h)"):
                c.alignment = Alignment(horizontal="right", vertical="center")
                c.number_format = "#,##0.00"
            elif col_name in ("Fecha", "Etiqueta"):
                c.alignment = Alignment(horizontal="center", vertical="center")
            else:
                c.alignment = Alignment(horizontal="left", vertical="center")
        ws2.row_dimensions[r_num].height = 19

    last_data_row = first_data_row + len(df_export) - 1
    if len(df_export) > 0:
        row_tot = last_data_row + 1
        row_avg = last_data_row + 2

        ws2.cell(row=row_tot, column=1, value="TOTAL").font = font_bold
        ws2.cell(row=row_avg, column=1, value="PROMEDIO DIARIO").font = font_bold
        for col_idx, col_name in enumerate(df_export.columns, 1):
            col_ltr = get_column_letter(col_idx)
            c_tot = ws2.cell(row=row_tot, column=col_idx)
            c_avg = ws2.cell(row=row_avg, column=col_idx)
            if col_name in ("EDE (kWh)", "Inversor (kWh)", "Inversor (h)"):
                c_tot.value = f"=SUM({col_ltr}{first_data_row}:{col_ltr}{last_data_row})"
                c_avg.value = f"=AVERAGE({col_ltr}{first_data_row}:{col_ltr}{last_data_row})"
                c_tot.number_format = "#,##0.00"
                c_avg.number_format = "#,##0.00"
                c_tot.alignment = Alignment(horizontal="right", vertical="center")
                c_avg.alignment = Alignment(horizontal="right", vertical="center")
            else:
                c_tot.alignment = Alignment(horizontal="left", vertical="center")
                c_avg.alignment = Alignment(horizontal="left", vertical="center")
            c_tot.font = font_bold
            c_tot.fill = fill_total
            c_tot.border = border_tot
            c_avg.font = font_bold
            c_avg.fill = fill_subhdr
            c_avg.border = border_cell
        ws2.row_dimensions[row_tot].height = 22
        ws2.row_dimensions[row_avg].height = 21

    ws2.freeze_panes = "A3"
    ws2.auto_filter.ref = f"A2:{get_column_letter(n_cols)}{max(2, last_data_row)}"

    anchos_h2 = [14, 14, 12, 14, 16, 14, 24]
    for col_idx, w_val in enumerate(anchos_h2[:n_cols], 1):
        ws2.column_dimensions[get_column_letter(col_idx)].width = w_val

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue(), None


def generar_pdf_historial(
    df_export: pd.DataFrame,
    metricas: dict,
    cfg_tarifa: dict,
    device_id: str,
    fecha_ini_txt: str,
    fecha_fin_txt: str,
    filas_cat: list[dict],
    filtro_activo: str = "Todos los días",
) -> tuple[bytes | None, str | None]:
    """Genera un reporte PDF profesional en español con ReportLab (compatible con Windows, Linux y Cloud)."""
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import letter
        from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
        from reportlab.lib.units import cm
        from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
    except ImportError:
        return None, "Falta la librería `reportlab`. Instálala con: `pip install reportlab`"

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=letter,
        leftMargin=1.4 * cm,
        rightMargin=1.4 * cm,
        topMargin=1.4 * cm,
        bottomMargin=1.4 * cm,
        title=f"Historial y Hábitos de Consumo - {device_id}",
    )

    styles = getSampleStyleSheet()
    st_banner_title = ParagraphStyle(
        "GEBannerTitle", parent=styles["Title"], fontName="Helvetica-Bold",
        fontSize=14, leading=18, textColor=colors.white, alignment=1, spaceAfter=2,
    )
    st_banner_sub = ParagraphStyle(
        "GEBannerSub", parent=styles["Normal"], fontName="Helvetica",
        fontSize=8.5, leading=11, textColor=colors.HexColor("#CBD5E1"), alignment=1,
    )
    st_sec = ParagraphStyle(
        "GESec", parent=styles["Heading2"], fontName="Helvetica-Bold",
        fontSize=11, leading=14, textColor=colors.HexColor("#0F172A"),
        alignment=1, spaceBefore=10, spaceAfter=6,
    )
    st_kpi_lbl = ParagraphStyle(
        "GEKpiLbl", parent=styles["Normal"], fontName="Helvetica-Bold",
        fontSize=7.5, leading=10, textColor=colors.HexColor("#64748B"), alignment=1,
    )
    st_kpi_val = ParagraphStyle(
        "GEKpiVal", parent=styles["Normal"], fontName="Helvetica-Bold",
        fontSize=12, leading=15, textColor=colors.HexColor("#0F172A"), alignment=1,
    )
    st_kpi_sub = ParagraphStyle(
        "GEKpiSub", parent=styles["Normal"], fontName="Helvetica",
        fontSize=7.5, leading=10, textColor=colors.HexColor("#475569"), alignment=1,
    )
    st_foot = ParagraphStyle(
        "GEFoot", parent=styles["Normal"], fontName="Helvetica-Oblique",
        fontSize=7.8, leading=10, textColor=colors.HexColor("#64748B"), alignment=1, spaceBefore=8,
    )

    story = []
    usable_w = letter[0] - 2.8 * cm

    # Encabezado corporativo
    banner_tbl = Table(
        [
            [Paragraph("GUARDIÁN ENERGÉTICO RD v2.0 — HISTORIAL Y HÁBITOS DE CONSUMO", st_banner_title)],
            [Paragraph(
                f"Dispositivo: <b>{device_id}</b> &nbsp;|&nbsp; Período: {fecha_ini_txt} al {fecha_fin_txt} &nbsp;|&nbsp; "
                f"Filtro: {filtro_activo} &nbsp;|&nbsp; Generado: {ahora_rd().strftime('%d/%m/%Y %H:%M (RD)')}",
                st_banner_sub,
            )],
        ],
        colWidths=[usable_w],
    )
    banner_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#0F172A")),
        ("TOPPADDING", (0, 0), (-1, 0), 10),
        ("BOTTOMPADDING", (0, 1), (-1, 1), 10),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
    ]))
    story.append(banner_tbl)
    story.append(Spacer(1, 10))

    # Resumen del Período (4 tarjetas KPI)
    costo_est = calcular_factura_bts1_rd(metricas["total_kwh"], cfg_tarifa)
    proy_30 = metricas["prom_general"] * 30.0
    umbral_b = float(cfg_tarifa["umbral_bts1"])

    story.append(Paragraph("Resumen del Período y Hábitos de Consumo", st_sec))

    def _kpi_cell(lbl: str, val: str, sub: str):
        return [
            Paragraph(lbl.upper(), st_kpi_lbl),
            Paragraph(val, st_kpi_val),
            Paragraph(sub, st_kpi_sub),
        ]

    kpi_tbl = Table(
        [[
            _kpi_cell(f"Consumo Total ({metricas['n_dias']} días)", f"{metricas['total_kwh']:,.1f} kWh", f"Est. {cfg_tarifa['distribuidora_activa']}: RD$ {costo_est:,.2f}"),
            _kpi_cell("Día Pico de Consumo", f"{metricas['max_kwh']:.0f} kWh", metricas["max_fecha"]),
            _kpi_cell("Promedios (L-V / S-D)", f"{metricas['prom_lv']:.1f} / {metricas['prom_sd']:.1f} kWh", f"General: {metricas['prom_general']:.1f} kWh/día"),
            _kpi_cell("Proyección 30 Días", f"{proy_30:,.0f} kWh", f"Límite BTS-1: {umbral_b:.0f} kWh"),
        ]],
        colWidths=[usable_w / 4.0] * 4,
    )
    kpi_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F8FAFC")),
        ("BOX", (0, 0), (-1, -1), 0.8, colors.HexColor("#CBD5E1")),
        ("INNERGRID", (0, 0), (-1, -1), 0.6, colors.HexColor("#E2E8F0")),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    story.append(kpi_tbl)
    story.append(Spacer(1, 8))

    # Desglose por Categoría
    if filas_cat:
        story.append(Paragraph("Desglose por Categoría", st_sec))
        cat_data = [["Categoría", "Días", "Total (kWh)", "% del Total"]]
        for fc in filas_cat:
            cat_data.append([str(fc["Categoría"]), str(fc["Días"]), f"{float(fc['Total (kWh)']):,.1f}", str(fc["% del Total"])])
        cat_tbl = Table(cat_data, colWidths=[usable_w * 0.42, usable_w * 0.16, usable_w * 0.21, usable_w * 0.21])
        cat_tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E3A8A")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8.5),
            ("ALIGN", (1, 0), (-1, -1), "CENTER"),
            ("ALIGN", (0, 1), (0, -1), "LEFT"),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(cat_tbl)
        story.append(Spacer(1, 8))

    # Tabla Detallada Día por Día
    story.append(Paragraph(f"Histórico de Consumo Diario ({fecha_ini_txt} al {fecha_fin_txt})", st_sec))
    cols_pdf = list(df_export.columns)
    hist_data = [cols_pdf]
    for _, rd in df_export.iterrows():
        hist_data.append([
            str(rd["Fecha"]),
            str(rd["Día"]),
            str(rd["Etiqueta"]),
            f"{float(rd['EDE (kWh)']):,.2f}",
            f"{float(rd['Inversor (kWh)']):,.2f}",
            f"{float(rd['Inversor (h)']):,.2f}",
            str(rd["Categoría"]),
        ])

    if not df_export.empty:
        hist_data.append([
            "TOTAL",
            f"{len(df_export)} días",
            "—",
            f"{df_export['EDE (kWh)'].sum():,.2f}",
            f"{df_export['Inversor (kWh)'].sum():,.2f}",
            f"{df_export['Inversor (h)'].sum():,.2f}",
            f"Prom: {df_export['EDE (kWh)'].mean():,.2f} kWh/día",
        ])

    col_ws = [
        usable_w * 0.14, usable_w * 0.13, usable_w * 0.11,
        usable_w * 0.13, usable_w * 0.15, usable_w * 0.12, usable_w * 0.22,
    ]
    hist_tbl = Table(hist_data, colWidths=col_ws, repeatRows=1)
    tbl_style = [
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E3A8A")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("ALIGN", (0, 0), (-1, 0), "CENTER"),
        ("ALIGN", (0, 1), (2, -1), "CENTER"),
        ("ALIGN", (3, 1), (5, -1), "RIGHT"),
        ("ALIGN", (6, 1), (6, -1), "LEFT"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -2), [colors.white, colors.HexColor("#F8FAFC")]),
        ("GRID", (0, 0), (-1, -1), 0.45, colors.HexColor("#CBD5E1")),
        ("TOPPADDING", (0, 0), (-1, -1), 3.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
    ]
    if not df_export.empty:
        tbl_style.extend([
            ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#E2E8F0")),
            ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
            ("LINEABOVE", (0, -1), (-1, -1), 1.0, colors.HexColor("#1E3A8A")),
        ])
    hist_tbl.setStyle(TableStyle(tbl_style))
    story.append(hist_tbl)

    story.append(Paragraph(
        "Este reporte corresponde al monitoreo registrado por Guardián Energético RD v2.0. "
        "Los costos estimados en RD$ son referenciales según la tabla BTS-1 configurada.",
        st_foot,
    ))

    doc.build(story)
    return buf.getvalue(), None


# ==================== GESTIÓN DE CUENTAS, PERMISOS E HISTORIAL DE SESIONES ====================
_BASE_DIR_APP = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else "."
ARCHIVO_USUARIOS_LOCAL = os.path.join(_BASE_DIR_APP, "usuarios_guardian.json")
ARCHIVO_HISTORIAL_SESIONES = os.path.join(_BASE_DIR_APP, "historial_sesiones_guardian.json")
ARCHIVO_PERMISOS_DEFECTO = os.path.join(_BASE_DIR_APP, "permisos_guardian.json")
ADMIN_PRINCIPAL_EMAIL = "admin@guardianrd.com"

EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
PARTICULAS_APELLIDO = {"de", "del", "la", "las", "los", "da", "do", "dos", "san", "santa"}

DEFAULT_PERMISOS_NUEVO_USUARIO = {
    "ver_configuracion": False,
    "ver_administrador": False,
    "ver_simulador": True,
    "ver_circuitos": True,
}
DEFAULT_CODIGO_INVITACION = ""


def obtener_iniciales_nombre(nombre: str, fallback: str = "GE") -> str:
    titulos = {"ing", "lic", "dr", "dra", "arq", "sr", "sra", "srta", "prof"}
    partes_raw = [p for p in re.split(r"\s+", (nombre or "").strip()) if p]
    partes = [p for p in partes_raw if re.sub(r"[^A-Za-z]", "", p).lower() not in titulos]
    if not partes:
        partes = partes_raw
    if len(partes) >= 2:
        return (partes[0][0] + partes[1][0]).upper()
    if len(partes) == 1 and len(partes[0]) >= 2:
        return partes[0][:2].upper()
    return fallback.upper()[:2]


def formatear_fecha_hora_12h(registro: dict) -> tuple[str, str]:
    """Devuelve (fecha dd/mm/yyyy, hora h:mm AM/PM) para la tabla de auditoría."""
    iso_v = registro.get("timestamp_iso")
    dt = parsear_timestamp_rd(iso_v) if iso_v else None
    if dt is not None:
        h12 = dt.hour % 12 or 12
        ampm = "AM" if dt.hour < 12 else "PM"
        return dt.strftime("%d/%m/%Y"), f"{h12}:{dt.minute:02d} {ampm}"
    fh = str(registro.get("fecha_hora", "—")).strip()
    if " " in fh:
        p_f, p_h = fh.split(" ", 1)
        return p_f, p_h
    return fh, "—"


def _hash_password(password: str, salt: str = "GE_RD_v2_2026") -> str:
    return hashlib.sha256(f"{salt}:{password}".encode("utf-8")).hexdigest()


def _ofuscar_password(password: str) -> str:
    """Almacena una referencia local codificada para visualización en el panel de Administrador."""
    try:
        return base64.b64encode(password.encode("utf-8")).decode("ascii")
    except Exception:
        return ""


def _revelar_password(datos_usuario: dict) -> str:
    enc = str(datos_usuario.get("password_enc") or "")
    if not enc:
        return "(no disponible)"
    try:
        return base64.b64decode(enc.encode("ascii")).decode("utf-8")
    except Exception:
        return "(no disponible)"


def _normalizar_texto_usuario(texto: str) -> str:
    """Elimina tildes/diacríticos y deja solo letras ASCII y espacios."""
    nfkd = unicodedata.normalize("NFKD", texto or "")
    sin_acentos = "".join(c for c in nfkd if not unicodedata.combining(c))
    solo_letras = re.sub(r"[^A-Za-z\s]", " ", sin_acentos)
    return re.sub(r"\s+", " ", solo_letras).strip()


def generar_usuario_automatico(
    nombres: str,
    apellidos: str = "",
    cuentas_existentes: dict | None = None,
) -> str:
    """
    Construye el usuario automáticamente: primera letra del primer nombre en mayúscula
    seguida del primer apellido (soporta apellidos compuestos como 'Del Villar' o 'De la Rosa').
    """
    palabras_nom = _normalizar_texto_usuario(nombres).split()
    palabras_ape = _normalizar_texto_usuario(apellidos).split()

    if not palabras_ape and len(palabras_nom) >= 2:
        palabras_ape = palabras_nom[1:]
        palabras_nom = [palabras_nom[0]]

    if not palabras_nom or not palabras_ape:
        return ""

    inicial_nombre = palabras_nom[0][0].upper()

    partes_primer_ape: list[str] = []
    for p in palabras_ape:
        partes_primer_ape.append(p.capitalize())
        if p.lower() not in PARTICULAS_APELLIDO:
            break
    primer_apellido = "".join(partes_primer_ape)
    base_user = f"{inicial_nombre}{primer_apellido}"

    if not cuentas_existentes:
        return base_user

    usados = {
        str(u.get("username", "")).strip().lower()
        for u in cuentas_existentes.values()
        if isinstance(u, dict) and u.get("username")
    }
    if base_user.lower() not in usados:
        return base_user

    sufijo = 2
    while f"{base_user}{sufijo}".lower() in usados:
        sufijo += 1
    return f"{base_user}{sufijo}"


def normalizar_permisos_usuario(
    permisos: dict | None,
    es_admin_principal: bool = False,
    base_defecto: dict | None = None,
) -> dict:
    """Garantiza todas las claves de permisos y protege al administrador principal."""
    plantilla = dict(base_defecto or DEFAULT_PERMISOS_NUEVO_USUARIO)
    if es_admin_principal:
        plantilla = {
            "ver_configuracion": True,
            "ver_administrador": True,
            "ver_simulador": True,
            "ver_circuitos": True,
        }
    if isinstance(permisos, dict):
        for k in ("ver_configuracion", "ver_administrador", "ver_simulador", "ver_circuitos"):
            if k in permisos:
                plantilla[k] = bool(permisos[k])
    if es_admin_principal:
        plantilla["ver_administrador"] = True
    return plantilla


def cargar_permisos_defecto(ruta_archivo: str = ARCHIVO_PERMISOS_DEFECTO) -> dict:
    perms = dict(DEFAULT_PERMISOS_NUEVO_USUARIO)
    try:
        if os.path.isfile(ruta_archivo):
            with open(ruta_archivo, "r", encoding="utf-8") as f_p:
                data = json.load(f_p)
            if isinstance(data, dict):
                for k in perms:
                    if k in data:
                        perms[k] = bool(data[k])
    except Exception:
        pass
    return perms


def cargar_codigo_invitacion(ruta_archivo: str = ARCHIVO_PERMISOS_DEFECTO) -> str:
    try:
        if os.path.isfile(ruta_archivo):
            with open(ruta_archivo, "r", encoding="utf-8") as f_p:
                data = json.load(f_p)
            if isinstance(data, dict) and data.get("codigo_invitacion"):
                return str(data["codigo_invitacion"]).strip()
    except Exception:
        pass
    return DEFAULT_CODIGO_INVITACION


def guardar_permisos_defecto(
    perms: dict,
    ruta_archivo: str = ARCHIVO_PERMISOS_DEFECTO,
    codigo_invitacion: str | None = None,
) -> bool:
    try:
        data_actual = {}
        if os.path.isfile(ruta_archivo):
            try:
                with open(ruta_archivo, "r", encoding="utf-8") as f_r:
                    carg = json.load(f_r)
                if isinstance(carg, dict):
                    data_actual = carg
            except Exception:
                pass
        for k in DEFAULT_PERMISOS_NUEVO_USUARIO:
            if k in perms:
                data_actual[k] = bool(perms[k])
        if codigo_invitacion is not None:
            data_actual["codigo_invitacion"] = codigo_invitacion.strip()
        with open(ruta_archivo, "w", encoding="utf-8") as f_p:
            json.dump(data_actual, f_p, ensure_ascii=False, indent=2)
        return True
    except Exception:
        return False


def _cuentas_por_defecto() -> dict:
    return {
        ADMIN_PRINCIPAL_EMAIL: {
            "nombre": "Propietario Demo",
            "nombres": "Propietario",
            "apellidos": "Demo",
            "username": "Admin",
            "email": ADMIN_PRINCIPAL_EMAIL,
            "password_hash": _hash_password("guardian2026"),
            "password_enc": _ofuscar_password("guardian2026"),
            "device_id": "ESP32_RD_001",
            "distribuidora": "Edesur",
            "rol": "Administrador",
            "permisos": {
                "ver_configuracion": True,
                "ver_administrador": True,
                "ver_simulador": True,
                "ver_circuitos": True,
            },
            "creado_en": "2026-01-01T00:00:00-04:00",
        }
    }


def cargar_usuarios_locales(ruta_archivo: str = ARCHIVO_USUARIOS_LOCAL) -> dict:
    cuentas = _cuentas_por_defecto()
    perm_def = cargar_permisos_defecto()
    try:
        if os.path.isfile(ruta_archivo):
            with open(ruta_archivo, "r", encoding="utf-8") as f_u:
                guardados = json.load(f_u)
            if isinstance(guardados, dict):
                for correo, datos in guardados.items():
                    if isinstance(datos, dict) and datos.get("password_hash"):
                        correo_norm = str(correo).strip().lower()
                        es_admin_p = (correo_norm == ADMIN_PRINCIPAL_EMAIL)
                        if not datos.get("username"):
                            datos["username"] = (
                                generar_usuario_automatico(datos.get("nombre", ""), "")
                                or correo_norm.split("@")[0]
                            )
                        if es_admin_p and not datos.get("password_enc") and datos.get("password_hash") == _hash_password("guardian2026"):
                            datos["password_enc"] = _ofuscar_password("guardian2026")
                        datos["email"] = correo_norm
                        datos["permisos"] = normalizar_permisos_usuario(
                            datos.get("permisos"),
                            es_admin_principal=es_admin_p,
                            base_defecto=perm_def,
                        )
                        datos["rol"] = "Administrador" if datos["permisos"]["ver_administrador"] else "Usuario"
                        cuentas[correo_norm] = datos
    except Exception:
        pass
    return cuentas


def guardar_usuarios_locales(cuentas: dict, ruta_archivo: str = ARCHIVO_USUARIOS_LOCAL) -> bool:
    try:
        with open(ruta_archivo, "w", encoding="utf-8") as f_u:
            json.dump(cuentas, f_u, ensure_ascii=False, indent=2)
        return True
    except Exception:
        return False


def cargar_historial_sesiones(ruta_archivo: str = ARCHIVO_HISTORIAL_SESIONES) -> list[dict]:
    try:
        if os.path.isfile(ruta_archivo):
            with open(ruta_archivo, "r", encoding="utf-8") as f_h:
                datos = json.load(f_h)
            if isinstance(datos, list):
                return [d for d in datos if isinstance(d, dict)]
    except Exception:
        pass
    return []


def guardar_historial_sesiones(historial: list[dict], ruta_archivo: str = ARCHIVO_HISTORIAL_SESIONES) -> bool:
    try:
        with open(ruta_archivo, "w", encoding="utf-8") as f_h:
            json.dump(historial[:500], f_h, ensure_ascii=False, indent=2)
        return True
    except Exception:
        return False


def registrar_evento_sesion(
    historial: list[dict],
    evento: str,
    usuario: str,
    nombre: str,
    correo: str,
    detalle: str,
    rol: str = "Usuario",
    ruta_archivo: str = ARCHIVO_HISTORIAL_SESIONES,
) -> list[dict]:
    """Inserta un evento al inicio del historial de sesiones (hora RD UTC-4) y lo persiste."""
    ahora = ahora_rd()
    registro = {
        "fecha_hora": ahora.strftime("%d/%m/%Y %H:%M:%S"),
        "timestamp_iso": ahora.isoformat(),
        "usuario": str(usuario or "—"),
        "nombre": str(nombre or "—"),
        "correo": str(correo or "—"),
        "rol": str(rol or "Usuario"),
        "evento": str(evento),
        "detalle": str(detalle),
    }
    historial.insert(0, registro)
    if len(historial) > 500:
        del historial[500:]
    guardar_historial_sesiones(historial, ruta_archivo=ruta_archivo)
    return historial


def buscar_cuenta_por_identificador(cuentas: dict, identificador: str) -> tuple[str | None, dict | None]:
    """Busca una cuenta por correo electrónico o por nombre de usuario (insensible a mayúsculas)."""
    clave_id = identificador.strip().lower()
    if not clave_id:
        return None, None
    if clave_id in cuentas:
        return clave_id, cuentas[clave_id]
    for correo_k, datos in cuentas.items():
        if str(datos.get("username", "")).strip().lower() == clave_id:
            return correo_k, datos
    coincidencias = [(k, u) for k, u in cuentas.items() if k.split("@")[0] == clave_id]
    if len(coincidencias) == 1:
        return coincidencias[0]
    return None, None


def registrar_nueva_cuenta(
    cuentas: dict,
    nombres: str,
    apellidos: str,
    email: str,
    password: str,
    confirm_password: str,
    distribuidora: str = "Edesur",
    ruta_archivo: str = ARCHIVO_USUARIOS_LOCAL,
    permisos_iniciales: dict | None = None,
) -> tuple[bool, str, dict | None]:
    nombres_limpios = nombres.strip()
    apellidos_limpios = apellidos.strip()
    email_limpio = email.strip().lower()

    if len(nombres_limpios) < 2:
        return False, "Ingresa tu primer nombre (al menos 2 caracteres).", None
    if len(apellidos_limpios) < 2:
        return False, "Ingresa tu primer apellido (al menos 2 caracteres).", None

    username_gen = generar_usuario_automatico(nombres_limpios, apellidos_limpios, cuentas)
    if len(username_gen) < 2:
        return False, "No se pudo generar el usuario; verifica tu nombre y apellido.", None
    if not EMAIL_REGEX.match(email_limpio):
        return False, "Ingresa un correo electrónico válido (ej. nombre@correo.com).", None
    if email_limpio in cuentas:
        return False, "Ya existe una cuenta registrada con ese correo electrónico.", None
    if len(password) < 6:
        return False, "La contraseña debe tener al menos 6 caracteres.", None
    if password != confirm_password:
        return False, "Las contraseñas no coinciden.", None

    perm_base = permisos_iniciales if isinstance(permisos_iniciales, dict) else cargar_permisos_defecto()
    perm_norm = normalizar_permisos_usuario(perm_base, es_admin_principal=False)

    nuevo_usuario = {
        "nombre": f"{nombres_limpios} {apellidos_limpios}".strip(),
        "nombres": nombres_limpios,
        "apellidos": apellidos_limpios,
        "username": username_gen,
        "email": email_limpio,
        "password_hash": _hash_password(password),
        "password_enc": _ofuscar_password(password),
        "device_id": "ESP32_RD_001",
        "distribuidora": distribuidora if distribuidora in TARIFAS_DISTRIBUIDORAS else "Edesur",
        "rol": "Administrador" if perm_norm["ver_administrador"] else "Usuario",
        "permisos": perm_norm,
        "creado_en": ahora_rd().isoformat(),
    }
    cuentas[email_limpio] = nuevo_usuario
    guardar_usuarios_locales(cuentas, ruta_archivo=ruta_archivo)
    return True, f"Cuenta creada. Tu usuario asignado es: {username_gen}", nuevo_usuario


def verificar_credenciales(cuentas: dict, identificador: str, password: str) -> tuple[bool, dict | None]:
    if not identificador.strip() or not password:
        return False, None
    _, usuario = buscar_cuenta_por_identificador(cuentas, identificador)
    if usuario is None:
        return False, None
    if usuario.get("password_hash") == _hash_password(password):
        return True, usuario
    return False, None


def restablecer_contrasena_cuenta(
    cuentas: dict,
    email_objetivo: str,
    nueva_password: str,
    confirmar_password: str,
    ruta_archivo: str = ARCHIVO_USUARIOS_LOCAL,
) -> tuple[bool, str]:
    clave_correo = email_objetivo.strip().lower()
    if clave_correo not in cuentas:
        return False, "La cuenta no fue encontrada."
    if len(nueva_password) < 6:
        return False, "La nueva contraseña debe tener al menos 6 caracteres."
    if nueva_password != confirmar_password:
        return False, "Las contraseñas no coinciden."
    cuentas[clave_correo]["password_hash"] = _hash_password(nueva_password)
    cuentas[clave_correo]["password_enc"] = _ofuscar_password(nueva_password)
    cuentas[clave_correo]["actualizado_en"] = ahora_rd().isoformat()
    guardar_usuarios_locales(cuentas, ruta_archivo=ruta_archivo)
    return True, "Contraseña actualizada correctamente. Ya puedes iniciar sesión."


def editar_usuario_admin(
    cuentas: dict,
    correo_original: str,
    nuevo_username: str,
    nuevo_nombre: str,
    nuevo_correo: str,
    nueva_distribuidora: str,
    nuevo_device_id: str,
    ruta_archivo: str = ARCHIVO_USUARIOS_LOCAL,
) -> tuple[bool, str, str]:
    """Edita los datos de un usuario desde el panel de Administrador validando unicidad."""
    clave_orig = correo_original.strip().lower()
    if clave_orig not in cuentas:
        return False, "El usuario seleccionado no existe.", clave_orig

    usr_limpio = re.sub(r"\s+", "", nuevo_username.strip())
    nom_limpio = nuevo_nombre.strip()
    cor_limpio = nuevo_correo.strip().lower()
    dev_limpio = nuevo_device_id.strip() or "ESP32_RD_001"

    if len(usr_limpio) < 2:
        return False, "El campo Usuario debe tener al menos 2 caracteres.", clave_orig
    if len(nom_limpio) < 2:
        return False, "El campo Nombre debe tener al menos 2 caracteres.", clave_orig
    if not EMAIL_REGEX.match(cor_limpio):
        return False, "Ingresa un correo electrónico válido.", clave_orig
    if clave_orig == ADMIN_PRINCIPAL_EMAIL and cor_limpio != ADMIN_PRINCIPAL_EMAIL:
        return False, "No se permite cambiar el correo de la cuenta de Administrador principal.", clave_orig
    if cor_limpio != clave_orig and cor_limpio in cuentas:
        return False, "Ya existe otra cuenta con ese correo electrónico.", clave_orig

    for c_otro, d_otro in cuentas.items():
        if c_otro != clave_orig and str(d_otro.get("username", "")).strip().lower() == usr_limpio.lower():
            return False, f"El usuario '{usr_limpio}' ya está en uso por otra cuenta.", clave_orig

    datos = dict(cuentas[clave_orig])
    datos["username"] = usr_limpio
    datos["nombre"] = nom_limpio
    datos["email"] = cor_limpio
    datos["distribuidora"] = nueva_distribuidora if nueva_distribuidora in TARIFAS_DISTRIBUIDORAS else "Edesur"
    datos["device_id"] = dev_limpio
    datos["actualizado_en"] = ahora_rd().isoformat()

    if cor_limpio != clave_orig:
        del cuentas[clave_orig]
    cuentas[cor_limpio] = datos
    guardar_usuarios_locales(cuentas, ruta_archivo=ruta_archivo)
    return True, f"Datos de {usr_limpio} actualizados correctamente.", cor_limpio


def actualizar_permisos_usuario_admin(
    cuentas: dict,
    correo_objetivo: str,
    nuevos_permisos: dict,
    ruta_archivo: str = ARCHIVO_USUARIOS_LOCAL,
) -> tuple[bool, str]:
    """Actualiza los permisos de visibilidad de botones para un usuario, protegiendo al último administrador."""
    clave = correo_objetivo.strip().lower()
    if clave not in cuentas:
        return False, "Cuenta no encontrada."

    es_admin_p = (clave == ADMIN_PRINCIPAL_EMAIL)
    perm_norm = normalizar_permisos_usuario(nuevos_permisos, es_admin_principal=es_admin_p)

    # Verificar que no se elimine el acceso de administrador al último admin existente
    if not perm_norm["ver_administrador"]:
        otros_admins = [
            c for c, d in cuentas.items()
            if c != clave and normalizar_permisos_usuario(d.get("permisos"), c == ADMIN_PRINCIPAL_EMAIL)["ver_administrador"]
        ]
        if not otros_admins:
            return False, "Debe existir al menos un usuario con permiso de Administrador."

    cuentas[clave]["permisos"] = perm_norm
    cuentas[clave]["rol"] = "Administrador" if perm_norm["ver_administrador"] else "Usuario"
    cuentas[clave]["actualizado_en"] = ahora_rd().isoformat()
    guardar_usuarios_locales(cuentas, ruta_archivo=ruta_archivo)
    return True, "Permisos actualizados correctamente."


def eliminar_usuario_admin(
    cuentas: dict,
    correo_objetivo: str,
    correo_sesion_actual: str,
    ruta_archivo: str = ARCHIVO_USUARIOS_LOCAL,
) -> tuple[bool, str]:
    clave = correo_objetivo.strip().lower()
    if clave not in cuentas:
        return False, "El usuario no existe."
    if clave == ADMIN_PRINCIPAL_EMAIL:
        return False, "No se puede eliminar la cuenta de Administrador principal."
    if clave == correo_sesion_actual.strip().lower():
        return False, "No puedes eliminar la cuenta con la que tienes sesión abierta."
    del cuentas[clave]
    guardar_usuarios_locales(cuentas, ruta_archivo=ruta_archivo)
    return True, "Usuario eliminado correctamente."


def obtener_permisos_usuario_actual() -> dict:
    """Devuelve los permisos vigentes del usuario autenticado en la sesión actual."""
    cuentas = st.session_state.get("usuarios_registrados") or cargar_usuarios_locales()
    correo_act = str(st.session_state.get("email_actual", "")).strip().lower()
    usr_act = str(st.session_state.get("username_actual", "")).strip()
    clave, datos = buscar_cuenta_por_identificador(cuentas, correo_act or usr_act)
    if datos is None:
        return dict(DEFAULT_PERMISOS_NUEVO_USUARIO)
    return normalizar_permisos_usuario(datos.get("permisos"), es_admin_principal=(clave == ADMIN_PRINCIPAL_EMAIL))


def generar_excel_historial_sesiones(df_ses: pd.DataFrame) -> tuple[bytes | None, str | None]:
    """Exporta el historial de sesiones a un archivo Excel (.xlsx) con formato profesional."""
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
        from openpyxl.utils import get_column_letter
    except ImportError:
        return None, "Falta la librería `openpyxl`. Instálala con: `pip install openpyxl`"

    wb = Workbook()
    ws = wb.active
    ws.title = "Historial de Sesiones"

    fill_navy = PatternFill("solid", fgColor="0F172A")
    fill_hdr  = PatternFill("solid", fgColor="1E3A8A")
    fill_zeb  = PatternFill("solid", fgColor="F8FAFC")
    font_tit  = Font(name="Calibri", size=13, bold=True, color="FFFFFF")
    font_hdr  = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
    font_reg  = Font(name="Calibri", size=10, color="1E293B")
    thin      = Side(style="thin", color="CBD5E1")
    border_c  = Border(left=thin, right=thin, top=thin, bottom=thin)

    n_cols = max(1, len(df_ses.columns))
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=n_cols)
    ws["A1"] = f"GUARDIÁN ENERGÉTICO RD — HISTORIAL DE SESIONES (Generado {ahora_rd().strftime('%d/%m/%Y %H:%M RD')})"
    ws["A1"].font = font_tit
    ws["A1"].fill = fill_navy
    ws["A1"].alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 28

    for c_i, col_n in enumerate(df_ses.columns, 1):
        cell = ws.cell(row=2, column=c_i, value=str(col_n))
        cell.font = font_hdr
        cell.fill = fill_hdr
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = border_c
    ws.row_dimensions[2].height = 22

    for r_i, (_, row_s) in enumerate(df_ses.iterrows(), start=3):
        for c_i, col_n in enumerate(df_ses.columns, 1):
            cell = ws.cell(row=r_i, column=c_i, value=str(row_s[col_n]))
            cell.font = font_reg
            cell.border = border_c
            if r_i % 2 == 1:
                cell.fill = fill_zeb
            cell.alignment = Alignment(horizontal="center" if c_i in (1, 2, 5) else "left", vertical="center")
        ws.row_dimensions[r_i].height = 19

    ws.freeze_panes = "A3"
    anchos = [22, 16, 24, 26, 15, 22, 42]
    for c_i, w_v in enumerate(anchos[:n_cols], 1):
        ws.column_dimensions[get_column_letter(c_i)].width = w_v

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue(), None


# ==================== INICIALIZACIÓN DE ESTADO DE SESIÓN ====================
def inicializar_estado() -> None:
    defaults = {
        "autenticado": False,
        "modo_acceso": "login",
        "usuario_actual": "Propietario Demo",
        "username_actual": "",
        "email_actual": "",
        "login_aviso_ok": "",
        "rec_email_objetivo": "",
        "rec_username_objetivo": "",
        "rec_codigo_generado": "",
        "usuarios_registrados": cargar_usuarios_locales(),
        "historial_sesiones": cargar_historial_sesiones(),
        "permisos_defecto_nuevos": cargar_permisos_defecto(),
        "codigo_invitacion_registro": cargar_codigo_invitacion(),
        "admin_editar_correo": "",
        "admin_pass_correo": "",
        "admin_perm_correo": "",
        "vista_actual": "panel",
        "origen_datos": "Simulador interactivo (sin hardware)",
        "device_id": "ESP32_RD_001",
        "supabase_url": obtener_credencial_default("SUPABASE_URL"),
        "supabase_key": obtener_credencial_default("SUPABASE_KEY"),
        "distribuidora_activa": DEFAULT_TARIFA_BTS1["distribuidora_activa"],
        "limite_t1": DEFAULT_TARIFA_BTS1["limite_t1"],
        "tarifa_t1": DEFAULT_TARIFA_BTS1["tarifa_t1"],
        "limite_t2": DEFAULT_TARIFA_BTS1["limite_t2"],
        "tarifa_t2": DEFAULT_TARIFA_BTS1["tarifa_t2"],
        "umbral_bts1": DEFAULT_TARIFA_BTS1["umbral_bts1"],
        "tarifa_t3": DEFAULT_TARIFA_BTS1["tarifa_t3"],
        "tarifa_alta_rd": DEFAULT_TARIFA_BTS1["tarifa_alta_rd"],
        "limite_cf_bajo": DEFAULT_TARIFA_BTS1["limite_cf_bajo"],
        "cargo_fijo_bajo": DEFAULT_TARIFA_BTS1["cargo_fijo_bajo"],
        "cargo_fijo_alto": DEFAULT_TARIFA_BTS1["cargo_fijo_alto"],
        "nombre_k1": "Calentador de Agua (Relé K1)",
        "nombre_k2": "Aire Secundario (Relé K2)",
        "nombre_k3": "Circuito 3 / Bomba o Carga Aux. (Relé K3)",
        "nombre_k4": "Contactor General 63A (Relé K4)",
        "sim_fuente": "EDE",
        "sim_kwh": 445.0,
        "sim_dia": 21,
        "sim_v_l1": 119.6,
        "sim_v_l2": 120.4,
        "sim_i_l1": 16.5,
        "sim_i_l2": 14.8,
        "sim_i_motor": 12.0,
        "sim_temp_c": 34.5,
        "temp_alerta_c": 55.0,
        "dia_corte_ciclo": 1,
        "timeout_offline_s": 90,
        "auto_refresh_s": 0,
        "ventana_red_horas": 6,
        "nube_cargada_device": "",
        "modo_dial": "proyeccion",
        "sim_sobre_700_kwh": 750,
        "periodo_circuitos": "semana",
        "kw_nom_k1": 2.5,
        "kw_nom_k2": 1.5,
        "kw_nom_k3": 1.5,
        "kw_nom_base": 1.2,
        "modo_automatico": True,
        "manual_k1": True,
        "manual_k2": False,
        "manual_k3": True,
        "manual_k4": True,
        "motor_falla_latched": False,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


inicializar_estado()


# ==================== PANTALLA DE ACCESO (INICIAR SESIÓN, CREAR CUENTA Y RECUPERAR) ====================
AUTH_COMPACT_CSS = """
<style>
    .block-container {
        padding-top: 4.9rem !important;
        padding-bottom: 1.4rem !important;
        max-width: 960px !important;
    }
    div[data-testid="stVerticalBlock"] {
        gap: 0.78rem !important;
    }
    div[data-testid="stVerticalBlockBorderWrapper"] {
        padding: 1.30rem 1.45rem !important;
    }
    .stTextInput label, .stSelectbox label {
        font-size: 0.84rem !important;
        font-weight: 600 !important;
        margin-bottom: 4px !important;
        min-height: 0 !important;
    }
    .stTextInput input, .stSelectbox div[data-baseweb="select"] > div {
        min-height: 39px !important;
        font-size: 0.90rem !important;
    }
    .block-container .stButton > button {
        padding: 0.50rem 0.85rem !important;
        font-size: 0.88rem !important;
        border-radius: 10px !important;
    }
</style>
"""


def _activar_sesion_usuario(datos_usuario: dict) -> None:
    st.session_state["autenticado"] = True
    st.session_state["usuario_actual"] = datos_usuario.get("nombre", "Propietario")
    st.session_state["username_actual"] = datos_usuario.get("username", "")
    st.session_state["email_actual"] = datos_usuario.get("email", "")
    st.session_state["device_id"] = datos_usuario.get("device_id", "ESP32_RD_001")
    dist_u = datos_usuario.get("distribuidora", "Edesur")
    if dist_u in TARIFAS_DISTRIBUIDORAS:
        vals = TARIFAS_DISTRIBUIDORAS[dist_u]
        st.session_state.update({
            "distribuidora_activa": dist_u,
            "tarifa_t1": vals["tarifa_t1"],
            "tarifa_t2": vals["tarifa_t2"],
            "tarifa_t3": vals["tarifa_t3"],
            "tarifa_alta_rd": vals["tarifa_alta_rd"],
        })
    st.session_state["login_aviso_ok"] = ""
    st.session_state["rec_email_objetivo"] = ""
    st.session_state["rec_username_objetivo"] = ""
    st.session_state["rec_codigo_generado"] = ""
    st.session_state["vista_actual"] = "panel"


def renderizar_login() -> None:
    st.markdown(AUTH_COMPACT_CSS, unsafe_allow_html=True)

    col_logo, col_form = st.columns([0.92, 1.28], gap="large")

    # ---- COLUMNA IZQUIERDA: LOGO ENERGY & CONTROL + NOMBRE "GUARDIÁN ENERGÉTICO" DEBAJO ----
    with col_logo:
        logo_uri = obtener_logo_energy_control_data_uri()
        brand_html = f"""
        <div class="auth-brand-card">
            <img src="{logo_uri}" alt="Energy &amp; Control" class="auth-logo-img" />
            <div class="auth-divider"></div>
            <div class="auth-app-name">Guardián Energético</div>
            <div class="auth-app-sub">Sistema Inteligente BTS-1 · RD v2.0</div>
        </div>
        """
        st.markdown(limpiar_html(brand_html), unsafe_allow_html=True)

    # ---- COLUMNA DERECHA: INICIAR SESIÓN / CREAR CUENTA / RECUPERAR CONTRASEÑA ----
    with col_form:
        with st.container(border=True):
            modo_acceso = st.session_state.get("modo_acceso", "login")
            if modo_acceso not in ("login", "registro", "recuperar"):
                modo_acceso = "login"
                st.session_state["modo_acceso"] = "login"

            t1, t2 = st.columns(2, gap="small")
            with t1:
                if st.button(
                    "🔐 Iniciar Sesión",
                    key="btn_auth_tab_login",
                    type="primary" if modo_acceso == "login" else "secondary",
                    use_container_width=True,
                ):
                    st.session_state["modo_acceso"] = "login"
                    st.session_state["rec_email_objetivo"] = ""
                    st.session_state["rec_username_objetivo"] = ""
                    st.session_state["rec_codigo_generado"] = ""
                    st.rerun()
            with t2:
                if st.button(
                    "📝 Crear Cuenta",
                    key="btn_auth_tab_registro",
                    type="primary" if modo_acceso == "registro" else "secondary",
                    use_container_width=True,
                ):
                    st.session_state["modo_acceso"] = "registro"
                    st.session_state["rec_email_objetivo"] = ""
                    st.session_state["rec_username_objetivo"] = ""
                    st.session_state["rec_codigo_generado"] = ""
                    st.rerun()

            cuentas = st.session_state.get("usuarios_registrados") or cargar_usuarios_locales()
            st.session_state["usuarios_registrados"] = cuentas

            # ---------------- PESTAÑA 1: INICIAR SESIÓN ----------------
            if modo_acceso == "login":
                st.markdown(
                    '<div class="auth-form-title">Iniciar Sesión</div>'
                    '<div class="auth-form-sub">Accede al monitoreo y control de tu instalación.</div>',
                    unsafe_allow_html=True,
                )
                if st.session_state.get("login_aviso_ok"):
                    st.success(st.session_state["login_aviso_ok"])

                prefill_id = st.session_state.get("username_actual") or st.session_state.get("email_actual") or ""
                usuario_in = st.text_input(
                    "Usuario o correo electrónico",
                    value=prefill_id,
                    placeholder="Ej. MPerez o nombre@correo.com",
                    key="inp_login_user",
                )
                clave_in = st.text_input(
                    "Contraseña",
                    value="",
                    type="password",
                    placeholder="Ingresa tu contraseña",
                    key="inp_login_pass",
                )

                if st.button("Entrar al Panel", key="btn_login_submit", type="primary", use_container_width=True):
                    hist_ses = st.session_state.get("historial_sesiones")
                    if hist_ses is None:
                        hist_ses = cargar_historial_sesiones()
                    ok_login, datos_u = verificar_credenciales(cuentas, usuario_in, clave_in)
                    if ok_login and datos_u is not None:
                        registrar_evento_sesion(
                            hist_ses,
                            evento="Inicio de sesión",
                            usuario=datos_u.get("username", ""),
                            nombre=datos_u.get("nombre", ""),
                            correo=datos_u.get("email", ""),
                            detalle="Acceso exitoso al sistema.",
                            rol=datos_u.get("rol", "Usuario"),
                        )
                        st.session_state["historial_sesiones"] = hist_ses
                        _activar_sesion_usuario(datos_u)
                        st.rerun()
                    else:
                        _, datos_intento = buscar_cuenta_por_identificador(cuentas, usuario_in)
                        registrar_evento_sesion(
                            hist_ses,
                            evento="Intento fallido",
                            usuario=datos_intento.get("username", usuario_in.strip() or "Desconocido") if datos_intento else (usuario_in.strip() or "Desconocido"),
                            nombre=datos_intento.get("nombre", "—") if datos_intento else "—",
                            correo=datos_intento.get("email", "—") if datos_intento else "—",
                            detalle="Credenciales incorrectas en pantalla de acceso.",
                            rol=datos_intento.get("rol", "—") if datos_intento else "—",
                        )
                        st.session_state["historial_sesiones"] = hist_ses
                        st.error("Usuario o contraseña incorrectos. Verifica tus datos o usa Recuperar.")

                if st.button("¿Olvidaste tu contraseña? Recupérala aquí", key="btn_go_recuperar", use_container_width=True):
                    st.session_state["modo_acceso"] = "recuperar"
                    st.session_state["login_aviso_ok"] = ""
                    st.rerun()

            # ---------------- PESTAÑA 2: CREAR CUENTA ----------------
            elif modo_acceso == "registro":
                st.markdown(
                    '<div class="auth-form-title">Crear Cuenta Nueva</div>'
                    '<div class="auth-form-sub">Tu usuario se genera automáticamente con tu nombre y primer apellido.</div>',
                    unsafe_allow_html=True,
                )
                n1, n2 = st.columns(2, gap="small")
                reg_nombres = n1.text_input(
                    "Nombre(s)",
                    placeholder="Ej. Manuel",
                    key="inp_reg_nombres",
                )
                reg_apellidos = n2.text_input(
                    "Apellido(s)",
                    placeholder="Ej. Pérez",
                    key="inp_reg_apellidos",
                )

                usuario_auto = generar_usuario_automatico(reg_nombres, reg_apellidos, cuentas)
                st.session_state["inp_reg_usuario_auto_preview"] = usuario_auto
                u1, u2 = st.columns(2, gap="small")
                u1.text_input(
                    "Usuario asignado (automático)",
                    placeholder="Ej. MPerez",
                    disabled=True,
                    key="inp_reg_usuario_auto_preview",
                )
                reg_dist = u2.selectbox(
                    "Distribuidora",
                    options=list(TARIFAS_DISTRIBUIDORAS.keys()),
                    index=0,
                    key="inp_reg_dist",
                )

                reg_email = st.text_input(
                    "Correo electrónico",
                    placeholder="nombre@correo.com",
                    key="inp_reg_email",
                )

                p1, p2 = st.columns(2, gap="small")
                reg_pass = p1.text_input(
                    "Contraseña",
                    type="password",
                    placeholder="Mínimo 6 caracteres",
                    key="inp_reg_pass",
                )
                reg_pass2 = p2.text_input(
                    "Confirmar contraseña",
                    type="password",
                    placeholder="Repite tu contraseña",
                    key="inp_reg_pass2",
                )

                cod_inv_req = str(st.session_state.get("codigo_invitacion_registro", "") or cargar_codigo_invitacion()).strip()
                reg_cod_inv = ""
                if cod_inv_req:
                    reg_cod_inv = st.text_input(
                        "Código de invitación",
                        placeholder="Solicita el código al administrador",
                        key="inp_reg_cod_inv",
                    )

                if st.button("Crear Cuenta y Entrar", key="btn_reg_submit", type="primary", use_container_width=True):
                    if cod_inv_req and reg_cod_inv.strip() != cod_inv_req:
                        st.error("El código de invitación es incorrecto.")
                        st.stop()
                    perm_def_act = st.session_state.get("permisos_defecto_nuevos") or cargar_permisos_defecto()
                    ok_reg, msg_reg, nuevo_u = registrar_nueva_cuenta(
                        cuentas=cuentas,
                        nombres=reg_nombres,
                        apellidos=reg_apellidos,
                        email=reg_email,
                        password=reg_pass,
                        confirm_password=reg_pass2,
                        distribuidora=reg_dist,
                        permisos_iniciales=perm_def_act,
                    )
                    if ok_reg and nuevo_u is not None:
                        st.session_state["usuarios_registrados"] = cuentas
                        hist_ses = st.session_state.get("historial_sesiones")
                        if hist_ses is None:
                            hist_ses = cargar_historial_sesiones()
                        registrar_evento_sesion(
                            hist_ses,
                            evento="Cuenta creada",
                            usuario=nuevo_u.get("username", ""),
                            nombre=nuevo_u.get("nombre", ""),
                            correo=nuevo_u.get("email", ""),
                            detalle=f"Registro de nueva cuenta ({reg_dist}) e inicio de sesión automático.",
                            rol=nuevo_u.get("rol", "Usuario"),
                        )
                        st.session_state["historial_sesiones"] = hist_ses
                        _activar_sesion_usuario(nuevo_u)
                        st.rerun()
                    else:
                        st.error(msg_reg)

            # ---------------- PESTAÑA 3: RECUPERAR CONTRASEÑA ----------------
            else:
                st.markdown(
                    '<div class="auth-form-title">Recuperar Contraseña</div>'
                    '<div class="auth-form-sub">Verifica tu usuario o correo para restablecer tu clave de acceso.</div>',
                    unsafe_allow_html=True,
                )

                rec_email_obj = st.session_state.get("rec_email_objetivo", "")
                rec_cod_gen = st.session_state.get("rec_codigo_generado", "")

                if not rec_email_obj or not rec_cod_gen:
                    rec_id_in = st.text_input(
                        "Usuario o correo electrónico registrado",
                        placeholder="Ej. MPerez o nombre@correo.com",
                        key="inp_rec_id",
                    )
                    if st.button(
                        "Solicitar Código de Verificación",
                        key="btn_rec_solicitar",
                        type="primary",
                        use_container_width=True,
                    ):
                        correo_enc, datos_enc = buscar_cuenta_por_identificador(cuentas, rec_id_in)
                        if correo_enc and datos_enc is not None:
                            codigo_6 = f"{secrets.randbelow(900000) + 100000}"
                            st.session_state["rec_email_objetivo"] = correo_enc
                            st.session_state["rec_username_objetivo"] = datos_enc.get("username", correo_enc)
                            st.session_state["rec_codigo_generado"] = codigo_6
                            st.rerun()
                        else:
                            st.error("No encontramos una cuenta con ese usuario o correo electrónico.")
                    if st.button("← Volver a Iniciar Sesión", key="btn_rec_volver_login", use_container_width=True):
                        st.session_state["modo_acceso"] = "login"
                        st.rerun()
                else:
                    rec_usr_lbl = st.session_state.get("rec_username_objetivo", rec_email_obj)
                    st.info(
                        f"Cuenta verificada: **{rec_usr_lbl}** (`{rec_email_obj}`). "
                        f"Código temporal de verificación: **`{rec_cod_gen}`**"
                    )
                    cod_in = st.text_input(
                        "Código de verificación (6 dígitos)",
                        placeholder="Ingresa los 6 dígitos",
                        key="inp_rec_codigo",
                    )
                    rp1, rp2 = st.columns(2, gap="small")
                    rec_p1 = rp1.text_input(
                        "Nueva contraseña",
                        type="password",
                        placeholder="Mínimo 6 caracteres",
                        key="inp_rec_p1",
                    )
                    rec_p2 = rp2.text_input(
                        "Confirmar contraseña",
                        type="password",
                        placeholder="Repite la nueva clave",
                        key="inp_rec_p2",
                    )
                    rb1, rb2 = st.columns([1.6, 1.0], gap="small")
                    with rb1:
                        if st.button(
                            "Restablecer Contraseña",
                            key="btn_rec_confirmar",
                            type="primary",
                            use_container_width=True,
                        ):
                            if cod_in.strip() != rec_cod_gen:
                                st.error("El código de verificación no coincide.")
                            else:
                                ok_rst, msg_rst = restablecer_contrasena_cuenta(
                                    cuentas, rec_email_obj, rec_p1, rec_p2
                                )
                                if ok_rst:
                                    hist_ses = st.session_state.get("historial_sesiones")
                                    if hist_ses is None:
                                        hist_ses = cargar_historial_sesiones()
                                    u_rec = cuentas.get(rec_email_obj, {})
                                    registrar_evento_sesion(
                                        hist_ses,
                                        evento="Recuperación clave",
                                        usuario=rec_usr_lbl,
                                        nombre=u_rec.get("nombre", "—"),
                                        correo=rec_email_obj,
                                        detalle="Contraseña restablecida mediante código de verificación.",
                                        rol=u_rec.get("rol", "Usuario"),
                                    )
                                    st.session_state["historial_sesiones"] = hist_ses
                                    st.session_state["usuarios_registrados"] = cuentas
                                    st.session_state["username_actual"] = rec_usr_lbl
                                    st.session_state["email_actual"] = rec_email_obj
                                    st.session_state["login_aviso_ok"] = msg_rst
                                    st.session_state["rec_email_objetivo"] = ""
                                    st.session_state["rec_username_objetivo"] = ""
                                    st.session_state["rec_codigo_generado"] = ""
                                    st.session_state["modo_acceso"] = "login"
                                    st.rerun()
                                else:
                                    st.error(msg_rst)
                    with rb2:
                        if st.button("Cancelar", key="btn_rec_cancelar", use_container_width=True):
                            st.session_state["rec_email_objetivo"] = ""
                            st.session_state["rec_username_objetivo"] = ""
                            st.session_state["rec_codigo_generado"] = ""
                            st.rerun()


if not st.session_state["autenticado"]:
    renderizar_login()
    st.stop()


# ==================== BARRA LATERAL (LOGO + NAVEGACIÓN + PERMISOS + CIERRE DE SESIÓN) ====================
permisos_actuales = obtener_permisos_usuario_actual()
rol_actual_txt = "Administrador" if permisos_actuales.get("ver_administrador") else "Usuario"

with st.sidebar:
    logo_sb_uri = obtener_logo_energy_control_data_uri()
    st.markdown(
        limpiar_html(
            f"""
            <div class="sidebar-brand-box">
                <img src="{logo_sb_uri}" alt="Energy &amp; Control" class="sidebar-brand-logo" />
                <div class="sidebar-brand-line"></div>
                <div class="sidebar-brand-title">GUARDIÁN ENERGÉTICO</div>
                <div class="sidebar-brand-sub">RD · CONTROL BTS1 v2.0</div>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )

    nombre_ses_sb = html.escape(str(st.session_state.get("usuario_actual") or "Usuario"))
    usr_ses_raw = str(st.session_state.get("username_actual") or "").strip()
    email_ses_raw = str(st.session_state.get("email_actual") or "").strip().lower()
    usr_ses_sb = html.escape(usr_ses_raw or (email_ses_raw.split("@")[0] if email_ses_raw else "usuario"))
    email_ses_sb = html.escape(email_ses_raw or "Sesión local")
    iniciales_sb = html.escape(obtener_iniciales_nombre(st.session_state.get("usuario_actual") or usr_ses_raw))
    es_principal_sb = (email_ses_raw == ADMIN_PRINCIPAL_EMAIL)
    if es_principal_sb:
        rol_badge_html = '<span class="sidebar-role-badge principal">👑 Principal</span>'
    elif permisos_actuales.get("ver_administrador"):
        rol_badge_html = '<span class="sidebar-role-badge">🛡️ Administrador</span>'
    else:
        rol_badge_html = '<span class="sidebar-role-badge">👤 Usuario</span>'

    st.markdown(
        limpiar_html(
            f"""
            <div class="sidebar-session-card">
                <div class="sidebar-session-meta">
                    <span class="sidebar-session-kicker">Sesión activa</span>
                    <span class="sidebar-status-pill"><span class="sidebar-online-dot"></span>En línea</span>
                </div>
                <div class="sidebar-session-top">
                    <div class="sidebar-avatar-wrap">
                        <div class="sidebar-avatar">{iniciales_sb}</div>
                        <span class="sidebar-avatar-dot"></span>
                    </div>
                    <div class="sidebar-session-info">
                        <div class="sidebar-session-name" title="{nombre_ses_sb}">{nombre_ses_sb}</div>
                        <div class="sidebar-session-email" title="{email_ses_sb}">{email_ses_sb}</div>
                    </div>
                </div>
                <div class="sidebar-session-footer">
                    <span class="sidebar-handle-chip" title="@{usr_ses_sb}">@{usr_ses_sb}</span>
                    {rol_badge_html}
                </div>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )

    st.markdown(
        "<div style='font-size:0.74rem; font-weight:700; color:#94A3B8; margin-top:2px; margin-bottom:6px;'>NAVEGACIÓN</div>",
        unsafe_allow_html=True,
    )

    nav_items = [
        ("panel", "📊  Panel Principal"),
        ("historial", "📈  Historial y Hábitos de Consumo"),
    ]
    if permisos_actuales.get("ver_circuitos", True):
        nav_items.append(("circuitos", "🎛️  Control de Circuitos"))
    nav_items.extend([
        ("calidad", "⚡  Red Eléctrica"),
        ("tarifas", "📋  Tabla de Referencia de Tarifas"),
    ])
    if permisos_actuales.get("ver_simulador", True):
        nav_items.append(("simulador", "🧪  Simulador"))
    if permisos_actuales.get("ver_configuracion", False):
        nav_items.append(("configuracion", "⚙️  Configuración"))
    if permisos_actuales.get("ver_administrador", False):
        nav_items.append(("administrador", "🛡️  Administrador"))

    vistas_permitidas = {k for k, _ in nav_items}
    if st.session_state["vista_actual"] not in vistas_permitidas:
        st.session_state["vista_actual"] = "panel"

    for key_vista, etiqueta in nav_items:
        tipo_btn = "primary" if st.session_state["vista_actual"] == key_vista else "secondary"
        if st.button(etiqueta, key=f"nav_{key_vista}", type=tipo_btn, use_container_width=True):
            st.session_state["vista_actual"] = key_vista
            st.rerun()

    if st.session_state["origen_datos"] == "Lectura en vivo desde Supabase":
        if st.button("🔄  Actualizar Lectura", key="btn_refresh_sb", use_container_width=True):
            st.rerun()
        opciones_ref = {0: "Auto-refresco: Off", 15: "Auto-refresco: 15 s", 30: "Auto-refresco: 30 s", 60: "Auto-refresco: 60 s"}
        sel_ref = st.selectbox(
            "Auto-refresco",
            options=list(opciones_ref.keys()),
            format_func=lambda x: opciones_ref[x],
            index=list(opciones_ref.keys()).index(int(st.session_state.get("auto_refresh_s", 0))),
            key="sel_auto_refresh_sb",
            label_visibility="collapsed",
        )
        st.session_state["auto_refresh_s"] = int(sel_ref)

    st.markdown("<hr style='margin:12px 0; border-color:rgba(148,163,184,0.22);'>", unsafe_allow_html=True)
    if st.button("🚪  Cerrar Sesión", key="btn_logout", use_container_width=True):
        hist_ses = st.session_state.get("historial_sesiones")
        if hist_ses is None:
            hist_ses = cargar_historial_sesiones()
        registrar_evento_sesion(
            hist_ses,
            evento="Cierre de sesión",
            usuario=st.session_state.get("username_actual") or st.session_state.get("usuario_actual", ""),
            nombre=st.session_state.get("usuario_actual", ""),
            correo=st.session_state.get("email_actual", ""),
            detalle="Sesión cerrada manualmente por el usuario.",
            rol=rol_actual_txt,
        )
        st.session_state["historial_sesiones"] = hist_ses
        st.session_state["autenticado"] = False
        st.session_state["modo_acceso"] = "login"
        st.session_state["admin_editar_correo"] = ""
        st.session_state["admin_pass_correo"] = ""
        st.session_state["admin_perm_correo"] = ""
        st.rerun()

    st.caption("Estimación tarifaria referencial sujeta al pliego vigente de la EDE.")


# ==================== OBTENCIÓN / CÁLCULO DE LECTURA ACTUAL ====================
lectura: dict | None = None
historico_db: list[dict] = []
eventos_db: list[dict] = []
config_reles: dict | None = None
dispositivo_db: dict | None = None
usando_datos_vivos = False
aviso_conexion: str | None = None

cliente_sb = obtener_cliente_supabase(
    st.session_state["supabase_url"],
    st.session_state["supabase_key"],
)

if st.session_state["origen_datos"] == "Lectura en vivo desde Supabase":
    if cliente_sb is None:
        aviso_conexion = (
            "Configura la URL y la clave Anon de Supabase en **⚙️ Configuración** "
            "(o en `.streamlit/secrets.toml`) para leer datos en vivo. Mostrando simulador temporalmente."
        )
    else:
        lectura, historico_db, eventos_db, config_reles, dispositivo_db, err_sb = leer_datos_supabase(
            cliente_sb,
            st.session_state["device_id"],
            horas_ventana=int(st.session_state.get("ventana_red_horas", 6)),
        )
        if dispositivo_db is not None and st.session_state.get("nube_cargada_device") != st.session_state["device_id"]:
            aplicar_config_nube_a_sesion(dispositivo_db)
            st.session_state["nube_cargada_device"] = st.session_state["device_id"]

        if err_sb:
            aviso_conexion = f"No se pudo consultar Supabase: `{err_sb}`. Mostrando simulador temporalmente."
        elif lectura is None:
            aviso_conexion = (
                f"Aún no hay telemetría en Supabase para `{st.session_state['device_id']}`. "
                "Mostrando simulador temporalmente."
            )
        else:
            usando_datos_vivos = True

if lectura is None:
    v_l1_s = float(st.session_state["sim_v_l1"])
    v_l2_s = float(st.session_state["sim_v_l2"])
    i_l1_s = float(st.session_state["sim_i_l1"])
    i_l2_s = float(st.session_state["sim_i_l2"])
    fuente_s = str(st.session_state["sim_fuente"])
    kwh_s = float(st.session_state["sim_kwh"])
    dia_s = int(st.session_state["sim_dia"])
    i_motor_s = float(st.session_state["sim_i_motor"])
    temp_s = float(st.session_state.get("sim_temp_c", 34.5))
    umbral = float(st.session_state["umbral_bts1"])

    dif_v_s = abs(v_l1_s - v_l2_s)
    i_neutro_s = abs(i_l1_s - i_l2_s)
    i_max_s = max(i_l1_s, i_l2_s)
    desb_s = (abs(i_l1_s - i_l2_s) / i_max_s * 100.0) if i_max_s > 0.5 else 0.0
    proy_s = (kwh_s / max(1, dia_s)) * 30.0

    falla_volt_s = v_l1_s < 95.0 or v_l1_s > 135.0 or v_l2_s < 95.0 or v_l2_s > 135.0
    falla_neutro_s = dif_v_s > 18.0
    falla_desb_s = desb_s > 25.0
    if i_motor_s > 32.0:
        st.session_state["motor_falla_latched"] = True
    falla_motor_s = bool(st.session_state["motor_falla_latched"]) or (i_motor_s > 32.0)

    corte_700_s = fuente_s == "EDE" and kwh_s >= umbral
    corte_gral_s = falla_volt_s or falla_neutro_s
    corte_cargas_s = corte_gral_s or (fuente_s == "INVERSOR") or corte_700_s

    if st.session_state["modo_automatico"]:
        r4_s = not corte_gral_s
        r1_s = not corte_cargas_s
        r2_s = not corte_cargas_s and (proy_s < umbral * 0.96)
        r3_s = not corte_cargas_s and not falla_motor_s
    else:
        r4_s = (not corte_gral_s) and bool(st.session_state["manual_k4"])
        r1_s = r4_s and bool(st.session_state["manual_k1"])
        r2_s = r4_s and bool(st.session_state["manual_k2"])
        r3_s = r4_s and (not falla_motor_s) and bool(st.session_state["manual_k3"])

    factor_cargas = 0.35 + (0.25 if r1_s else 0.0) + (0.20 if r2_s else 0.0) + (0.20 if r3_s else 0.0)
    if not r4_s:
        factor_cargas = 0.0
    pot_kw_s = ((v_l1_s * i_l1_s) + (v_l2_s * i_l2_s)) * 0.92 * factor_cargas / 1000.0
    _, _, _, cod_sim = calcular_pilotos_led(
        falla_neutro_s, falla_volt_s, falla_motor_s, fuente_s, kwh_s, umbral,
        falla_desb_s, temp_s >= float(st.session_state.get("temp_alerta_c", 55.0)), False,
    )

    lectura = {
        "timestamp": ahora_rd().isoformat(),
        "fuente_energia": fuente_s,
        "v_l1": v_l1_s,
        "v_l2": v_l2_s,
        "i_l1": round(i_l1_s * factor_cargas, 2),
        "i_l2": round(i_l2_s * factor_cargas, 2),
        "i_neutro_est": round(i_neutro_s * factor_cargas, 2),
        "desbalance_corriente_pct": round(desb_s, 1),
        "diferencia_voltaje_v": round(dif_v_s, 1),
        "potencia_kw": round(pot_kw_s, 2),
        "fp_promedio": 0.92,
        "kwh_ciclo_ede": kwh_s,
        "kwh_ciclo_inversor": 4.2 if fuente_s == "INVERSOR" else 0.0,
        "proyeccion_kwh_mes": round(proy_s, 1),
        "estado_rele_1": r1_s,
        "estado_rele_2": r2_s,
        "estado_rele_3": r3_s,
        "estado_rele_4": r4_s,
        "falla_voltaje": falla_volt_s,
        "falla_neutro_flotante": falla_neutro_s,
        "falla_desbalance": falla_desb_s,
        "falla_motor_rotor_bloqueado": falla_motor_s,
        "temp_gabinete_c": temp_s,
        "codigo_estado": cod_sim,
    }


# ==================== EXTRACCIÓN DE VARIABLES, HEARTBEAT Y COSTOS ====================
cfg_tarifa = obtener_parametros_tarifa()
umbral_bts1 = cfg_tarifa["umbral_bts1"]
tarifa_alta = cfg_tarifa["tarifa_alta_rd"]
temp_alerta_c = float(st.session_state.get("temp_alerta_c", 55.0))
timeout_offline_s = int(st.session_state.get("timeout_offline_s", 90))

fuente_actual = str(lectura.get("fuente_energia", "EDE"))
v_l1 = float(lectura.get("v_l1", 120.0))
v_l2 = float(lectura.get("v_l2", 120.0))
i_l1 = float(lectura.get("i_l1", 0.0))
i_l2 = float(lectura.get("i_l2", 0.0))
i_neutro = float(lectura.get("i_neutro_est", abs(i_l1 - i_l2)))
desb_pct = float(lectura.get("desbalance_corriente_pct", 0.0))
dif_v = float(lectura.get("diferencia_voltaje_v", abs(v_l1 - v_l2)))
pot_kw = float(lectura.get("potencia_kw", 0.0))
fp_prom = float(lectura.get("fp_promedio", 0.92))
kwh_ede = float(lectura.get("kwh_ciclo_ede", 0.0))
kwh_inv = float(lectura.get("kwh_ciclo_inversor", 0.0))
proy_kwh = float(lectura.get("proyeccion_kwh_mes", kwh_ede))

temp_raw = lectura.get("temp_gabinete_c")
temp_gabinete_c = float(temp_raw) if temp_raw is not None else None
falla_temp = (temp_gabinete_c is not None) and (temp_gabinete_c >= temp_alerta_c)

falla_volt = bool(lectura.get("falla_voltaje", False))
falla_neutro = bool(lectura.get("falla_neutro_flotante", False))
falla_desb = bool(lectura.get("falla_desbalance", False)) or (desb_pct > 25.0)
falla_motor = bool(lectura.get("falla_motor_rotor_bloqueado", False))

ts_lectura_txt = formatear_timestamp_rd(lectura.get("timestamp"))
segundos_antiguedad = calcular_antiguedad_segundos(lectura.get("timestamp")) if usando_datos_vivos else 0.0
equipo_offline = bool(
    usando_datos_vivos and segundos_antiguedad is not None and segundos_antiguedad > float(timeout_offline_s)
)

led_verde_on, led_ambar_on, led_rojo_on, codigo_calc = calcular_pilotos_led(
    falla_neutro, falla_volt, falla_motor, fuente_actual, kwh_ede, umbral_bts1,
    falla_desb, falla_temp, equipo_offline,
)
codigo_estado_actual = "SIN_CONEXION" if equipo_offline else str(lectura.get("codigo_estado") or codigo_calc)

costo_actual_rd, desglose_actual = desglosar_factura_bts1_rd(kwh_ede, cfg_tarifa)
costo_proy_rd, desglose_proy = desglosar_factura_bts1_rd(proy_kwh, cfg_tarifa)
costo_prom_kwh = (costo_actual_rd / kwh_ede) if kwh_ede > 0 else 0.0

if proy_kwh <= umbral_bts1:
    escenario_sin_guardian = max(umbral_bts1 + 15.0, proy_kwh * 1.15)
    ahorro_rd = max(0.0, calcular_factura_bts1_rd(escenario_sin_guardian, cfg_tarifa) - costo_proy_rd)
else:
    ahorro_rd = max(0.0, costo_proy_rd - calcular_factura_bts1_rd(umbral_bts1 - 15.0, cfg_tarifa))


# ==================== BANNER SUPERIOR REUTILIZABLE ====================
def renderizar_banner_estado() -> None:
    if aviso_conexion:
        st.info(aviso_conexion)

    if equipo_offline:
        clase, icono = "status-offline", "📡"
        texto = (
            f"EQUIPO SIN CONEXIÓN ({st.session_state['device_id']}) · "
            f"Último reporte {formatear_antiguedad(segundos_antiguedad)} — Controles remotos pausados"
        )
    elif falla_neutro:
        clase, icono = "status-danger", "🚨"
        texto = f"ALERTA CRÍTICA: POSIBLE NEUTRO FLOTANTE (ΔV = {dif_v:.1f} V) | CORTE GENERAL ACTIVO"
    elif falla_volt:
        clase, icono = "status-danger", "🚨"
        texto = f"PROTECCIÓN DE VOLTAJE ACTIVA | L1: {v_l1:.1f}V · L2: {v_l2:.1f}V"
    elif falla_motor:
        clase, icono = "status-danger", "🚨"
        texto = f"PROTECCIÓN DE SOBRECORRIENTE EN CIRCUITO K3 ACTIVA | L1: {v_l1:.1f}V · L2: {v_l2:.1f}V"
    elif falla_temp:
        clase, icono = "status-danger", "🌡️"
        texto = f"ALERTA TÉRMICA EN GABINETE ({temp_gabinete_c:.1f} °C ≥ {temp_alerta_c:.0f} °C) | Revisar ventilación"
    elif fuente_actual == "INVERSOR":
        clase, icono = "status-warn", "🔋"
        texto = f"MODO INVERSOR ACTIVO · CARGAS PESADAS PAUSADAS | L1: {v_l1:.1f}V · L2: {v_l2:.1f}V"
    elif kwh_ede >= umbral_bts1 or proy_kwh > umbral_bts1:
        clase, icono = "status-warn", "⚠️"
        texto = f"CONECTADO A RED EDE · RIESGO UMBRAL {umbral_bts1:.0f} kWh | L1: {v_l1:.1f}V · L2: {v_l2:.1f}V"
    else:
        clase, icono = "status-ok", "✅"
        texto = f"CONECTADO A RED EDE | L1: {v_l1:.1f}V · L2: {v_l2:.1f}V"

    if usando_datos_vivos:
        latido = "🔴 Offline" if equipo_offline else f"🟢 En línea ({formatear_antiguedad(segundos_antiguedad)})"
        pill = f"{latido} · 🕒 {ts_lectura_txt}"
    else:
        pill = f"🧪 Simulador · 🕒 {ts_lectura_txt}"

    st.markdown(
        limpiar_html(
            f"""
            <div class="status-banner {clase}">
                <span>{icono} &nbsp;{texto}</span>
                <span class="status-pill">{pill}</span>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )


# ==================== ACCIÓN DE TOGGLE DE CONTACTORES ====================
def actualizar_contactor(canal: int, nuevo_valor: bool) -> None:
    if usando_datos_vivos and cliente_sb is not None:
        payload = {
            "modo_automatico": False,
            f"rele_{canal}_objetivo": bool(nuevo_valor),
        }
        if enviar_comando_supabase(cliente_sb, st.session_state["device_id"], payload):
            st.toast(f"Comando enviado a Relé K{canal}: {'ENCENDIDO' if nuevo_valor else 'APAGADO'}")
    else:
        st.session_state["modo_automatico"] = False
        st.session_state[f"manual_k{canal}"] = bool(nuevo_valor)
        st.toast(f"Relé K{canal} cambiado a {'ENCENDIDO' if nuevo_valor else 'APAGADO'} (Control Manual)")


# ==================== COMPONENTE REUTILIZABLE: CONTROL DE CIRCUITOS ====================
def renderizar_bloque_control_circuitos(key_prefix: str = "panel") -> None:
    """Tarjeta interactiva de encendido/apagado de contactores K1–K4 y Modo Automático."""
    with st.container(border=True):
        h_col1, h_col2 = st.columns([1.15, 1.15])
        with h_col1:
            st.markdown("### Control de Circuitos")
            st.caption("Enciende o apaga cada contactor desde tu teléfono u ordenador.")
        with h_col2:
            modo_auto_actual = (
                bool(config_reles.get("modo_automatico", True))
                if (usando_datos_vivos and config_reles is not None)
                else bool(st.session_state["modo_automatico"])
            )
            nuevo_auto = st.toggle(
                "Modo Automático",
                value=modo_auto_actual,
                disabled=equipo_offline,
                key=f"toggle_modo_auto_{key_prefix}",
            )
            if nuevo_auto != modo_auto_actual:
                if usando_datos_vivos and cliente_sb is not None:
                    enviar_comando_supabase(
                        cliente_sb, st.session_state["device_id"], {"modo_automatico": nuevo_auto}
                    )
                else:
                    st.session_state["modo_automatico"] = nuevo_auto
                    if not nuevo_auto:
                        st.session_state["manual_k1"] = bool(lectura["estado_rele_1"])
                        st.session_state["manual_k2"] = bool(lectura["estado_rele_2"])
                        st.session_state["manual_k3"] = bool(lectura["estado_rele_3"])
                        st.session_state["manual_k4"] = bool(lectura["estado_rele_4"])
                st.rerun()

        if equipo_offline:
            st.warning("Equipo sin reporte reciente. Los interruptores se reactivarán al recuperar conexión.")

        st.divider()

        bloqueo_gral = falla_volt or falla_neutro or equipo_offline

        def _es_pendiente(canal_num: int, estado_tel: bool) -> bool:
            if not (usando_datos_vivos and config_reles is not None and not modo_auto_actual):
                return False
            obj = config_reles.get(f"rele_{canal_num}_objetivo")
            return (obj is not None) and (bool(obj) != bool(estado_tel))

        circuitos = [
            {
                "canal": 1,
                "nombre": st.session_state["nombre_k1"],
                "estado": bool(lectura.get("estado_rele_1", True)),
                "bloqueado": bloqueo_gral,
                "pendiente": _es_pendiente(1, bool(lectura.get("estado_rele_1", True))),
                "sub_on": "Guardián Activo · Encendido" if modo_auto_actual else "Manual · Encendido",
                "sub_off": (
                    "Pausado por Protección / Inversor"
                    if (modo_auto_actual and (fuente_actual == "INVERSOR" or kwh_ede >= umbral_bts1))
                    else "Apagado"
                ),
            },
            {
                "canal": 2,
                "nombre": st.session_state["nombre_k2"],
                "estado": bool(lectura.get("estado_rele_2", True)),
                "bloqueado": bloqueo_gral,
                "pendiente": _es_pendiente(2, bool(lectura.get("estado_rele_2", True))),
                "sub_on": "Ciclado Térmico · Encendido" if modo_auto_actual else "Manual · Encendido",
                "sub_off": "Ciclado Térmico · En pausa" if modo_auto_actual else "Apagado",
            },
            {
                "canal": 3,
                "nombre": st.session_state["nombre_k3"],
                "estado": bool(lectura.get("estado_rele_3", True)),
                "bloqueado": bloqueo_gral or falla_motor,
                "pendiente": _es_pendiente(3, bool(lectura.get("estado_rele_3", True))),
                "sub_on": "Guardián Activo · Encendido" if modo_auto_actual else "Manual · Encendido",
                "sub_off": "BLOQUEADO · Sobrecorriente" if falla_motor else "Apagado",
                "es_falla": falla_motor,
            },
            {
                "canal": 4,
                "nombre": st.session_state["nombre_k4"],
                "estado": bool(lectura.get("estado_rele_4", True)),
                "bloqueado": bloqueo_gral,
                "pendiente": _es_pendiente(4, bool(lectura.get("estado_rele_4", True))),
                "sub_on": "Cerrado · Protección Voltaje/Neutro OK",
                "sub_off": "ABIERTO POR FALLA CRÍTICA" if (falla_volt or falla_neutro) else "Abierto manualmente",
                "es_falla": falla_volt or falla_neutro,
            },
        ]

        for idx, circ in enumerate(circuitos):
            c_txt, c_tog = st.columns([3.2, 1.0])
            es_falla = circ.get("es_falla", False)
            sub_texto = circ["sub_on"] if circ["estado"] else circ["sub_off"]
            clase_sub = (
                "circuit-sub-fault"
                if es_falla
                else ("circuit-sub-on" if circ["estado"] else "circuit-sub-off")
            )
            badge_pend = '<span class="badge-pending">⏳ Aplicando...</span>' if circ["pendiente"] else ""
            with c_txt:
                st.markdown(
                    f'<div class="circuit-title">{circ["nombre"]}{badge_pend}</div>'
                    f'<div class="{clase_sub}">{sub_texto}</div>',
                    unsafe_allow_html=True,
                )
            with c_tog:
                val_tog = st.toggle(
                    f"K{circ['canal']}",
                    value=circ["estado"],
                    disabled=circ["bloqueado"],
                    key=f"tog_circuito_{key_prefix}_k{circ['canal']}",
                    label_visibility="collapsed",
                )
                if val_tog != circ["estado"] and not circ["bloqueado"]:
                    actualizar_contactor(circ["canal"], val_tog)
                    st.rerun()
            if idx < len(circuitos) - 1:
                st.markdown("<hr style='margin:8px 0; border-color:#F1F5F9;'>", unsafe_allow_html=True)

        if falla_motor:
            st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
            rearme_pend = bool(usando_datos_vivos and config_reles and config_reles.get("reset_falla_motor_solicitado"))
            if rearme_pend:
                st.info("⏳ Rearme de circuito K3 solicitado. Esperando confirmación del ESP32-S3...")
            elif st.button(
                "🔄 Rearmar Protección de Sobrecorriente (K3)",
                type="primary",
                disabled=equipo_offline,
                key=f"btn_rearme_motor_{key_prefix}",
                use_container_width=True,
            ):
                if usando_datos_vivos and cliente_sb is not None:
                    enviar_comando_supabase(
                        cliente_sb, st.session_state["device_id"], {"reset_falla_motor_solicitado": True}
                    )
                else:
                    st.session_state["motor_falla_latched"] = False
                    st.session_state["sim_i_motor"] = 12.0
                st.success("Solicitud de rearme enviada.")
                st.rerun()


# ==================== VISTA 1: PANEL PRINCIPAL (MEDIDOR + FACTURACIÓN ARRIBA · CALIDAD ABAJO A LO LARGO) ====================
def vista_panel_principal() -> None:
    renderizar_banner_estado()

    modo_dial = st.session_state.get("modo_dial", "proyeccion")
    if modo_dial not in ("proyeccion", "acumulado", "sobre_700"):
        modo_dial = "proyeccion"
        st.session_state["modo_dial"] = "proyeccion"

    # ==================== BLOQUE SUPERIOR (ANCHO COMPLETO): MEDIDOR + FACTURACIÓN Y AHORRO ====================
    with st.container(border=True):
        st.markdown('<div class="dial-selector-hint">Selecciona la vista del medidor</div>', unsafe_allow_html=True)

        b_col1, b_col2, b_col3 = st.columns([1.0, 1.0, 1.28], gap="small")
        with b_col1:
            if st.button(
                "📈 Proyección de Cierre",
                key="btn_dial_proyeccion",
                type="primary" if modo_dial == "proyeccion" else "secondary",
                use_container_width=True,
            ):
                st.session_state["modo_dial"] = "proyeccion"
                st.rerun()
        with b_col2:
            if st.button(
                "⚡ Consumo Acumulado",
                key="btn_dial_acumulado",
                type="primary" if modo_dial == "acumulado" else "secondary",
                use_container_width=True,
            ):
                st.session_state["modo_dial"] = "acumulado"
                st.rerun()
        with b_col3:
            if st.button(
                f"🚨 Proyección > {umbral_bts1:.0f} kWh (Sin Subsidio)",
                key="btn_dial_sobre_700",
                type="primary" if modo_dial == "sobre_700" else "secondary",
                use_container_width=True,
            ):
                st.session_state["modo_dial"] = "sobre_700"
                st.rerun()

        # Lógica de datos de la gráfica (sin tocar generar_svg_velocimetro)
        min_sobre = int(umbral_bts1) + 1
        max_sobre = max(850, min_sobre + 149)
        valor_banner_ahorro = ahorro_rd
        en_riesgo_banner = proy_kwh > umbral_bts1

        if modo_dial == "acumulado":
            sub_pie = f"Proyección mensual estimada: {proy_kwh:.0f} kWh"
            svg_html = generar_svg_velocimetro(
                kwh_ede,
                "Consumo Acumulado",
                "del Ciclo (kWh)",
                sub_pie,
            )
            kpi_html = f"""
            <div class="kpi-hero-box">
              <div class="kpi-hero-label">Consumo Acumulado Actual</div>
              <div class="kpi-hero-value">RD$ {costo_actual_rd:,.2f}</div>
              <div class="kpi-hero-sub">{kwh_ede:.1f} kWh acumulados · Precio promedio: RD$ {costo_prom_kwh:.2f}/kWh</div>
            </div>
            """
            mostrar_slider_sobre700 = False
            nota_sobre700 = None
            desglose_activo = desglose_actual
            titulo_desglose = f"Consumo acumulado ({kwh_ede:.1f} kWh)"
            total_desglose = costo_actual_rd
            kwh_desglose = kwh_ede

        elif modo_dial == "sobre_700":
            if proy_kwh > umbral_bts1:
                kwh_alta = proy_kwh
                sub_pie = f"Proyección real sobre {umbral_bts1:.0f} kWh · Sin subsidio BTS1"
                mostrar_slider_sobre700 = False
                nota_sobre700 = f"Mostrando tu proyección actual ({kwh_alta:.0f} kWh), que supera los {umbral_bts1:.0f} kWh."
            else:
                val_guardado = int(st.session_state.get("sim_sobre_700_kwh", min(max_sobre, int(umbral_bts1) + 50)))
                val_guardado = max(min_sobre, min(max_sobre, val_guardado))
                st.session_state["sim_sobre_700_kwh"] = val_guardado
                kwh_alta = float(val_guardado)
                sub_pie = f"Escenario > {umbral_bts1:.0f} kWh · Sin subsidio BTS1"
                mostrar_slider_sobre700 = True
                nota_sobre700 = (
                    f"Escenario simulado: +{kwh_alta - umbral_bts1:.0f} kWh sobre el límite "
                    f"(tu proyección actual es {proy_kwh:.0f} kWh)."
                )

            costo_alta_rd, desglose_alta = desglosar_factura_bts1_rd(kwh_alta, cfg_tarifa)
            costo_prom_alta = (costo_alta_rd / kwh_alta) if kwh_alta > 0 else 0.0
            costo_en_limite = calcular_factura_bts1_rd(umbral_bts1, cfg_tarifa)
            sobrecosto_rd = max(0.0, costo_alta_rd - costo_en_limite)
            desglose_activo = desglose_alta
            titulo_desglose = f"Escenario > {umbral_bts1:.0f} kWh ({kwh_alta:.1f} kWh)"
            total_desglose = costo_alta_rd
            kwh_desglose = kwh_alta

            svg_html = generar_svg_velocimetro(
                kwh_alta,
                f"Proyección > {umbral_bts1:.0f} kWh",
                "Sin Subsidio (kWh)",
                sub_pie,
            )
            kpi_html = f"""
            <div class="kpi-hero-box highlight-danger">
              <div class="kpi-hero-label">Factura Proyectada (&gt; {umbral_bts1:.0f} kWh · Sin Subsidio)</div>
              <div class="kpi-hero-value">RD$ {costo_alta_rd:,.2f}</div>
              <div class="kpi-hero-sub">{kwh_alta:.1f} kWh · Prom: RD$ {costo_prom_alta:.2f}/kWh · +RD$ {sobrecosto_rd:,.2f} vs. límite de {umbral_bts1:.0f} kWh</div>
            </div>
            """
            valor_banner_ahorro = sobrecosto_rd
            en_riesgo_banner = True

        else:  # "proyeccion"
            sub_pie = f"Límite subsidiado BTS1: {umbral_bts1:.0f} kWh · Restan {max(0.0, umbral_bts1 - kwh_ede):.1f} kWh"
            svg_html = generar_svg_velocimetro(
                proy_kwh,
                "Proyección de Cierre",
                "de Mes (kWh)",
                sub_pie,
            )
            clase_proy = "highlight-ok" if proy_kwh <= umbral_bts1 else "highlight-danger"
            sub_proy = (
                f"Subsidio BTS-1 a salvo · Promedio proyectado: RD$ {(costo_proy_rd / proy_kwh) if proy_kwh > 0 else 0.0:.2f}/kWh"
                if proy_kwh <= umbral_bts1
                else f"Supera los {umbral_bts1:.0f} kWh · Sin subsidio BTS-1"
            )
            kpi_html = f"""
            <div class="kpi-hero-box {clase_proy}">
              <div class="kpi-hero-label">Factura Proyectada de Cierre de Mes</div>
              <div class="kpi-hero-value">RD$ {costo_proy_rd:,.2f}</div>
              <div class="kpi-hero-sub">{sub_proy}</div>
            </div>
            """
            mostrar_slider_sobre700 = False
            nota_sobre700 = None
            desglose_activo = desglose_proy
            titulo_desglose = f"Proyección mensual ({proy_kwh:.1f} kWh)"
            total_desglose = costo_proy_rd
            kwh_desglose = proy_kwh

        # Velocímetro ampliado y centrado
        st.markdown(f'<div class="gauge-hero-wrap">{svg_html}</div>', unsafe_allow_html=True)

        # Facturación y Ahorro Estimado justo debajo del gráfico (como al inicio)
        st.markdown(limpiar_html(kpi_html), unsafe_allow_html=True)

        if desglose_activo:
            prom_activo = (total_desglose / kwh_desglose) if kwh_desglose > 0 else 0.0
            with st.expander(f"🧾 Ver desglose del cálculo — {titulo_desglose}", expanded=False):
                df_desg = pd.DataFrame(desglose_activo)
                st.dataframe(
                    df_desg,
                    use_container_width=True,
                    hide_index=True,
                    column_config={
                        "kWh aplicados": st.column_config.NumberColumn(format="%.2f"),
                        "Tarifa (RD$/kWh)": st.column_config.NumberColumn(format="RD$ %.2f"),
                        "Subtotal (RD$)": st.column_config.NumberColumn(format="RD$ %.2f"),
                    },
                )
                st.caption(
                    f"Total: **RD$ {total_desglose:,.2f}** ÷ **{kwh_desglose:.1f} kWh** = "
                    f"precio promedio ponderado de **RD$ {prom_activo:.2f}/kWh**."
                )

        if modo_dial == "sobre_700":
            if nota_sobre700:
                st.markdown(limpiar_html(f'<div class="sobre700-note">{nota_sobre700}</div>'), unsafe_allow_html=True)
            if mostrar_slider_sobre700:
                st.slider(
                    f"Ajustar escenario (> {umbral_bts1:.0f} kWh)",
                    min_value=min_sobre,
                    max_value=max_sobre,
                    step=1,
                    key="sim_sobre_700_kwh",
                )

        if not en_riesgo_banner:
            st.markdown(
                limpiar_html(
                    f"""
                    <div class="savings-banner-wide savings-ok">
                      <span style="font-size:1.45rem;">💰</span>
                      <span><strong>Ahorro Estimado: RD$ {valor_banner_ahorro:,.2f}</strong> — Evitando el salto tarifario de los {umbral_bts1:.0f} kWh</span>
                    </div>
                    """
                ),
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                limpiar_html(
                    f"""
                    <div class="savings-banner-wide savings-risk">
                      <span style="font-size:1.45rem;">⚠️</span>
                      <span><strong>Ahorro Potencial: RD$ {valor_banner_ahorro:,.2f}</strong> — Desconectando cargas no esenciales para cerrar bajo {umbral_bts1:.0f} kWh</span>
                    </div>
                    """
                ),
                unsafe_allow_html=True,
            )

    # ==================== BLOQUE INFERIOR (A LO LARGO): CALIDAD DE ENERGÍA Y FUENTE ACTIVA ====================
    with st.container(border=True):
        st.markdown(
            limpiar_html(
                """
                <div class="pq-wide-header">
                    <div>
                        <div class="pq-wide-title">⚡ Calidad de Energía y Fuente Activa</div>
                        <div class="pq-wide-sub">Monitoreo en tiempo real del suministro bifásico (120/240 V · 60 Hz) y estado del gabinete</div>
                    </div>
                </div>
                """
            ),
            unsafe_allow_html=True,
        )

        # Indicador luminoso intermitente: Red EDE vs. Inversor
        if equipo_offline:
            cls_box_ede, cls_bulb_ede, sub_ede = "offline", "err-on", "Sin reporte"
            cls_box_inv, cls_bulb_inv, sub_inv = "inactive", "off", "Sin datos"
        elif fuente_actual == "EDE":
            cls_box_ede, cls_bulb_ede, sub_ede = "active-ede", "ede-on", "ENCENDIDA · Red Comercial 60 Hz"
            cls_box_inv, cls_bulb_inv, sub_inv = "inactive", "off", "En espera (Standby)"
        else:
            cls_box_ede, cls_bulb_ede, sub_ede = "inactive", "off", "Sin suministro EDE"
            sub_inv_extra = f" · {kwh_inv:.1f} kWh servidos" if kwh_inv > 0 else " · Respaldo por baterías"
            cls_box_inv, cls_bulb_inv, sub_inv = "active-inv", "inv-on", f"ACTIVO{sub_inv_extra}"

        # Cálculos clave de calidad de energía para el usuario
        v_min_ph = min(v_l1, v_l2)
        v_max_ph = max(v_l1, v_l2)
        if v_min_ph < 95.0:
            pq_v_cls, pq_v_bcls, pq_v_btxt = "pq-err", "err", "Voltaje Bajo"
        elif v_max_ph > 135.0:
            pq_v_cls, pq_v_bcls, pq_v_btxt = "pq-err", "err", "Sobretensión"
        elif v_min_ph < 108.0 or v_max_ph > 128.0:
            pq_v_cls, pq_v_bcls, pq_v_btxt = "pq-warn", "warn", "Precaución"
        else:
            pq_v_cls, pq_v_bcls, pq_v_btxt = "", "ok", "Estable"

        if falla_neutro:
            pq_n_cls, pq_n_bcls, pq_n_btxt = "pq-err", "err", "Neutro Flotante"
        elif dif_v > 10.0:
            pq_n_cls, pq_n_bcls, pq_n_btxt = "pq-warn", "warn", "Revisar ΔV"
        else:
            pq_n_cls, pq_n_bcls, pq_n_btxt = "", "ok", "Estable"

        if falla_desb:
            pq_d_cls, pq_d_bcls, pq_d_btxt = "pq-warn", "warn", "Desbalanceado"
        else:
            pq_d_cls, pq_d_bcls, pq_d_btxt = "", "ok", "Balance OK"

        s_aparente_kva = ((v_l1 * i_l1) + (v_l2 * i_l2)) / 1000.0
        if fp_prom >= 0.90:
            pq_fp_cls, pq_fp_bcls, pq_fp_btxt = "", "ok", "Óptimo"
        elif fp_prom >= 0.80:
            pq_fp_cls, pq_fp_bcls, pq_fp_btxt = "pq-warn", "warn", "Aceptable"
        else:
            pq_fp_cls, pq_fp_bcls, pq_fp_btxt = "pq-err", "err", "FP Bajo"

        if temp_gabinete_c is None:
            txt_temp = "Sin sensor DS18B20"
            badge_temp = '<span class="badge-warn">N/D</span>'
        else:
            txt_temp = f"{temp_gabinete_c:.1f} °C (límite {temp_alerta_c:.0f} °C)"
            badge_temp = '<span class="badge-err">Sobrecalentamiento</span>' if falla_temp else '<span class="badge-ok">Normal</span>'

        cls_g = "led-green-on" if led_verde_on else "led-off"
        cls_a = "led-amber-on" if led_ambar_on else "led-off"
        cls_r = "led-red-on" if led_rojo_on else "led-off"

        st.markdown(
            limpiar_html(
                f"""
                <div class="source-lamp-grid">
                    <div class="source-lamp-box {cls_box_ede}">
                        <span class="source-bulb {cls_bulb_ede}"></span>
                        <div class="source-lamp-text">
                            <div class="source-lamp-title">⚡ RED EDE</div>
                            <div class="source-lamp-sub">{sub_ede}</div>
                        </div>
                    </div>
                    <div class="source-lamp-box {cls_box_inv}">
                        <span class="source-bulb {cls_bulb_inv}"></span>
                        <div class="source-lamp-text">
                            <div class="source-lamp-title">🔋 INVERSOR</div>
                            <div class="source-lamp-sub">{sub_inv}</div>
                        </div>
                    </div>
                </div>
                <div class="pq-grid">
                    <div class="pq-card {pq_v_cls}">
                        <div class="pq-top">
                            <span class="pq-lbl">Tensión L1 / L2</span>
                            <span class="pq-badge {pq_v_bcls}">{pq_v_btxt}</span>
                        </div>
                        <div class="pq-val">{v_l1:.1f} / {v_l2:.1f} V</div>
                        <div class="pq-sub">Rango seguro: 95 – 135 V</div>
                    </div>
                    <div class="pq-card {pq_n_cls}">
                        <div class="pq-top">
                            <span class="pq-lbl">Neutro y ΔV</span>
                            <span class="pq-badge {pq_n_bcls}">{pq_n_btxt}</span>
                        </div>
                        <div class="pq-val">ΔV {dif_v:.1f} V · I<sub>N</sub> {i_neutro:.1f} A</div>
                        <div class="pq-sub">Asimetría máx.: 18 V</div>
                    </div>
                    <div class="pq-card {pq_d_cls}">
                        <div class="pq-top">
                            <span class="pq-lbl">Balance Fases</span>
                            <span class="pq-badge {pq_d_bcls}">{pq_d_btxt}</span>
                        </div>
                        <div class="pq-val">{desb_pct:.1f}% desbalance</div>
                        <div class="pq-sub">L1: {i_l1:.1f} A · L2: {i_l2:.1f} A</div>
                    </div>
                    <div class="pq-card {pq_fp_cls}">
                        <div class="pq-top">
                            <span class="pq-lbl">Carga y FP</span>
                            <span class="pq-badge {pq_fp_bcls}">{pq_fp_btxt}</span>
                        </div>
                        <div class="pq-val">{pot_kw:.2f} kW · FP {fp_prom:.2f}</div>
                        <div class="pq-sub">Aparente: {s_aparente_kva:.2f} kVA</div>
                    </div>
                </div>
                <div class="pq-footer-bar">
                    <div class="pq-footer-temp">
                        <span><strong>🌡️ Gabinete (J3)</strong> · {txt_temp}</span>
                        {badge_temp}
                    </div>
                    <div class="led-group">
                        <span class="led-item"><span class="led-dot {cls_g}"></span>Verde</span>
                        <span class="led-item"><span class="led-dot {cls_a}"></span>Ámbar</span>
                        <span class="led-item"><span class="led-dot {cls_r}"></span>Rojo</span>
                        <span class="code-status-pill">{codigo_estado_actual}</span>
                    </div>
                </div>
                """
            ),
            unsafe_allow_html=True,
        )


# ==================== VISTA 1B: HISTORIAL Y HÁBITOS DE CONSUMO ====================
def vista_historial_habitos() -> None:
    renderizar_banner_estado()
    st.subheader("📈 Historial y Hábitos de Consumo")

    df_diario = None
    lectura_medidor = None
    origen_hist = "demo"

    if usando_datos_vivos and cliente_sb is not None:
        df_live, lect_live, origen_hist = leer_historial_diario_supabase(cliente_sb, st.session_state["device_id"])
        if df_live is not None and not df_live.empty:
            df_diario = df_live
            lectura_medidor = lect_live

    if df_diario is None:
        df_diario = _construir_df_diario(HISTORIAL_DIARIO_DEMO)
        lectura_medidor = 17159.0
        origen_hist = "demo"

    metricas = calcular_metricas_habitos(df_diario)
    fecha_ini_txt = _formatear_fecha_es(df_diario["fecha"].iloc[0].to_pydatetime())
    fecha_fin_txt = _formatear_fecha_es(df_diario["fecha"].iloc[-1].to_pydatetime())
    ultima_fila = df_diario.iloc[-1]
    ultimo_dia_txt = f"{ultima_fila['dia_nombre']} {ultima_fila['fecha'].day:02d}"

    if origen_hist == "consumo_diario":
        st.markdown(
            f'<span class="source-pill-live">🟢 Historial 24/7 (tabla consumo_diario · UTC-4 RD) · {fecha_ini_txt} al {fecha_fin_txt}</span>',
            unsafe_allow_html=True,
        )
        texto_ultima = f"Última Lectura del {ultimo_dia_txt} — {lectura_medidor:,.2f} kWh (ciclo EDE)"
    elif origen_hist == "telemetria":
        st.markdown(
            f'<span class="source-pill-live">🟢 Agrupado desde telemetria (UTC-4 RD) · {fecha_ini_txt} al {fecha_fin_txt}</span>',
            unsafe_allow_html=True,
        )
        texto_ultima = f"Última Lectura del {ultimo_dia_txt} — {lectura_medidor:,.2f} kWh (ciclo EDE)"
    else:
        st.markdown(
            f'<span class="source-pill-demo">📊 Serie de ejemplo (31 días) · {fecha_ini_txt} al {fecha_fin_txt}</span>',
            unsafe_allow_html=True,
        )
        texto_ultima = f"Última Lectura del {ultimo_dia_txt} — {lectura_medidor:,.0f} kWh (ejemplo)"

    # ---- FILA SUPERIOR: HÁBITOS DE CONSUMO (IZQ) + RESUMEN Y DESGLOSE (DER) ----
    col_hab, col_res = st.columns([1.0, 1.08], gap="large")

    with col_hab:
        with st.container(border=True):
            st.markdown('<h4 class="card-title-center">Hábitos de Consumo</h4>', unsafe_allow_html=True)
            st.markdown(
                generar_svg_habitos_consumo(
                    metricas["max_kwh"],
                    metricas["prom_lv"],
                    metricas["prom_sd"],
                    metricas["prom_general"],
                ),
                unsafe_allow_html=True,
            )
            leyenda_html = (
                f'<div class="habitos-legend">'
                f'<div class="habitos-legend-row">'
                f'<span class="habitos-legend-left"><span class="habitos-dot" style="background:#6CE0B3;"></span>Máximo consumo de energía diaria</span>'
                f'<span class="habitos-val">{metricas["max_kwh"]:.0f} kWh <span style="color:#64748B; font-weight:500;">({metricas["max_label"]})</span></span>'
                f'</div>'
                f'<div class="habitos-legend-row">'
                f'<span class="habitos-legend-left"><span class="habitos-dot" style="background:#FB8497;"></span>Promedio de consumo de lunes a viernes</span>'
                f'<span class="habitos-val">{metricas["prom_lv"]:.0f} kWh</span>'
                f'</div>'
                f'<div class="habitos-legend-row">'
                f'<span class="habitos-legend-left"><span class="habitos-dot" style="background:#6A70BC;"></span>Promedio de consumo sábados y domingos</span>'
                f'<span class="habitos-val">{metricas["prom_sd"]:.0f} kWh</span>'
                f'</div>'
                f'<div class="habitos-legend-row">'
                f'<span class="habitos-legend-left"><span class="habitos-dot" style="background:#2C4B93;"></span>Promedio de consumo diario general</span>'
                f'<span class="habitos-val">{metricas["prom_general"]:.0f} kWh</span>'
                f'</div>'
                f'</div>'
                f'<div class="habitos-footer">{texto_ultima}</div>'
            )
            st.markdown(limpiar_html(leyenda_html), unsafe_allow_html=True)

    with col_res:
        with st.container(border=True):
            st.markdown('<h4 class="card-title-center">Resumen del Período</h4>', unsafe_allow_html=True)
            costo_periodo_rd = calcular_factura_bts1_rd(metricas["total_kwh"], cfg_tarifa)
            proy_30_dias = metricas["prom_general"] * 30.0
            diff_lv_sd = metricas["prom_lv"] - metricas["prom_sd"]
            pct_lv_sd = ((diff_lv_sd / metricas["prom_sd"]) * 100.0) if metricas["prom_sd"] > 0 else 0.0
            eti_diff = f"+{diff_lv_sd:.1f} kWh" if diff_lv_sd >= 0 else f"{diff_lv_sd:.1f} kWh"
            sub_diff = f"Lun–Vie {abs(pct_lv_sd):.0f}% {'mayor' if diff_lv_sd >= 0 else 'menor'}"

            st.markdown(
                limpiar_html(
                    f"""
                    <div class="habitos-kpi-2x2">
                      <div class="grid-tile">
                        <div class="grid-tile-label">Consumo Total ({metricas["n_dias"]} días)</div>
                        <div class="grid-tile-val">{metricas["total_kwh"]:,.0f} kWh</div>
                        <div class="grid-tile-sub">Est. {cfg_tarifa["distribuidora_activa"]}: RD$ {costo_periodo_rd:,.2f}</div>
                      </div>
                      <div class="grid-tile">
                        <div class="grid-tile-label">Día Pico de Consumo</div>
                        <div class="grid-tile-val">{metricas["max_kwh"]:.0f} kWh</div>
                        <div class="grid-tile-sub">{metricas["max_fecha"]}</div>
                      </div>
                      <div class="grid-tile">
                        <div class="grid-tile-label">Diferencia Semanal</div>
                        <div class="grid-tile-val">{eti_diff}</div>
                        <div class="grid-tile-sub">{sub_diff}</div>
                      </div>
                      <div class="grid-tile">
                        <div class="grid-tile-label">Proyección a 30 días</div>
                        <div class="grid-tile-val">{proy_30_dias:,.0f} kWh</div>
                        <div class="grid-tile-sub">Límite BTS-1: {umbral_bts1:.0f} kWh</div>
                      </div>
                    </div>
                    """
                ),
                unsafe_allow_html=True,
            )

            st.markdown('<h4 class="card-title-center">Desglose por Categoría</h4>', unsafe_allow_html=True)
            total_k = max(0.01, metricas["total_kwh"])
            filas_cat = []
            for clave_cat in ("diario", "fin_de_semana", "ultima_factura", "prorrateado", "cambio_medidor"):
                sub = df_diario[df_diario["tipo"] == clave_cat]
                if not sub.empty:
                    suma_c = float(sub["kwh"].sum())
                    filas_cat.append({
                        "Categoría": CATEGORIAS_HISTORIAL[clave_cat]["label"],
                        "Días": int(len(sub)),
                        "Total (kWh)": round(suma_c, 1),
                        "% del Total": f"{(suma_c / total_k) * 100.0:.1f}%",
                    })
            st.dataframe(pd.DataFrame(filas_cat), use_container_width=True, hide_index=True)

            if proy_30_dias > umbral_bts1:
                st.warning(
                    f"Al ritmo diario actual (**{metricas['prom_general']:.1f} kWh/día**), "
                    f"30 días suman **{proy_30_dias:.0f} kWh**, superando tu límite de **{umbral_bts1:.0f} kWh**. "
                    f"Mantener el promedio bajo **{umbral_bts1 / 30.0:.1f} kWh/día** ayuda a conservar el subsidio."
                )
            elif diff_lv_sd > 3.0:
                st.info(
                    f"Tu mayor consumo se concentra **de lunes a viernes** ({metricas['prom_lv']:.1f} vs. "
                    f"{metricas['prom_sd']:.1f} kWh/día en fin de semana). Revisar cargas diurnas o aires entre semana "
                    "ofrece el mayor margen de ahorro."
                )
            else:
                st.success(
                    f"Tu consumo diario (**{metricas['prom_general']:.1f} kWh/día**) se mantiene equilibrado y "
                    f"proyecta cerrar dentro del límite de **{umbral_bts1:.0f} kWh**."
                )

    # ---- FILA INFERIOR: HISTÓRICO DE CONSUMO DIARIO DE ENERGÍA (kWh) ----
    with st.container(border=True):
        hf1, hf2 = st.columns([2.2, 1.0])
        with hf1:
            st.markdown(f"#### Histórico de Consumo Diario de Energía (kWh) del {fecha_ini_txt} al {fecha_fin_txt}")
        with hf2:
            filtro_dias = st.selectbox(
                "Filtrar días",
                ["Todos los días", "Solo Lunes a Viernes", "Solo Fines de Semana"],
                index=0,
                label_visibility="collapsed",
                key="sel_filtro_hist_dias",
            )

        if filtro_dias == "Solo Lunes a Viernes":
            df_plot = df_diario[~df_diario["es_fin_de_semana"]].copy()
        elif filtro_dias == "Solo Fines de Semana":
            df_plot = df_diario[df_diario["es_fin_de_semana"]].copy()
        else:
            df_plot = df_diario.copy()

        y_max_val = float(df_plot["kwh"].max()) if not df_plot.empty else 30.0
        dtick_y = 5.0 if y_max_val <= 50 else (10.0 if y_max_val <= 120 else 20.0)
        y_top = math.ceil((y_max_val + dtick_y * 1.15) / dtick_y) * dtick_y

        prom_ref = metricas["prom_general"] if metricas["prom_general"] > 0 else 1.0
        hover_texts = [
            (
                f"<b>{r['dia_nombre']} {r['fecha'].day:02d} {MESES_ES[r['fecha'].month]} {r['fecha'].year}</b>"
                f"<br>Consumo: <b>{r['kwh']:.1f} kWh</b>"
                f"<br>Tipo: {r['tipo_label']}"
                f"<br>vs. promedio diario: {((r['kwh'] - prom_ref) / prom_ref) * 100.0:+.1f}%"
            )
            for _, r in df_plot.iterrows()
        ]

        fig_hist = go.Figure(
            data=[
                go.Bar(
                    x=df_plot["etiqueta"],
                    y=df_plot["kwh"],
                    marker=dict(
                        color=df_plot["color"],
                        line=dict(color=df_plot["border_color"], width=1.6),
                    ),
                    text=[f"{v:.0f}" if float(v).is_integer() else f"{v:.1f}" for v in df_plot["kwh"]],
                    textposition="outside",
                    textfont=dict(size=10, color="#1E293B"),
                    hovertext=hover_texts,
                    hoverinfo="text",
                )
            ]
        )
        fig_hist.update_layout(
            height=360,
            bargap=0.24,
            margin=dict(l=18, r=14, t=22, b=62),
            yaxis=dict(
                range=[0, y_top],
                dtick=dtick_y,
                showgrid=True,
                gridcolor="#E2E8F0",
                griddash="dot",
                zeroline=True,
                zerolinecolor="#CBD5E1",
                tickfont=dict(size=11, color="#64748B"),
            ),
            xaxis=dict(
                type="category",
                tickangle=-90,
                tickfont=dict(size=10.5, color="#475569"),
                showgrid=False,
            ),
            plot_bgcolor="rgba(0,0,0,0)",
            paper_bgcolor="rgba(0,0,0,0)",
        )
        try:
            fig_hist.update_layout(barcornerradius=6)
        except (ValueError, TypeError):
            pass
        st.plotly_chart(fig_hist, use_container_width=True)

        # Leyenda exacta de 5 categorías idéntica a la imagen de referencia
        items_leyenda = [
            f'<span class="hist-legend-item"><span class="hist-swatch" style="background:{meta["color"]};"></span>{meta["label"]}</span>'
            for meta in CATEGORIAS_HISTORIAL.values()
        ]
        st.markdown(limpiar_html(f'<div class="hist-legend">{"".join(items_leyenda)}</div>'), unsafe_allow_html=True)

        if metricas["total_horas_inversor"] > 0 or metricas["total_kwh_inversor"] > 0:
            st.caption(
                f"🔋 Respaldo en inversor durante el período: **{metricas['total_horas_inversor']:.1f} horas** "
                f"(**{metricas['total_kwh_inversor']:.2f} kWh** servidos por baterías, excluidos del conteo BTS-1)."
            )

        with st.expander("📋 Ver tabla detallada día por día (incluye apagones / inversor)", expanded=False):
            df_export = df_plot[
                ["fecha_iso", "dia_nombre", "etiqueta", "kwh", "kwh_inversor", "horas_inversor", "tipo_label"]
            ].rename(
                columns={
                    "fecha_iso": "Fecha",
                    "dia_nombre": "Día",
                    "etiqueta": "Etiqueta",
                    "kwh": "EDE (kWh)",
                    "kwh_inversor": "Inversor (kWh)",
                    "horas_inversor": "Inversor (h)",
                    "tipo_label": "Categoría",
                }
            )
            st.dataframe(df_export, use_container_width=True, hide_index=True)
            xlsx_bytes, err_xlsx = generar_excel_historial(
                df_export, metricas, cfg_tarifa, st.session_state["device_id"],
                fecha_ini_txt, fecha_fin_txt, filas_cat, filtro_dias,
            )
            pdf_bytes, err_pdf = generar_pdf_historial(
                df_export, metricas, cfg_tarifa, st.session_state["device_id"],
                fecha_ini_txt, fecha_fin_txt, filas_cat, filtro_dias,
            )
            dl_c1, dl_c2 = st.columns(2, gap="small")
            with dl_c1:
                if xlsx_bytes is not None:
                    st.download_button(
                        "📊 Descargar Historial (Excel .xlsx)",
                        data=xlsx_bytes,
                        file_name=f"historial_consumo_{st.session_state['device_id']}.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        use_container_width=True,
                    )
                else:
                    st.warning(err_xlsx)
            with dl_c2:
                if pdf_bytes is not None:
                    st.download_button(
                        "📄 Descargar Reporte (PDF)",
                        data=pdf_bytes,
                        file_name=f"reporte_consumo_{st.session_state['device_id']}.pdf",
                        mime="application/pdf",
                        use_container_width=True,
                    )
                else:
                    st.warning(err_pdf)


# ==================== VISTA 1C: CONTROL DE CIRCUITOS Y CONSUMO POR CANAL ====================
def vista_control_circuitos() -> None:
    renderizar_banner_estado()
    st.subheader("🎛️ Control de Circuitos y Energía Consumida")

    # Cargar serie diaria (Supabase consumo_diario / telemetria o demo)
    df_diario = None
    origen_circ = "demo"
    if usando_datos_vivos and cliente_sb is not None:
        df_live, _, origen_circ = leer_historial_diario_supabase(cliente_sb, st.session_state["device_id"])
        if df_live is not None and not df_live.empty:
            df_diario = df_live
    if df_diario is None:
        df_diario = _construir_df_diario(HISTORIAL_DIARIO_DEMO)
        origen_circ = "demo"

    nombres_c = {
        "K1": st.session_state["nombre_k1"],
        "K2": st.session_state["nombre_k2"],
        "K3": st.session_state["nombre_k3"],
        "K4": st.session_state["nombre_k4"],
    }
    potencias_c = {
        "K1": float(st.session_state.get("kw_nom_k1", 2.5)),
        "K2": float(st.session_state.get("kw_nom_k2", 1.5)),
        "K3": float(st.session_state.get("kw_nom_k3", 1.5)),
        "BASE": float(st.session_state.get("kw_nom_base", 1.2)),
    }
    estados_c = {
        "K1": bool(lectura.get("estado_rele_1", True)),
        "K2": bool(lectura.get("estado_rele_2", True)),
        "K3": bool(lectura.get("estado_rele_3", True)),
        "K4": bool(lectura.get("estado_rele_4", True)),
    }

    periodo_act = st.session_state.get("periodo_circuitos", "semana")
    if periodo_act not in ("dia", "semana", "mes"):
        periodo_act = "semana"
        st.session_state["periodo_circuitos"] = "semana"

    df_res_c, df_det_c, eti_periodo = calcular_consumo_por_circuito(
        df_diario, periodo_act, nombres_c, potencias_c, estados_c
    )

    col_ctrl, col_graf = st.columns([0.95, 1.25], gap="large")

    # ---- COLUMNA IZQUIERDA: ENCENDIDO Y APAGADO DE CIRCUITOS ----
    with col_ctrl:
        renderizar_bloque_control_circuitos("vista_circ")

        with st.expander("⚙️ Calibrar potencia nominal por circuito (kW)", expanded=False):
            st.caption(
                "Ajusta la potencia estimada de cada equipo para afinar el reparto de energía "
                "cuando el medidor censa el total en acometida (CT1/CT2)."
            )
            p_c1, p_c2 = st.columns(2)
            st.session_state["kw_nom_k1"] = p_c1.number_input(
                "K1 (kW)", min_value=0.1, max_value=12.0,
                value=float(st.session_state.get("kw_nom_k1", 2.5)), step=0.1, format="%.1f",
                key="inp_kw_nom_k1",
            )
            st.session_state["kw_nom_k2"] = p_c2.number_input(
                "K2 (kW)", min_value=0.1, max_value=12.0,
                value=float(st.session_state.get("kw_nom_k2", 1.5)), step=0.1, format="%.1f",
                key="inp_kw_nom_k2",
            )
            st.session_state["kw_nom_k3"] = p_c1.number_input(
                "K3 (kW)", min_value=0.1, max_value=12.0,
                value=float(st.session_state.get("kw_nom_k3", 1.5)), step=0.1, format="%.1f",
                key="inp_kw_nom_k3",
            )
            st.session_state["kw_nom_base"] = p_c2.number_input(
                "Cargas Base (kW)", min_value=0.1, max_value=12.0,
                value=float(st.session_state.get("kw_nom_base", 1.2)), step=0.1, format="%.1f",
                key="inp_kw_nom_base",
            )

    # ---- COLUMNA DERECHA: GRÁFICA DE ENERGÍA POR CIRCUITO (DÍA / SEMANA / MES) ----
    with col_graf:
        with st.container(border=True):
            st.markdown('<h4 class="card-title-center">Energía Consumida por Circuito</h4>', unsafe_allow_html=True)

            # Botones selectores de período: Día / Semana / Mes
            pb1, pb2, pb3 = st.columns(3, gap="small")
            for col_p, key_p, lbl_p in [
                (pb1, "dia",    "📅 Día"),
                (pb2, "semana", "📆 Semana"),
                (pb3, "mes",    "🗓️ Mes"),
            ]:
                with col_p:
                    if st.button(
                        lbl_p,
                        key=f"btn_per_circ_{key_p}",
                        type="primary" if periodo_act == key_p else "secondary",
                        use_container_width=True,
                    ):
                        st.session_state["periodo_circuitos"] = key_p
                        st.rerun()

            total_per_kwh = float(df_res_c["Energía (kWh)"].sum()) if not df_res_c.empty else 0.0
            costo_tot_per = calcular_factura_bts1_rd(total_per_kwh, cfg_tarifa)
            precio_ef_per = (costo_tot_per / total_per_kwh) if total_per_kwh > 0 else 0.0

            pill_cls = "source-pill-live" if origen_circ != "demo" else "source-pill-demo"
            pill_lbl = "🟢 Datos en vivo" if origen_circ != "demo" else "📊 Datos de referencia"
            st.markdown(
                f'<div style="text-align:center; margin-top:6px;">'
                f'<span class="{pill_cls}">{pill_lbl} · {eti_periodo} · Total: {total_per_kwh:,.1f} kWh</span>'
                f'</div>',
                unsafe_allow_html=True,
            )

            if not df_res_c.empty:
                etiquetas_cortas = [
                    c.split("(")[0].strip() if "(" in c else c
                    for c in df_res_c["Circuito"]
                ]
                hover_circ = [
                    (
                        f"<b>{r['Circuito']}</b>"
                        f"<br>Energía: <b>{r['Energía (kWh)']:.2f} kWh</b> ({r['% del Total']:.1f}%)"
                        f"<br>Costo est.: <b>RD$ {r['Energía (kWh)'] * precio_ef_per:,.2f}</b>"
                        f"<br>Estado actual: {r['Estado']}"
                    )
                    for _, r in df_res_c.iterrows()
                ]
                y_max_c = float(df_res_c["Energía (kWh)"].max())
                y_top_c = max(5.0, y_max_c * 1.24)

                fig_circ = go.Figure(
                    data=[
                        go.Bar(
                            x=etiquetas_cortas,
                            y=df_res_c["Energía (kWh)"],
                            marker=dict(
                                color=df_res_c["color"],
                                line=dict(color=df_res_c["border_color"], width=1.8),
                            ),
                            text=[
                                f"{v:.1f} kWh<br>({p:.0f}%)"
                                for v, p in zip(df_res_c["Energía (kWh)"], df_res_c["% del Total"])
                            ],
                            textposition="outside",
                            textfont=dict(size=10.5, color="#0F172A"),
                            hovertext=hover_circ,
                            hoverinfo="text",
                        )
                    ]
                )
                fig_circ.update_layout(
                    height=330,
                    bargap=0.34,
                    margin=dict(l=16, r=16, t=18, b=24),
                    yaxis=dict(
                        title="Energía (kWh)",
                        range=[0, y_top_c],
                        showgrid=True,
                        gridcolor="#E2E8F0",
                        griddash="dot",
                        zeroline=True,
                        zerolinecolor="#CBD5E1",
                    ),
                    xaxis=dict(showgrid=False, tickfont=dict(size=11, color="#334155")),
                    plot_bgcolor="rgba(0,0,0,0)",
                    paper_bgcolor="rgba(0,0,0,0)",
                )
                try:
                    fig_circ.update_layout(barcornerradius=8)
                except (ValueError, TypeError):
                    pass
                st.plotly_chart(fig_circ, use_container_width=True)

                # Tabla resumen de circuitos con costo estimado
                df_tbl_c = df_res_c[["Circuito", "Estado", "Energía (kWh)", "% del Total"]].copy()
                df_tbl_c["Costo Est. (RD$)"] = [
                    f"RD$ {v * precio_ef_per:,.2f}" for v in df_res_c["Energía (kWh)"]
                ]
                df_tbl_c["% del Total"] = [f"{p:.1f}%" for p in df_res_c["% del Total"]]
                st.dataframe(df_tbl_c, use_container_width=True, hide_index=True)

                st.caption(
                    "Nota técnica: la PCB v2.0 mide la corriente total en la acometida (CT1/CT2); "
                    "el desglose por circuito estima la energía de K1–K3 según su potencia nominal configurada "
                    "y el estado de cada relé, reconciliando el total con la energía medida."
                )

    # ---- FILA INFERIOR: EVOLUCIÓN DIARIA APILADA POR CIRCUITO (PARA SEMANA Y MES) ----
    if periodo_act in ("semana", "mes") and not df_det_c.empty and len(df_det_c) > 1:
        with st.container(border=True):
            st.markdown(
                f'<h4 class="card-title-center">Evolución Diaria por Circuito — {eti_periodo}</h4>',
                unsafe_allow_html=True,
            )
            fig_stack = go.Figure()
            series_meta = [
                ("K1",   nombres_c["K1"].split("(")[0].strip()),
                ("K2",   nombres_c["K2"].split("(")[0].strip()),
                ("K3",   nombres_c["K3"].split("(")[0].strip()),
                ("BASE", "Cargas Base (K4)"),
            ]
            for clave_s, nom_s in series_meta:
                fig_stack.add_trace(
                    go.Bar(
                        name=nom_s,
                        x=df_det_c["etiqueta"],
                        y=df_det_c[clave_s],
                        marker=dict(
                            color=COLORES_CIRCUITOS[clave_s]["fill"],
                            line=dict(color=COLORES_CIRCUITOS[clave_s]["border"], width=1.1),
                        ),
                        hovertemplate=f"<b>{nom_s}</b><br>%{{x}}: <b>%{{y:.2f}} kWh</b><extra></extra>",
                    )
                )
            fig_stack.update_layout(
                barmode="stack",
                height=320,
                bargap=0.26,
                margin=dict(l=16, r=16, t=14, b=58),
                yaxis=dict(
                    title="Energía diaria (kWh)",
                    showgrid=True,
                    gridcolor="#E2E8F0",
                    griddash="dot",
                ),
                xaxis=dict(
                    type="category",
                    tickangle=-90 if periodo_act == "mes" else 0,
                    tickfont=dict(size=10.5, color="#475569"),
                ),
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="center", x=0.5),
                plot_bgcolor="rgba(0,0,0,0)",
                paper_bgcolor="rgba(0,0,0,0)",
            )
            try:
                fig_stack.update_layout(barcornerradius=4)
            except (ValueError, TypeError):
                pass
            st.plotly_chart(fig_stack, use_container_width=True)


# ==================== VISTA 2: RED ELÉCTRICA Y CALIDAD DE SUMINISTRO ====================
def vista_calidad_red() -> None:
    renderizar_banner_estado()
    st.subheader("⚡ Red Eléctrica y Calidad de Suministro (120/240 V · 60 Hz)")

    estado_v_l1 = "OK" if 95.0 <= v_l1 <= 135.0 else "Fuera de rango"
    estado_v_l2 = "OK" if 95.0 <= v_l2 <= 135.0 else "Fuera de rango"
    estado_neutro_txt = "Asimetría alta" if falla_neutro else "Estable"
    estado_desb_txt = "Desbalanceado" if falla_desb else "Balance OK"
    s_l1_kva = (v_l1 * i_l1) / 1000.0
    s_l2_kva = (v_l2 * i_l2) / 1000.0
    s_total_kva = s_l1_kva + s_l2_kva

    # Tarjetas principales de parámetros de la red
    st.markdown(
        limpiar_html(
            f"""
            <div class="grid-kpi-4">
              <div class="grid-tile">
                <div class="grid-tile-label">Tensión L1 / L2</div>
                <div class="grid-tile-val">{v_l1:.1f} / {v_l2:.1f} V</div>
                <div class="grid-tile-sub">Rango seguro: 95 – 135 V</div>
              </div>
              <div class="grid-tile">
                <div class="grid-tile-label">Asimetría (ΔV)</div>
                <div class="grid-tile-val">{dif_v:.1f} V</div>
                <div class="grid-tile-sub">Neutro: {estado_neutro_txt} (máx. 18 V)</div>
              </div>
              <div class="grid-tile">
                <div class="grid-tile-label">Desbalance Fases</div>
                <div class="grid-tile-val">{desb_pct:.1f}%</div>
                <div class="grid-tile-sub">{estado_desb_txt} (límite 25%)</div>
              </div>
              <div class="grid-tile">
                <div class="grid-tile-label">Neutro Estimado</div>
                <div class="grid-tile-val">{i_neutro:.1f} A</div>
                <div class="grid-tile-sub">Diferencia |I<sub>L1</sub> - I<sub>L2</sub>|</div>
              </div>
            </div>
            <div class="grid-kpi-4">
              <div class="grid-tile">
                <div class="grid-tile-label">Potencia Activa</div>
                <div class="grid-tile-val">{pot_kw:.2f} kW</div>
                <div class="grid-tile-sub">Aparente est.: {s_total_kva:.2f} kVA</div>
              </div>
              <div class="grid-tile">
                <div class="grid-tile-label">Factor de Potencia</div>
                <div class="grid-tile-val">{fp_prom:.2f}</div>
                <div class="grid-tile-sub">{"Óptimo" if fp_prom >= 0.90 else "Revisar cargas reactivas"}</div>
              </div>
              <div class="grid-tile">
                <div class="grid-tile-label">Fuente Activa</div>
                <div class="grid-tile-val">{fuente_actual}</div>
                <div class="grid-tile-sub">Frecuencia nominal: 60 Hz</div>
              </div>
              <div class="grid-tile">
                <div class="grid-tile-label">Temp. Gabinete (DS18B20)</div>
                <div class="grid-tile-val">{f"{temp_gabinete_c:.1f} °C" if temp_gabinete_c is not None else "N/D"}</div>
                <div class="grid-tile-sub">{"⚠️ Revisar ventilación" if falla_temp else f"Límite: {temp_alerta_c:.0f} °C · Inv: {kwh_inv:.1f} kWh"}</div>
              </div>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )

    col_a, col_b = st.columns([1.2, 1.0], gap="large")
    with col_a:
        with st.container(border=True):
            st.markdown("#### Comparativa de Corriente (L1, L2 y Neutro Estimado)")
            fig_bar = go.Figure(
                data=[
                    go.Bar(
                        x=["Fase L1", "Fase L2", "Neutro (est.)"],
                        y=[i_l1, i_l2, i_neutro],
                        text=[f"{i_l1:.1f} A", f"{i_l2:.1f} A", f"{i_neutro:.1f} A"],
                        textposition="outside",
                        marker=dict(
                            color=["#2563EB", "#0EA5E9", "#F59E0B"],
                            line=dict(color=["#1E3A8A", "#0369A1", "#B45309"], width=1.8),
                        ),
                    )
                ]
            )
            fig_bar.update_layout(
                height=310,
                margin=dict(l=15, r=15, t=20, b=15),
                yaxis_title="Corriente (A)",
                plot_bgcolor="rgba(0,0,0,0)",
                paper_bgcolor="rgba(0,0,0,0)",
            )
            try:
                fig_bar.update_layout(barcornerradius=8)
            except (ValueError, TypeError):
                pass
            st.plotly_chart(fig_bar, use_container_width=True)

    with col_b:
        with st.container(border=True):
            st.markdown("#### Lecturas por Fase (Sistema Bifásico)")
            st.dataframe(
                pd.DataFrame(
                    {
                        "Parámetro": ["Voltaje (V)", "Corriente (A)", "Potencia Aparente (kVA)", "Estado Tensión"],
                        "Fase L1": [f"{v_l1:.1f} V", f"{i_l1:.2f} A", f"{s_l1_kva:.2f} kVA", estado_v_l1],
                        "Fase L2": [f"{v_l2:.1f} V", f"{i_l2:.2f} A", f"{s_l2_kva:.2f} kVA", estado_v_l2],
                    }
                ),
                use_container_width=True,
                hide_index=True,
            )
            st.markdown("#### Diagnóstico de la Red")
            if falla_neutro:
                st.error("Asimetría de voltaje superior a 18 V entre L1 y L2. Revisar acometida y neutro de la EDE de inmediato.")
            elif falla_volt:
                st.error(f"Tensión fuera de rango seguro (95–135 V): L1 = {v_l1:.1f} V, L2 = {v_l2:.1f} V. Corte general activo.")
            elif falla_desb:
                fase_alta = "L1" if i_l1 > i_l2 else "L2"
                fase_baja = "L2" if i_l1 > i_l2 else "L1"
                st.warning(
                    f"La fase **{fase_alta}** tiene mayor carga ({max(i_l1, i_l2):.1f} A vs {min(i_l1, i_l2):.1f} A). "
                    f"Mover circuitos de 120 V hacia **{fase_baja}** reducirá el calentamiento en el neutro."
                )
            else:
                st.success("Balance de fases, neutro y estabilidad de tensión dentro de parámetros óptimos.")

    if usando_datos_vivos:
        with st.container(border=True):
            rh1, rh2 = st.columns([2.0, 1.0])
            with rh1:
                st.markdown("#### Tendencias 24/7 en Tiempo Real (Hora RD · UTC-4)")
            with rh2:
                ventanas_map = {1: "Última 1 hora", 6: "Últimas 6 horas", 24: "Últimas 24 horas", 168: "Últimos 7 días"}
                sel_v = st.selectbox(
                    "Ventana",
                    options=list(ventanas_map.keys()),
                    format_func=lambda h: ventanas_map[h],
                    index=list(ventanas_map.keys()).index(int(st.session_state.get("ventana_red_horas", 6))),
                    key="sel_ventana_red",
                    label_visibility="collapsed",
                )
                if int(sel_v) != int(st.session_state.get("ventana_red_horas", 6)):
                    st.session_state["ventana_red_horas"] = int(sel_v)
                    st.rerun()

            if len(historico_db) > 1:
                df_hist = pd.DataFrame(historico_db)
                df_hist["dt_utc"] = pd.to_datetime(df_hist["timestamp"], utc=True, errors="coerce")
                df_hist = df_hist.dropna(subset=["dt_utc"]).sort_values("dt_utc")
                df_hist["dt_rd"] = df_hist["dt_utc"] - pd.Timedelta(hours=4)

                t_v, t_i, t_p, t_t = st.tabs(["Voltaje (V)", "Corriente (A)", "Potencia (kW)", "Temperatura (°C)"])
                with t_v:
                    fig_v = go.Figure()
                    fig_v.add_trace(go.Scatter(x=df_hist["dt_rd"], y=df_hist["v_l1"], name="Voltaje L1 (V)", line=dict(color="#2563EB", width=2.2)))
                    fig_v.add_trace(go.Scatter(x=df_hist["dt_rd"], y=df_hist["v_l2"], name="Voltaje L2 (V)", line=dict(color="#06B6D4", width=2.2)))
                    fig_v.add_hline(y=135.0, line_dash="dot", line_color="#DC2626", annotation_text="Máx 135 V")
                    fig_v.add_hline(y=95.0, line_dash="dot", line_color="#DC2626", annotation_text="Mín 95 V")
                    fig_v.update_layout(height=280, margin=dict(l=15, r=15, t=20, b=15), hovermode="x unified", plot_bgcolor="rgba(0,0,0,0)")
                    st.plotly_chart(fig_v, use_container_width=True)
                with t_i:
                    fig_i = go.Figure()
                    fig_i.add_trace(go.Scatter(x=df_hist["dt_rd"], y=df_hist["i_l1"], name="Corriente L1 (A)", line=dict(color="#2563EB", width=2.2)))
                    fig_i.add_trace(go.Scatter(x=df_hist["dt_rd"], y=df_hist["i_l2"], name="Corriente L2 (A)", line=dict(color="#0EA5E9", width=2.2)))
                    if "i_neutro_est" in df_hist.columns:
                        fig_i.add_trace(go.Scatter(x=df_hist["dt_rd"], y=df_hist["i_neutro_est"], name="Neutro est. (A)", line=dict(color="#F59E0B", width=1.8, dash="dash")))
                    fig_i.update_layout(height=280, margin=dict(l=15, r=15, t=20, b=15), hovermode="x unified", plot_bgcolor="rgba(0,0,0,0)")
                    st.plotly_chart(fig_i, use_container_width=True)
                with t_p:
                    fig_p = go.Figure()
                    fig_p.add_trace(go.Scatter(x=df_hist["dt_rd"], y=df_hist["potencia_kw"], name="Potencia Activa (kW)", fill="tozeroy", line=dict(color="#16A34A", width=2.2)))
                    fig_p.update_layout(height=280, margin=dict(l=15, r=15, t=20, b=15), hovermode="x unified", plot_bgcolor="rgba(0,0,0,0)")
                    st.plotly_chart(fig_p, use_container_width=True)
                with t_t:
                    if "temp_gabinete_c" in df_hist.columns and df_hist["temp_gabinete_c"].notna().any():
                        fig_t = go.Figure()
                        fig_t.add_trace(go.Scatter(x=df_hist["dt_rd"], y=df_hist["temp_gabinete_c"], name="Gabinete (°C)", line=dict(color="#EA580C", width=2.2)))
                        fig_t.add_hline(y=temp_alerta_c, line_dash="dot", line_color="#DC2626", annotation_text=f"Alerta {temp_alerta_c:.0f} °C")
                        fig_t.update_layout(height=280, margin=dict(l=15, r=15, t=20, b=15), hovermode="x unified", plot_bgcolor="rgba(0,0,0,0)")
                        st.plotly_chart(fig_t, use_container_width=True)
                    else:
                        st.info("Aún no hay lecturas del sensor de temperatura DS18B20 (J3) en esta ventana.")
            else:
                st.info("Se requieren al menos 2 muestras en la ventana seleccionada para graficar tendencias.")

    if eventos_db:
        with st.container(border=True):
            st.markdown("#### Historial Reciente de Eventos")
            st.dataframe(pd.DataFrame(eventos_db), use_container_width=True, hide_index=True)


# ==================== VISTA 2B: TABLA DE REFERENCIA DE TARIFAS BTS-1 ====================
def generar_html_tabla_tarifas(cfg_tarifa: dict, kwh_actual: float) -> str:
    """Construye la tabla HTML de referencia BTS-1 ajustada a los tramos configurados."""
    etiq = obtener_etiquetas_tramos(cfg_tarifa)
    lim1 = float(cfg_tarifa["limite_t1"])
    lim2 = float(cfg_tarifa["limite_t2"])
    umbral = float(cfg_tarifa["umbral_bts1"])
    dist_act = cfg_tarifa["distribuidora_activa"]
    es_personalizada = (dist_act == "Personalizada")

    if kwh_actual <= 0:
        idx_tramo_activo = -1
    elif kwh_actual <= lim1:
        idx_tramo_activo = 0
    elif kwh_actual <= lim2:
        idx_tramo_activo = 1
    elif kwh_actual <= umbral:
        idx_tramo_activo = 2
    else:
        idx_tramo_activo = 3

    def _th(nombre: str, activo: bool) -> str:
        badge = '<span class="badge-active-dist">Activa</span>' if activo else ""
        cls = ' class="active-col-hdr"' if activo else ""
        return f"<th{cls}>{nombre}{badge}</th>"

    headers = [
        "<th>Tramo de consumo</th>",
        _th("Edesur", dist_act == "Edesur"),
        _th("Edeeste", dist_act == "Edeeste"),
        _th("Edenorte", dist_act == "Edenorte"),
    ]
    if es_personalizada:
        headers.append(_th("Personalizada", True))

    filas_meta = [
        ("t1", etiq["t1"], "", "tarifa_t1"),
        ("t2", etiq["t2"], "", "tarifa_t2"),
        ("t3", etiq["t3"], "", "tarifa_t3"),
        ("t4", etiq["t4"], ' <span class="tramo-note">(tarifa plana)</span>', "tarifa_alta_rd"),
    ]

    rows_html = []
    for idx, (_, label, sufijo, campo) in enumerate(filas_meta):
        tr_cls = ' class="active-tier-row"' if idx == idx_tramo_activo else ""
        badge_now = '<span class="badge-tier-now">Tu consumo actual</span>' if idx == idx_tramo_activo else ""
        celdas = [f'<td class="tramo-col">{label}{sufijo}{badge_now}</td>']
        for dist_nombre in ("Edesur", "Edeeste", "Edenorte"):
            td_cls = ' class="active-col-cell"' if dist_act == dist_nombre else ""
            val = TARIFAS_DISTRIBUIDORAS[dist_nombre][campo]
            celdas.append(f"<td{td_cls}>RD$ {val:.2f}</td>")
        if es_personalizada:
            val_p = float(cfg_tarifa[campo])
            celdas.append(f'<td class="active-col-cell">RD$ {val_p:.2f}</td>')
        rows_html.append(f'<tr{tr_cls}>{"".join(celdas)}</tr>')

    lim_cf = float(cfg_tarifa["limite_cf_bajo"])
    cf_bajo = float(cfg_tarifa["cargo_fijo_bajo"])
    cf_alto = float(cfg_tarifa["cargo_fijo_alto"])
    nota_html = (
        f'<div class="tariff-note-box">'
        f'<strong>Nota:</strong> A estos montos se les suma un cargo fijo mensual '
        f'(aproximadamente <strong>RD$ {cf_bajo:,.2f}</strong> para consumos de hasta '
        f'<strong>{lim_cf:.0f} kWh</strong> y alrededor de <strong>RD$ {cf_alto:,.2f}</strong> '
        f'para consumos superiores a <strong>{lim_cf:.0f} kWh</strong> — desde <strong>{lim_cf + 1:.0f} kWh</strong>).'
        f'</div>'
    )

    tabla = (
        f'<div class="tariff-table-wrap">'
        f'<table class="tariff-table">'
        f'<thead><tr>{"".join(headers)}</tr></thead>'
        f'<tbody>{"".join(rows_html)}</tbody>'
        f'</table>'
        f'</div>'
        f'{nota_html}'
    )
    return limpiar_html(tabla)


def vista_tabla_tarifas() -> None:
    renderizar_banner_estado()
    st.subheader("📋 Tabla de Referencia de Tarifas BTS-1")

    lim1 = float(cfg_tarifa["limite_t1"])
    lim2 = float(cfg_tarifa["limite_t2"])
    umbral = float(cfg_tarifa["umbral_bts1"])
    dist_act = cfg_tarifa["distribuidora_activa"]
    es_estandar = (
        abs(lim1 - 200.0) < 0.01
        and abs(lim2 - 300.0) < 0.01
        and abs(umbral - 700.0) < 0.01
    )

    with st.container(border=True):
        st.markdown("#### Tarifas BTS-1 por tramos y distribuidora (RD$/kWh)")
        if es_estandar:
            st.markdown(
                f'<span class="tariff-meta-pill">Estructura estándar activa · Distribuidora: {dist_act}</span>',
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                f'<span class="tariff-meta-pill">'
                f'Tramos ajustados a tu configuración: 0–{lim1:.0f} / {lim1+1:.0f}–{lim2:.0f} / '
                f'{lim2+1:.0f}–{umbral:.0f} / {umbral+1:.0f}+ kWh · Activa: {dist_act}'
                f'</span>',
                unsafe_allow_html=True,
            )

        st.markdown(generar_html_tabla_tarifas(cfg_tarifa, kwh_ede), unsafe_allow_html=True)

        st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)
        puede_cfg_t = permisos_actuales.get("ver_configuracion", False)
        cols_dist_t = st.columns(4 if puede_cfg_t else 3)
        for col_b, dist_btn in zip(cols_dist_t[:3], ("Edesur", "Edeeste", "Edenorte")):
            es_act = (dist_act == dist_btn)
            lbl = f"✓ {dist_btn} (Activa)" if es_act else f"Aplicar {dist_btn}"
            if col_b.button(
                lbl,
                key=f"btn_apply_dist_{dist_btn.lower()}",
                type="primary" if es_act else "secondary",
                use_container_width=True,
            ):
                vals = TARIFAS_DISTRIBUIDORAS[dist_btn]
                st.session_state.update({
                    "distribuidora_activa": dist_btn,
                    "tarifa_t1": vals["tarifa_t1"],
                    "tarifa_t2": vals["tarifa_t2"],
                    "tarifa_t3": vals["tarifa_t3"],
                    "tarifa_alta_rd": vals["tarifa_alta_rd"],
                })
                st.rerun()
        if puede_cfg_t and cols_dist_t[3].button("⚙️ Editar Tramos", key="btn_ir_cfg_tarifa", use_container_width=True):
            st.session_state["vista_actual"] = "configuracion"
            st.rerun()

    with st.container(border=True):
        st.markdown("#### Comparativa de Factura Estimada por Distribuidora")
        st.caption(
            f"Calculada usando los límites configurados (último tramo: {umbral:.0f} kWh) y el cargo fijo mensual "
            f"(RD$ {cfg_tarifa['cargo_fijo_bajo']:,.2f} hasta {cfg_tarifa['limite_cf_bajo']:.0f} kWh; "
            f"RD$ {cfg_tarifa['cargo_fijo_alto']:,.2f} desde {cfg_tarifa['limite_cf_bajo'] + 1:.0f} kWh). "
            "Los montos mostrados son estimaciones referenciales previas a ajustes o impuestos de la distribuidora."
        )

        puntos_cmp = [
            (f"Consumo actual ({kwh_ede:.1f} kWh)", kwh_ede),
            (f"Proyección mensual ({proy_kwh:.0f} kWh)", proy_kwh),
            (f"En el límite ({umbral:.0f} kWh)", umbral),
            (f"Salto tarifario ({umbral + 1:.0f} kWh)", umbral + 1.0),
        ]
        filas_cmp = []
        for eti_p, val_k in puntos_cmp:
            fila = {"Escenario": eti_p}
            for dist_n in ("Edesur", "Edeeste", "Edenorte"):
                cfg_d = construir_cfg_distribuidora(dist_n, cfg_tarifa)
                fila[dist_n] = f"RD$ {calcular_factura_bts1_rd(val_k, cfg_d):,.2f}"
            if dist_act == "Personalizada":
                fila["Personalizada"] = f"RD$ {calcular_factura_bts1_rd(val_k, cfg_tarifa):,.2f}"
            filas_cmp.append(fila)
        st.dataframe(pd.DataFrame(filas_cmp), use_container_width=True, hide_index=True)

    with st.container(border=True):
        st.markdown("#### Curva Tarifaria y Salto en el Umbral (RD$ vs. kWh)")
        max_x = int(max(50.0, math.ceil((umbral * 1.25) / 50.0) * 50.0))
        puntos_x = sorted(set(list(range(0, max_x + 1, 25)) + [int(umbral), int(umbral) + 1]))

        fig_curva = go.Figure()
        colores_dist = {"Edesur": "#2563EB", "Edeeste": "#0EA5E9", "Edenorte": "#F59E0B"}
        for dist_n, col_hex in colores_dist.items():
            cfg_d = construir_cfg_distribuidora(dist_n, cfg_tarifa)
            ys = [calcular_factura_bts1_rd(float(x), cfg_d) for x in puntos_x]
            fig_curva.add_trace(
                go.Scatter(
                    x=puntos_x,
                    y=ys,
                    mode="lines",
                    name=dist_n,
                    line=dict(color=col_hex, width=3.0 if dist_act == dist_n else 2.0),
                )
            )
        if dist_act == "Personalizada":
            ys_p = [calcular_factura_bts1_rd(float(x), cfg_tarifa) for x in puntos_x]
            fig_curva.add_trace(
                go.Scatter(
                    x=puntos_x,
                    y=ys_p,
                    mode="lines",
                    name="Personalizada",
                    line=dict(color="#16A34A", width=3.0, dash="dot"),
                )
            )
        fig_curva.add_vline(
            x=umbral,
            line_dash="dash",
            line_color="#DC2626",
            annotation_text=f"Límite {umbral:.0f} kWh",
            annotation_position="top left",
        )
        if 0 < kwh_ede <= max_x:
            fig_curva.add_trace(
                go.Scatter(
                    x=[kwh_ede],
                    y=[costo_actual_rd],
                    mode="markers",
                    name=f"Actual ({kwh_ede:.1f} kWh)",
                    marker=dict(color="#DC2626", size=11, line=dict(color="#FFFFFF", width=2)),
                )
            )
        fig_curva.update_layout(
            height=320,
            margin=dict(l=15, r=15, t=25, b=15),
            xaxis_title="Consumo mensual (kWh)",
            yaxis_title="Factura estimada (RD$)",
            hovermode="x unified",
            plot_bgcolor="rgba(0,0,0,0)",
            paper_bgcolor="rgba(0,0,0,0)",
        )
        st.plotly_chart(fig_curva, use_container_width=True)


# ==================== VISTA 3: SIMULADOR INTERACTIVO ====================
def _calcular_rango_slider_kwh(umbral: float) -> tuple[float, float]:
    """Calcula el límite máximo y paso del slider de kWh según el límite del último tramo configurado."""
    max_kwh = float(max(50.0, math.ceil((umbral * 1.25) / 50.0) * 50.0))
    step_kwh = 1.0 if max_kwh <= 100.0 else 5.0
    return max_kwh, step_kwh


def vista_simulador() -> None:
    st.subheader("🧪 Simulador de Escenarios Eléctricos RD")
    st.caption("Prueba cómo responde el Guardián ante el riesgo de salto tarifario, apagones (inversor), neutro flotante o sobrecorriente en K3.")

    umbral_sim = float(cfg_tarifa["umbral_bts1"])
    max_kwh_slider, step_kwh = _calcular_rango_slider_kwh(umbral_sim)

    def _ajustar_kwh(proporcion: float) -> float:
        bruto = round((umbral_sim * proporcion) / step_kwh) * step_kwh
        return float(max(0.0, min(max_kwh_slider, bruto)))

    p1, p2, p3, p4 = st.columns(4)
    if p1.button("✅ Operación Normal", use_container_width=True):
        st.session_state.update({
            "origen_datos": "Simulador interactivo (sin hardware)",
            "sim_fuente": "EDE", "sim_kwh": _ajustar_kwh(0.635), "sim_dia": 21,
            "sim_v_l1": 119.6, "sim_v_l2": 120.4, "sim_i_l1": 16.5, "sim_i_l2": 14.8,
            "sim_i_motor": 12.0, "motor_falla_latched": False, "modo_automatico": True,
        })
        st.rerun()
    if p2.button("⚠️ Riesgo Tarifario", use_container_width=True):
        st.session_state.update({
            "origen_datos": "Simulador interactivo (sin hardware)",
            "sim_fuente": "EDE", "sim_kwh": _ajustar_kwh(0.90), "sim_dia": 24,
            "sim_v_l1": 118.5, "sim_v_l2": 121.0, "sim_i_l1": 22.0, "sim_i_l2": 11.5,
            "sim_i_motor": 12.0, "motor_falla_latched": False, "modo_automatico": True,
        })
        st.rerun()
    if p3.button("🔋 Apagón (Inversor)", use_container_width=True):
        st.session_state.update({
            "origen_datos": "Simulador interactivo (sin hardware)",
            "sim_fuente": "INVERSOR", "sim_kwh": _ajustar_kwh(0.68), "sim_dia": 20,
            "sim_v_l1": 120.0, "sim_v_l2": 120.0, "sim_i_l1": 9.0, "sim_i_l2": 8.0,
            "sim_i_motor": 0.0, "motor_falla_latched": False, "modo_automatico": True,
        })
        st.rerun()
    if p4.button("🚨 Neutro Flotante", use_container_width=True):
        st.session_state.update({
            "origen_datos": "Simulador interactivo (sin hardware)",
            "sim_fuente": "EDE", "sim_kwh": _ajustar_kwh(0.72), "sim_dia": 19,
            "sim_v_l1": 98.0, "sim_v_l2": 146.0, "sim_i_l1": 24.0, "sim_i_l2": 10.0,
            "sim_i_motor": 12.0, "motor_falla_latched": False, "modo_automatico": True,
        })
        st.rerun()

    st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)

    # Asegurar que sim_kwh esté siempre dentro del rango dinámico asociado al último tramo configurable
    kwh_actual_slider = float(max(0.0, min(max_kwh_slider, float(st.session_state["sim_kwh"]))))
    st.session_state["sim_kwh"] = kwh_actual_slider

    with st.container(border=True):
        col1, col2 = st.columns(2, gap="large")
        with col1:
            st.markdown("#### Consumo y Fuente")
            st.session_state["sim_fuente"] = st.selectbox(
                "Fuente de alimentación", ["EDE", "INVERSOR"],
                index=0 if st.session_state["sim_fuente"] == "EDE" else 1,
            )
            st.session_state["sim_kwh"] = st.slider(
                f"kWh acumulados en ciclo EDE (límite último tramo: {umbral_sim:.0f} kWh)",
                0.0,
                max_kwh_slider,
                kwh_actual_slider,
                step=step_kwh,
            )
            st.session_state["sim_dia"] = st.slider(
                "Día del ciclo de facturación (1-30)", 1, 30, int(st.session_state["sim_dia"])
            )
            proy_sim_prev = (float(st.session_state["sim_kwh"]) / max(1, int(st.session_state["sim_dia"]))) * 30.0
            if proy_sim_prev > umbral_sim:
                st.caption(
                    f"⚠️ Proyección mensual: **{proy_sim_prev:.0f} kWh** "
                    f"(+{proy_sim_prev - umbral_sim:.0f} kWh sobre el límite de {umbral_sim:.0f} kWh)."
                )
            else:
                st.caption(
                    f"✅ Proyección mensual: **{proy_sim_prev:.0f} kWh** "
                    f"(dentro del límite de {umbral_sim:.0f} kWh)."
                )
            st.session_state["sim_i_motor"] = st.slider(
                "Corriente pico Circuito K3 (A) (>32 A dispara protección de sobrecorriente)",
                0.0, 50.0, float(st.session_state["sim_i_motor"]), step=0.5,
            )

        with col2:
            st.markdown("#### Red Bifásica (L1 / L2)")
            st.session_state["sim_v_l1"] = st.slider(
                "Voltaje Fase L1 (V)", 80.0, 155.0, float(st.session_state["sim_v_l1"]), step=0.5
            )
            st.session_state["sim_v_l2"] = st.slider(
                "Voltaje Fase L2 (V)", 80.0, 155.0, float(st.session_state["sim_v_l2"]), step=0.5
            )
            st.session_state["sim_i_l1"] = st.slider(
                "Corriente Fase L1 (A)", 0.0, 45.0, float(st.session_state["sim_i_l1"]), step=0.5
            )
            st.session_state["sim_i_l2"] = st.slider(
                "Corriente Fase L2 (A)", 0.0, 45.0, float(st.session_state["sim_i_l2"]), step=0.5
            )
            st.session_state["sim_temp_c"] = st.slider(
                f"Temperatura Gabinete DS18B20 (°C) (alerta ≥ {temp_alerta_c:.0f} °C)",
                18.0, 75.0, float(st.session_state.get("sim_temp_c", 34.5)), step=0.5,
            )

        if st.button("📊 Aplicar y Ver en Panel Principal", type="primary", use_container_width=True):
            st.session_state["origen_datos"] = "Simulador interactivo (sin hardware)"
            st.session_state["vista_actual"] = "panel"
            st.rerun()


# ==================== VISTA 4: CONFIGURACIÓN ====================
def vista_configuracion() -> None:
    st.subheader("⚙️ Configuración del Sistema y Conexión")

    with st.container(border=True):
        st.markdown("#### 1. Origen de Datos y Conexión a Supabase")
        origen = st.radio(
            "Modo de operación de la app",
            ["Simulador interactivo (sin hardware)", "Lectura en vivo desde Supabase"],
            index=0 if st.session_state["origen_datos"] == "Simulador interactivo (sin hardware)" else 1,
            horizontal=True,
        )
        dev_id = st.text_input("ID del Dispositivo (ESP32-S3)", value=st.session_state["device_id"])
        sb_url = st.text_input(
            "Supabase Project URL",
            value=st.session_state["supabase_url"],
            placeholder="https://xxxx.supabase.co",
        )
        sb_key = st.text_input(
            "Supabase Anon Key",
            value=st.session_state["supabase_key"],
            type="password",
        )
        o1, o2, o3 = st.columns(3)
        dia_corte_cfg = o1.number_input(
            "Día de corte del ciclo (1–28)", min_value=1, max_value=28,
            value=int(st.session_state.get("dia_corte_ciclo", 1)), step=1,
        )
        temp_alerta_cfg = o2.number_input(
            "Alerta temperatura gabinete (°C)", min_value=35.0, max_value=80.0,
            value=float(st.session_state.get("temp_alerta_c", 55.0)), step=1.0, format="%.1f",
        )
        timeout_cfg = o3.number_input(
            "Tiempo sin reporte -> Offline (s)", min_value=30, max_value=600,
            value=int(st.session_state.get("timeout_offline_s", 90)), step=15,
        )

    with st.container(border=True):
        st.markdown("#### 2. Personalización de Contactores")
        c1, c2 = st.columns(2)
        n_k1 = c1.text_input("Nombre Relé K1 (Prioridad Baja)", value=st.session_state["nombre_k1"])
        n_k2 = c2.text_input("Nombre Relé K2 (Ciclable)", value=st.session_state["nombre_k2"])
        n_k3 = c1.text_input("Nombre Relé K3 (Circuito 3)", value=st.session_state["nombre_k3"])
        n_k4 = c2.text_input("Nombre Relé K4 (General 63A)", value=st.session_state["nombre_k4"])

    with st.container(border=True):
        st.markdown("#### 3. Estructura Tarifaria BTS1 (Editable por Tramos)")
        st.caption(
            "Carga una distribuidora de referencia (Edesur, Edeeste o Edenorte) o edita libremente "
            "los límites de kWh, los precios por tramo y el cargo fijo mensual. La Tabla de Referencia "
            "de Tarifas y todos los cálculos se ajustan automáticamente a estos valores."
        )

        st.markdown("**Plantilla rápida por distribuidora (RD$/kWh):**")
        dp1, dp2, dp3 = st.columns(3)
        for col_d, nombre_d in [(dp1, "Edesur"), (dp2, "Edeeste"), (dp3, "Edenorte")]:
            es_activa_d = (st.session_state["distribuidora_activa"] == nombre_d)
            if col_d.button(
                f"✓ {nombre_d}" if es_activa_d else f"Cargar {nombre_d}",
                key=f"btn_cfg_load_{nombre_d.lower()}",
                type="primary" if es_activa_d else "secondary",
                use_container_width=True,
            ):
                vals = TARIFAS_DISTRIBUIDORAS[nombre_d]
                st.session_state.update({
                    "distribuidora_activa": nombre_d,
                    "tarifa_t1": vals["tarifa_t1"],
                    "tarifa_t2": vals["tarifa_t2"],
                    "tarifa_t3": vals["tarifa_t3"],
                    "tarifa_alta_rd": vals["tarifa_alta_rd"],
                })
                st.rerun()

        st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
        st.markdown("**Tramos escalonados (hasta el umbral BTS-1):**")
        r1c1, r1c2 = st.columns(2)
        lim_t1_cfg = r1c1.number_input(
            "Límite Tramo 1 (kWh)", min_value=1.0, max_value=1000.0,
            value=float(st.session_state["limite_t1"]), step=10.0,
        )
        tar_t1_cfg = r1c2.number_input(
            f"Precio Tramo 1: 0 a {lim_t1_cfg:.0f} kWh (RD$/kWh)",
            min_value=0.0, max_value=50.0,
            value=float(st.session_state["tarifa_t1"]), step=0.01, format="%.2f",
        )

        r2c1, r2c2 = st.columns(2)
        lim_t2_cfg = r2c1.number_input(
            "Límite Tramo 2 (kWh)", min_value=2.0, max_value=1500.0,
            value=float(st.session_state["limite_t2"]), step=10.0,
        )
        tar_t2_cfg = r2c2.number_input(
            f"Precio Tramo 2: {lim_t1_cfg+1:.0f} a {lim_t2_cfg:.0f} kWh (RD$/kWh)",
            min_value=0.0, max_value=50.0,
            value=float(st.session_state["tarifa_t2"]), step=0.01, format="%.2f",
        )

        r3c1, r3c2 = st.columns(2)
        umbral_cfg = r3c1.number_input(
            "Límite Tramo 3 / Umbral BTS1 (kWh)", min_value=10.0, max_value=2000.0,
            value=float(st.session_state["umbral_bts1"]), step=10.0,
        )
        tar_t3_cfg = r3c2.number_input(
            f"Precio Tramo 3: {lim_t2_cfg+1:.0f} a {umbral_cfg:.0f} kWh (RD$/kWh)",
            min_value=0.0, max_value=50.0,
            value=float(st.session_state["tarifa_t3"]), step=0.01, format="%.2f",
        )

        st.divider()
        st.markdown(f"**Al superar el umbral ({umbral_cfg+1:.0f} kWh o más — tarifa plana):**")
        tar_alta_cfg = st.number_input(
            f"Tarifa plana {umbral_cfg+1:.0f} kWh o más (RD$/kWh)",
            min_value=0.0, max_value=60.0,
            value=float(st.session_state["tarifa_alta_rd"]), step=0.01, format="%.2f",
        )

        st.divider()
        st.markdown("**Cargo fijo mensual (se suma a todos los consumos > 0 kWh):**")
        cf1, cf2, cf3 = st.columns(3)
        lim_cf_cfg = cf1.number_input(
            "Límite cargo fijo bajo (kWh)",
            min_value=1.0, max_value=1000.0,
            value=float(st.session_state["limite_cf_bajo"]), step=10.0,
        )
        cf_bajo_cfg = cf2.number_input(
            f"Cargo fijo hasta {lim_cf_cfg:.0f} kWh (RD$)",
            min_value=0.0, max_value=2000.0,
            value=float(st.session_state["cargo_fijo_bajo"]), step=1.0, format="%.2f",
        )
        cf_alto_cfg = cf3.number_input(
            f"Cargo fijo desde {lim_cf_cfg+1:.0f} kWh (RD$)",
            min_value=0.0, max_value=5000.0,
            value=float(st.session_state["cargo_fijo_alto"]), step=1.0, format="%.2f",
        )

        limites_validos = (0 < lim_t1_cfg < lim_t2_cfg < umbral_cfg)
        if not limites_validos:
            st.error(
                "Los límites deben estar en orden creciente: "
                "`Límite Tramo 1 < Límite Tramo 2 < Umbral BTS1`."
            )
        else:
            dist_detectada = detectar_distribuidora(tar_t1_cfg, tar_t2_cfg, tar_t3_cfg, tar_alta_cfg)
            preview_cfg = {
                "distribuidora_activa": dist_detectada,
                "limite_t1": lim_t1_cfg,
                "tarifa_t1": tar_t1_cfg,
                "limite_t2": lim_t2_cfg,
                "tarifa_t2": tar_t2_cfg,
                "umbral_bts1": umbral_cfg,
                "tarifa_t3": tar_t3_cfg,
                "tarifa_alta_rd": tar_alta_cfg,
                "limite_cf_bajo": lim_cf_cfg,
                "cargo_fijo_bajo": cf_bajo_cfg,
                "cargo_fijo_alto": cf_alto_cfg,
            }
            puntos_prueba = [lim_cf_cfg, lim_t1_cfg, lim_t2_cfg, umbral_cfg, umbral_cfg + 1.0]
            vistos = set()
            filas_prev = []
            for p_kwh in puntos_prueba:
                if p_kwh in vistos:
                    continue
                vistos.add(p_kwh)
                tot_p = calcular_factura_bts1_rd(p_kwh, preview_cfg)
                prom_p = tot_p / p_kwh if p_kwh > 0 else 0.0
                cf_p, _ = calcular_cargo_fijo_mensual(p_kwh, preview_cfg)
                filas_prev.append({
                    "Consumo (kWh)": f"{p_kwh:.0f} kWh",
                    "Régimen": "Escalonado" if p_kwh <= umbral_cfg else "Tarifa plana",
                    "Cargo fijo (RD$)": f"RD$ {cf_p:,.2f}",
                    "Factura est. (RD$)": f"RD$ {tot_p:,.2f}",
                    "Prom. efectivo": f"RD$ {prom_p:.2f}/kWh",
                })
            st.markdown(f"**Vista previa con estos valores** *(distribuidora detectada: `{dist_detectada}`)*:")
            st.dataframe(pd.DataFrame(filas_prev), use_container_width=True, hide_index=True)

    btn_g1, btn_g2 = st.columns([2.2, 1.0])
    with btn_g1:
        if st.button("💾 Guardar Configuración", type="primary", use_container_width=True, disabled=not limites_validos):
            dist_guardar = detectar_distribuidora(tar_t1_cfg, tar_t2_cfg, tar_t3_cfg, tar_alta_cfg)
            st.session_state.update({
                "origen_datos": origen,
                "device_id": dev_id.strip() or "ESP32_RD_001",
                "supabase_url": sb_url.strip(),
                "supabase_key": sb_key.strip(),
                "nombre_k1": n_k1.strip() or "Relé K1",
                "nombre_k2": n_k2.strip() or "Relé K2",
                "nombre_k3": n_k3.strip() or "Relé K3",
                "nombre_k4": n_k4.strip() or "Relé K4",
                "distribuidora_activa": dist_guardar,
                "limite_t1": float(lim_t1_cfg),
                "tarifa_t1": float(tar_t1_cfg),
                "limite_t2": float(lim_t2_cfg),
                "tarifa_t2": float(tar_t2_cfg),
                "umbral_bts1": float(umbral_cfg),
                "tarifa_t3": float(tar_t3_cfg),
                "tarifa_alta_rd": float(tar_alta_cfg),
                "limite_cf_bajo": float(lim_cf_cfg),
                "cargo_fijo_bajo": float(cf_bajo_cfg),
                "cargo_fijo_alto": float(cf_alto_cfg),
                "dia_corte_ciclo": int(dia_corte_cfg),
                "temp_alerta_c": float(temp_alerta_cfg),
                "timeout_offline_s": int(timeout_cfg),
                "sim_kwh": min(float(st.session_state.get("sim_kwh", 445.0)), float(max(50.0, math.ceil((float(umbral_cfg) * 1.25) / 50.0) * 50.0))),
                "sim_sobre_700_kwh": max(int(umbral_cfg) + 1, int(st.session_state.get("sim_sobre_700_kwh", 750))),
            })
            cliente_guardar = obtener_cliente_supabase(sb_url.strip(), sb_key.strip())
            if origen == "Lectura en vivo desde Supabase" and cliente_guardar is not None:
                payload_dev = {
                    "nombre_cliente": st.session_state.get("usuario_actual", "Propietario"),
                    "distribuidora_activa": dist_guardar,
                    "limite_t1": float(lim_t1_cfg),
                    "tarifa_t1": float(tar_t1_cfg),
                    "limite_t2": float(lim_t2_cfg),
                    "tarifa_t2": float(tar_t2_cfg),
                    "umbral_kwh": float(umbral_cfg),
                    "tarifa_t3": float(tar_t3_cfg),
                    "tarifa_alta_rd": float(tar_alta_cfg),
                    "limite_cf_bajo": float(lim_cf_cfg),
                    "cargo_fijo_bajo": float(cf_bajo_cfg),
                    "cargo_fijo_alto": float(cf_alto_cfg),
                    "dia_corte_ciclo": int(dia_corte_cfg),
                    "temp_alerta_c": float(temp_alerta_cfg),
                    "nombre_k1": n_k1.strip() or "Relé K1",
                    "nombre_k2": n_k2.strip() or "Relé K2",
                    "nombre_k3": n_k3.strip() or "Relé K3",
                    "nombre_k4": n_k4.strip() or "Relé K4",
                }
                ok_sync, err_sync = guardar_config_dispositivo_supabase(
                    cliente_guardar, dev_id.strip() or "ESP32_RD_001", payload_dev
                )
                if ok_sync:
                    st.session_state["nube_cargada_device"] = dev_id.strip() or "ESP32_RD_001"
                    st.success(f"Configuración guardada y sincronizada en Supabase ({dist_guardar}).")
                else:
                    st.warning(f"Guardado en sesión local, pero no se pudo escribir en Supabase: {err_sync}")
            else:
                st.success(f"Configuración guardada en la sesión ({dist_guardar}).")
            st.rerun()
    with btn_g2:
        if st.button("↩️ Restaurar Referencia", use_container_width=True):
            for k_def, v_def in DEFAULT_TARIFA_BTS1.items():
                st.session_state[k_def] = v_def
            st.session_state["sim_sobre_700_kwh"] = 750
            st.rerun()

    if usando_datos_vivos and cliente_sb is not None:
        with st.container(border=True):
            st.markdown("#### 4. Acciones de Mantenimiento en la Nube")
            b1, b2 = st.columns(2)
            if b1.button("📅 Reiniciar Ciclo Mensual kWh", use_container_width=True):
                if enviar_comando_supabase(cliente_sb, st.session_state["device_id"], {"reset_ciclo_solicitado": True}):
                    st.success("Reinicio de ciclo enviado al dispositivo.")
            if b2.button("🔄 Rearmar Protección Circuito K3", use_container_width=True):
                if enviar_comando_supabase(cliente_sb, st.session_state["device_id"], {"reset_falla_motor_solicitado": True}):
                    st.success("Solicitud de rearme enviada al dispositivo.")


# ==================== VISTA 5: ADMINISTRADOR (DISEÑO PORTAL UNIFICADO) ====================
def vista_administrador() -> None:
    if not permisos_actuales.get("ver_administrador", False):
        st.error("No tienes permisos para acceder al panel de Administrador.")
        return

    renderizar_banner_estado()

    cuentas = st.session_state.get("usuarios_registrados") or cargar_usuarios_locales()
    st.session_state["usuarios_registrados"] = cuentas
    hist_ses = st.session_state.get("historial_sesiones")
    if hist_ses is None:
        hist_ses = cargar_historial_sesiones()
        st.session_state["historial_sesiones"] = hist_ses

    correo_activo = str(st.session_state.get("email_actual", "")).strip().lower()
    usr_activo_lbl = st.session_state.get("username_actual") or st.session_state.get("usuario_actual", "Admin")

    # ---- ENCABEZADO CON BARRA VERTICAL AZUL (ESTILO PORTAL) ----
    st.markdown(
        limpiar_html(
            """
            <div class="admin-hero-bar">
                <div class="admin-hero-title">🛡️ Usuarios Registrados, Contraseñas e Historial de Accesos</div>
                <div class="admin-hero-sub">
                    Administra las cuentas autorizadas del portal, edita contraseñas olvidadas,
                    controla los permisos de visibilidad y consulta la auditoría de ingresos.
                </div>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )

    # ---- 4 TARJETAS KPI CON BORDE SUPERIOR DE ACENTO ----
    total_usuarios = len(cuentas)
    admins_internos = sum(
        1 for c, d in cuentas.items()
        if c != ADMIN_PRINCIPAL_EMAIL
        and normalizar_permisos_usuario(d.get("permisos"), False)["ver_administrador"]
    )
    principal_user = cuentas.get(ADMIN_PRINCIPAL_EMAIL, {}).get("username", "Admin")
    accesos_validos = [h for h in hist_ses if h.get("evento") in ("Inicio de sesión", "Cuenta creada")]
    total_accesos = len(accesos_validos)
    ultimo_reg = accesos_validos[0] if accesos_validos else (hist_ses[0] if hist_ses else None)
    if ultimo_reg is not None:
        f_ult, h_ult = formatear_fecha_hora_12h(ultimo_reg)
        txt_ult_fecha = f"{f_ult} {h_ult}"
        txt_ult_usr = f"@{html.escape(str(ultimo_reg.get('usuario') or '—'))}"
    else:
        txt_ult_fecha = "Sin registros"
        txt_ult_usr = f"@{html.escape(str(usr_activo_lbl))}"

    st.markdown(
        limpiar_html(
            f"""
            <div class="admin-kpi-grid">
              <div class="admin-kpi-card top-navy">
                <div class="admin-kpi-hdr">👥 Usuarios Registrados</div>
                <div class="admin-kpi-num">{total_usuarios}</div>
                <span class="admin-kpi-pill blue">Cuentas activas en el portal</span>
              </div>
              <div class="admin-kpi-card top-blue">
                <div class="admin-kpi-hdr">🛡️ Admins Internos</div>
                <div class="admin-kpi-num">{admins_internos}</div>
                <span class="admin-kpi-pill blue">Más 1 cuenta Principal (@{html.escape(str(principal_user))})</span>
              </div>
              <div class="admin-kpi-card top-green">
                <div class="admin-kpi-hdr">📜 Total Accesos</div>
                <div class="admin-kpi-num">{total_accesos}</div>
                <span class="admin-kpi-pill green">Ingresos registrados en auditoría</span>
              </div>
              <div class="admin-kpi-card top-teal">
                <div class="admin-kpi-hdr">🕒 Último Ingreso</div>
                <div class="admin-kpi-num date-val">{html.escape(txt_ult_fecha)}</div>
                <span class="admin-kpi-pill blue">{txt_ult_usr}</span>
              </div>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )

    # ==================== BLOQUE 1: USUARIOS REGISTRADOS (DISEÑO FILAS TARJETA) ====================
    with st.expander("👥 Usuarios Registrados", expanded=True):
        top_l, top_r = st.columns([2.5, 1.0], gap="small")
        with top_l:
            st.markdown(
                f"📌 **Total registrados:** `{total_usuarios}` usuario(s) — Pulsa 🔑 para editar/restablecer "
                "la contraseña, ✏️ para editar datos o 🛡️ para gestionar permisos de cualquier usuario."
            )
        with top_r:
            mostrar_claves = st.checkbox("👁️ Mostrar contraseñas", value=False, key="adm_chk_ver_pass")

        # Cabecera de columnas limpia (columnas amplias para botones sin recorte)
        h_cols = st.columns([0.92, 1.65, 1.05, 0.90, 0.72, 0.72, 0.72, 0.52], gap="small")
        hdr_specs = [
            "USUARIO", "NOMBRE COMPLETO", "CONTRASEÑA", "ROL",
            "EDITAR", "CLAVE", "PERMISOS", "🗑️",
        ]
        for hc, htxt in zip(h_cols, hdr_specs):
            align_c = "center" if htxt in ("EDITAR", "CLAVE", "PERMISOS", "🗑️") else "left"
            hc.markdown(
                f'<div class="admin-tbl-hdr" style="text-align:{align_c};">{htxt}</div>',
                unsafe_allow_html=True,
            )

        correo_edit_sel = st.session_state.get("admin_editar_correo", "")
        correo_pass_sel = st.session_state.get("admin_pass_correo", "")
        correo_perm_sel = st.session_state.get("admin_perm_correo", "")

        lista_cuentas = list(cuentas.items())
        for idx_u, (c_key, u_dat) in enumerate(lista_cuentas):
            es_principal = (c_key == ADMIN_PRINCIPAL_EMAIL)
            p_u = normalizar_permisos_usuario(u_dat.get("permisos"), es_principal)
            clave_vis = html.escape(_revelar_password(u_dat)) if mostrar_claves else "••••"
            usr_esc = html.escape(str(u_dat.get("username", "—")))
            nom_esc = html.escape(str(u_dat.get("nombre", "—")))
            cor_esc = html.escape(c_key)

            if es_principal:
                rol_html = '<span class="admin-role-text">👑 Principal</span>'
            elif p_u["ver_administrador"]:
                rol_html = '<span class="admin-role-text">🛡️ Admin</span>'
            else:
                rol_html = '<span class="admin-role-text">👤 Usuario</span>'

            with st.container(border=True):
                c1, c2, c3, c4, c5, c6, c7, c8 = st.columns(
                    [0.92, 1.65, 1.05, 0.90, 0.72, 0.72, 0.72, 0.52], gap="small"
                )
                with c1:
                    st.markdown(f'<span class="admin-user-chip">{usr_esc}</span>', unsafe_allow_html=True)
                with c2:
                    st.markdown(
                        f'<div class="admin-name-cell">{nom_esc}</div>'
                        f'<div class="admin-email-sub">{cor_esc}</div>',
                        unsafe_allow_html=True,
                    )
                with c3:
                    st.markdown(
                        f'<span class="admin-pass-inline">🔑 {clave_vis}</span>',
                        unsafe_allow_html=True,
                    )
                with c4:
                    st.markdown(rol_html, unsafe_allow_html=True)
                with c5:
                    if st.button(
                        "✏️",
                        key=f"adm_btn_edit_{idx_u}",
                        type="primary" if correo_edit_sel == c_key else "secondary",
                        help="Editar usuario y nombre",
                        use_container_width=True,
                    ):
                        st.session_state["admin_editar_correo"] = "" if correo_edit_sel == c_key else c_key
                        st.session_state["admin_pass_correo"] = ""
                        st.session_state["admin_perm_correo"] = ""
                        st.rerun()
                with c6:
                    if st.button(
                        "🔑",
                        key=f"adm_btn_pass_{idx_u}",
                        type="primary" if correo_pass_sel == c_key else "secondary",
                        help="Cambiar o restablecer contraseña",
                        use_container_width=True,
                    ):
                        st.session_state["admin_pass_correo"] = "" if correo_pass_sel == c_key else c_key
                        st.session_state["admin_editar_correo"] = ""
                        st.session_state["admin_perm_correo"] = ""
                        st.rerun()
                with c7:
                    if st.button(
                        "👑" if es_principal else "🛡️",
                        key=f"adm_btn_perm_{idx_u}",
                        type="primary" if correo_perm_sel == c_key else "secondary",
                        help="Configurar permisos de botones (Configuración / Administrador)",
                        use_container_width=True,
                    ):
                        st.session_state["admin_perm_correo"] = "" if correo_perm_sel == c_key else c_key
                        st.session_state["admin_editar_correo"] = ""
                        st.session_state["admin_pass_correo"] = ""
                        st.rerun()
                with c8:
                    bloqueado_del = es_principal or (c_key == correo_activo)
                    if bloqueado_del:
                        st.markdown(
                            '<div style="text-align:center; padding-top:7px; font-size:1.0rem;" title="Cuenta protegida">🔒</div>',
                            unsafe_allow_html=True,
                        )
                    else:
                        if st.button("🗑️", key=f"adm_btn_del_{idx_u}", help="Eliminar cuenta", use_container_width=True):
                            nom_borrado = u_dat.get("nombre", "")
                            usr_borrado = u_dat.get("username", "")
                            ok_del, msg_del = eliminar_usuario_admin(cuentas, c_key, correo_activo)
                            if ok_del:
                                registrar_evento_sesion(
                                    hist_ses,
                                    evento="Usuario eliminado",
                                    usuario=usr_activo_lbl,
                                    nombre=st.session_state.get("usuario_actual", ""),
                                    correo=correo_activo,
                                    detalle=f"Eliminó la cuenta {usr_borrado} ({nom_borrado} · {c_key}).",
                                    rol=rol_actual_txt,
                                )
                                st.session_state["usuarios_registrados"] = cuentas
                                st.session_state["historial_sesiones"] = hist_ses
                                st.session_state["admin_editar_correo"] = ""
                                st.session_state["admin_pass_correo"] = ""
                                st.session_state["admin_perm_correo"] = ""
                                st.toast(msg_del)
                                st.rerun()
                            else:
                                st.error(msg_del)

                # ---- Sub-panel inline: EDITAR USUARIO ----
                if correo_edit_sel == c_key:
                    st.divider()
                    st.markdown(f"**✏️ Editar cuenta: `{u_dat.get('username', '')}`**")
                    e1, e2 = st.columns(2, gap="small")
                    ed_usr = e1.text_input("Usuario", value=u_dat.get("username", ""), key=f"ed_usr_{idx_u}")
                    ed_nom = e2.text_input("Nombre completo", value=u_dat.get("nombre", ""), key=f"ed_nom_{idx_u}")
                    e3, e4, e5 = st.columns([1.4, 1.0, 1.0], gap="small")
                    ed_cor = e3.text_input(
                        "Correo electrónico",
                        value=c_key,
                        disabled=es_principal,
                        key=f"ed_cor_{idx_u}",
                    )
                    dists_l = list(TARIFAS_DISTRIBUIDORAS.keys())
                    idx_d_ed = dists_l.index(u_dat.get("distribuidora", "Edesur")) if u_dat.get("distribuidora") in dists_l else 0
                    ed_dist = e4.selectbox("Distribuidora", dists_l, index=idx_d_ed, key=f"ed_dist_{idx_u}")
                    ed_dev = e5.text_input("ID Dispositivo", value=u_dat.get("device_id", "ESP32_RD_001"), key=f"ed_dev_{idx_u}")

                    eb1, eb2 = st.columns([1.5, 1.0], gap="small")
                    if eb1.button("💾 Guardar Cambios", key=f"ed_save_{idx_u}", type="primary", use_container_width=True):
                        ok_ed, msg_ed, nuevo_c_key = editar_usuario_admin(
                            cuentas, c_key, ed_usr, ed_nom, ed_cor, ed_dist, ed_dev
                        )
                        if ok_ed:
                            if c_key == correo_activo:
                                st.session_state["email_actual"] = nuevo_c_key
                                st.session_state["username_actual"] = cuentas[nuevo_c_key]["username"]
                                st.session_state["usuario_actual"] = cuentas[nuevo_c_key]["nombre"]
                                st.session_state["device_id"] = cuentas[nuevo_c_key]["device_id"]
                            registrar_evento_sesion(
                                hist_ses,
                                evento="Edición de usuario",
                                usuario=usr_activo_lbl,
                                nombre=st.session_state.get("usuario_actual", ""),
                                correo=correo_activo,
                                detalle=f"Editó perfil de {ed_usr} ({ed_nom} · {nuevo_c_key}).",
                                rol=rol_actual_txt,
                            )
                            st.session_state["usuarios_registrados"] = cuentas
                            st.session_state["historial_sesiones"] = hist_ses
                            st.session_state["admin_editar_correo"] = ""
                            st.success(msg_ed)
                            st.rerun()
                        else:
                            st.error(msg_ed)
                    if eb2.button("Cancelar", key=f"ed_cancel_{idx_u}", use_container_width=True):
                        st.session_state["admin_editar_correo"] = ""
                        st.rerun()

                # ---- Sub-panel inline: CAMBIAR / RESTABLECER CONTRASEÑA ----
                if correo_pass_sel == c_key:
                    st.divider()
                    st.markdown(f"**🔑 Cambiar contraseña de `{u_dat.get('username', '')}` ({u_dat.get('nombre', '')})**")
                    cp1, cp2 = st.columns(2, gap="small")
                    np1 = cp1.text_input("Nueva contraseña", type="password", placeholder="Mínimo 6 caracteres", key=f"adm_np1_{idx_u}")
                    np2 = cp2.text_input("Confirmar nueva contraseña", type="password", placeholder="Repite la contraseña", key=f"adm_np2_{idx_u}")
                    pb_s, pb_c = st.columns([1.5, 1.0], gap="small")
                    if pb_s.button("💾 Actualizar Contraseña", key=f"adm_psave_{idx_u}", type="primary", use_container_width=True):
                        ok_p, msg_p = restablecer_contrasena_cuenta(cuentas, c_key, np1, np2)
                        if ok_p:
                            registrar_evento_sesion(
                                hist_ses,
                                evento="Cambio de contraseña",
                                usuario=usr_activo_lbl,
                                nombre=st.session_state.get("usuario_actual", ""),
                                correo=correo_activo,
                                detalle=f"Actualizó la contraseña del usuario {u_dat.get('username', '')} ({c_key}).",
                                rol=rol_actual_txt,
                            )
                            st.session_state["usuarios_registrados"] = cuentas
                            st.session_state["historial_sesiones"] = hist_ses
                            st.session_state["admin_pass_correo"] = ""
                            st.success(f"Contraseña actualizada para {u_dat.get('username', '')}.")
                            st.rerun()
                        else:
                            st.error(msg_p)
                    if pb_c.button("Cancelar", key=f"adm_pcancel_{idx_u}", use_container_width=True):
                        st.session_state["admin_pass_correo"] = ""
                        st.rerun()

                # ---- Sub-panel inline: PERMISOS DE VISIBILIDAD INDIVIDUAL ----
                if correo_perm_sel == c_key:
                    st.divider()
                    st.markdown(f"**🛡️ Permisos de visibilidad para `{u_dat.get('username', '')}`**")
                    ip1, ip2, ip3, ip4 = st.columns(4, gap="small")
                    in_cfg = ip1.toggle("⚙️ Configuración", value=p_u["ver_configuracion"], key=f"in_perm_cfg_{idx_u}")
                    in_adm = ip2.toggle("🛡️ Administrador", value=p_u["ver_administrador"], disabled=es_principal, key=f"in_perm_adm_{idx_u}")
                    in_sim = ip3.toggle("🧪 Simulador", value=p_u["ver_simulador"], key=f"in_perm_sim_{idx_u}")
                    in_cir = ip4.toggle("🎛️ Circuitos", value=p_u["ver_circuitos"], key=f"in_perm_cir_{idx_u}")
                    nuevo_p_in = {
                        "ver_configuracion": bool(in_cfg),
                        "ver_administrador": bool(in_adm),
                        "ver_simulador": bool(in_sim),
                        "ver_circuitos": bool(in_cir),
                    }
                    if nuevo_p_in != p_u:
                        ok_pi, msg_pi = actualizar_permisos_usuario_admin(cuentas, c_key, nuevo_p_in)
                        if ok_pi:
                            registrar_evento_sesion(
                                hist_ses,
                                evento="Cambio de permisos",
                                usuario=usr_activo_lbl,
                                nombre=st.session_state.get("usuario_actual", ""),
                                correo=correo_activo,
                                detalle=(
                                    f"Permisos de {u_dat.get('username', '')}: "
                                    f"Config={'ON' if in_cfg else 'OFF'}, Admin={'ON' if in_adm else 'OFF'}, "
                                    f"Sim={'ON' if in_sim else 'OFF'}, Circ={'ON' if in_cir else 'OFF'}."
                                ),
                                rol=rol_actual_txt,
                            )
                            st.session_state["usuarios_registrados"] = cuentas
                            st.session_state["historial_sesiones"] = hist_ses
                            st.toast(f"Permisos actualizados para {u_dat.get('username', '')}")
                            st.rerun()
                        else:
                            st.error(msg_pi)

        st.markdown(
            limpiar_html(
                f"""
                <div class="admin-note-footer">
                    Nota: las cuentas se almacenan localmente en <code>usuarios_guardian.json</code> para poder
                    consultarlas y restablecerlas desde este panel. Resguarda el acceso al archivo y cambia la clave
                    inicial de <code>@{html.escape(str(principal_user))}</code>.
                </div>
                """
            ),
            unsafe_allow_html=True,
        )

        # Expander interno para crear nuevo usuario (idéntico al diseño del portal)
        with st.expander("➕ Crear Nuevo Usuario desde Administración", expanded=False):
            an1, an2 = st.columns(2, gap="small")
            a_nom = an1.text_input("Nombre(s)", placeholder="Ej. Carlos", key="adm_new_nom")
            a_ape = an2.text_input("Apellido(s)", placeholder="Ej. Santana", key="adm_new_ape")
            a_usr_auto = generar_usuario_automatico(a_nom, a_ape, cuentas)
            st.session_state["adm_new_usr_prev"] = a_usr_auto
            au1, au2 = st.columns(2, gap="small")
            au1.text_input(
                "Usuario asignado (automático)",
                placeholder="Ej. CSantana",
                disabled=True,
                key="adm_new_usr_prev",
            )
            a_dist = au2.selectbox("Distribuidora", list(TARIFAS_DISTRIBUIDORAS.keys()), key="adm_new_dist")
            a_email = st.text_input("Correo electrónico", placeholder="usuario@correo.com", key="adm_new_email")
            ap1, ap2 = st.columns(2, gap="small")
            a_p1 = ap1.text_input("Contraseña", type="password", placeholder="Mínimo 6 caracteres", key="adm_new_p1")
            a_p2 = ap2.text_input("Confirmar contraseña", type="password", placeholder="Repite contraseña", key="adm_new_p2")
            ac1, ac2 = st.columns(2, gap="small")
            a_perm_cfg = ac1.toggle("Mostrar botón ⚙️ Configuración", value=False, key="adm_new_perm_cfg")
            a_perm_adm = ac2.toggle("Mostrar botón 🛡️ Administrador", value=False, key="adm_new_perm_adm")

            if st.button("Crear Usuario", key="adm_btn_crear_usr", type="primary", use_container_width=True):
                perm_nuevo_adm = {
                    "ver_configuracion": bool(a_perm_cfg),
                    "ver_administrador": bool(a_perm_adm),
                    "ver_simulador": True,
                    "ver_circuitos": True,
                }
                ok_cn, msg_cn, obj_cn = registrar_nueva_cuenta(
                    cuentas, a_nom, a_ape, a_email, a_p1, a_p2, a_dist, permisos_iniciales=perm_nuevo_adm
                )
                if ok_cn and obj_cn is not None:
                    registrar_evento_sesion(
                        hist_ses,
                        evento="Cuenta creada",
                        usuario=usr_activo_lbl,
                        nombre=st.session_state.get("usuario_actual", ""),
                        correo=correo_activo,
                        detalle=f"Creó el usuario {obj_cn['username']} ({obj_cn['email']}) desde Administración.",
                        rol=rol_actual_txt,
                    )
                    st.session_state["usuarios_registrados"] = cuentas
                    st.session_state["historial_sesiones"] = hist_ses
                    st.success(msg_cn)
                    st.rerun()
                else:
                    st.error(msg_cn)

    # ==================== BLOQUE 2: PERMISOS GLOBALES Y VISIBILIDAD DE BOTONES ====================
    with st.expander("🔐 Permisos de Visibilidad (Ocultar Configuración y Administrador a Usuarios)", expanded=False):
        st.caption(
            "Activa o desactiva qué botones ven los usuarios en la barra lateral izquierda. "
            "También puedes ajustar cada cuenta individualmente pulsando 🛡️ en su fila."
        )

        qa1, qa2 = st.columns(2, gap="small")
        if qa1.button("🔒 Ocultar Configuración y Admin a usuarios", key="adm_bulk_hide", use_container_width=True):
            cambiados = 0
            for c_k, u_d in cuentas.items():
                if c_k == ADMIN_PRINCIPAL_EMAIL or c_k == correo_activo:
                    continue
                p_cur = normalizar_permisos_usuario(u_d.get("permisos"), False)
                p_cur["ver_configuracion"] = False
                p_cur["ver_administrador"] = False
                ok_b, _ = actualizar_permisos_usuario_admin(cuentas, c_k, p_cur)
                if ok_b:
                    cambiados += 1
            registrar_evento_sesion(
                hist_ses,
                evento="Cambio de permisos",
                usuario=usr_activo_lbl,
                nombre=st.session_state.get("usuario_actual", ""),
                correo=correo_activo,
                detalle=f"Ocultó botones Configuración y Administrador a {cambiados} usuario(s).",
                rol=rol_actual_txt,
            )
            st.session_state["usuarios_registrados"] = cuentas
            st.session_state["historial_sesiones"] = hist_ses
            st.success(f"Permisos restringidos en {cambiados} cuenta(s) de usuario.")
            st.rerun()

        if qa2.button("🔓 Permitir Configuración a todos los usuarios", key="adm_bulk_show_cfg", use_container_width=True):
            cambiados = 0
            for c_k, u_d in cuentas.items():
                p_cur = normalizar_permisos_usuario(u_d.get("permisos"), c_k == ADMIN_PRINCIPAL_EMAIL)
                p_cur["ver_configuracion"] = True
                ok_b, _ = actualizar_permisos_usuario_admin(cuentas, c_k, p_cur)
                if ok_b:
                    cambiados += 1
            registrar_evento_sesion(
                hist_ses,
                evento="Cambio de permisos",
                usuario=usr_activo_lbl,
                nombre=st.session_state.get("usuario_actual", ""),
                correo=correo_activo,
                detalle=f"Habilitó botón Configuración a {cambiados} cuenta(s).",
                rol=rol_actual_txt,
            )
            st.session_state["usuarios_registrados"] = cuentas
            st.session_state["historial_sesiones"] = hist_ses
            st.success("Botón Configuración habilitado para todos los usuarios.")
            st.rerun()

        st.divider()
        st.markdown("**Permisos por cuenta:**")
        for idx_p, (c_key, u_dat) in enumerate(lista_cuentas):
            es_admin_p = (c_key == ADMIN_PRINCIPAL_EMAIL)
            p_act = normalizar_permisos_usuario(u_dat.get("permisos"), es_admin_p)
            st.markdown(
                f"**{html.escape(str(u_dat.get('username', '—')))}** — {html.escape(str(u_dat.get('nombre', '—')))} "
                f"<span style='color:#64748B; font-size:0.82rem;'>({html.escape(c_key)})</span>",
                unsafe_allow_html=True,
            )
            pc1, pc2, pc3, pc4 = st.columns(4, gap="small")
            nv_cfg = pc1.toggle("⚙️ Configuración", value=p_act["ver_configuracion"], key=f"perm_cfg_{idx_p}_{c_key}")
            nv_adm = pc2.toggle("🛡️ Administrador", value=p_act["ver_administrador"], disabled=es_admin_p, key=f"perm_adm_{idx_p}_{c_key}")
            nv_sim = pc3.toggle("🧪 Simulador", value=p_act["ver_simulador"], key=f"perm_sim_{idx_p}_{c_key}")
            nv_cir = pc4.toggle("🎛️ Circuitos", value=p_act["ver_circuitos"], key=f"perm_cir_{idx_p}_{c_key}")
            nuevo_dict_p = {
                "ver_configuracion": bool(nv_cfg),
                "ver_administrador": bool(nv_adm),
                "ver_simulador": bool(nv_sim),
                "ver_circuitos": bool(nv_cir),
            }
            if nuevo_dict_p != p_act:
                ok_up, msg_up = actualizar_permisos_usuario_admin(cuentas, c_key, nuevo_dict_p)
                if ok_up:
                    registrar_evento_sesion(
                        hist_ses,
                        evento="Cambio de permisos",
                        usuario=usr_activo_lbl,
                        nombre=st.session_state.get("usuario_actual", ""),
                        correo=correo_activo,
                        detalle=(
                            f"Permisos de {u_dat.get('username', '')}: "
                            f"Config={'ON' if nv_cfg else 'OFF'}, Admin={'ON' if nv_adm else 'OFF'}, "
                            f"Sim={'ON' if nv_sim else 'OFF'}, Circ={'ON' if nv_cir else 'OFF'}."
                        ),
                        rol=rol_actual_txt,
                    )
                    st.session_state["usuarios_registrados"] = cuentas
                    st.session_state["historial_sesiones"] = hist_ses
                    st.toast(f"Permisos actualizados para {u_dat.get('username', '')}")
                    st.rerun()
                else:
                    st.error(msg_up)
            if idx_p < len(lista_cuentas) - 1:
                st.markdown("<hr style='margin:6px 0; border-color:#F1F5F9;'>", unsafe_allow_html=True)

        st.divider()
        st.markdown("**Permisos predeterminados al registrarse desde 'Crear Cuenta':**")
        pdef = st.session_state.get("permisos_defecto_nuevos") or cargar_permisos_defecto()
        d1, d2, d3, d4 = st.columns(4, gap="small")
        nd_cfg = d1.toggle("Mostrar ⚙️ Configuración", value=bool(pdef.get("ver_configuracion", False)), key="pdef_cfg")
        nd_adm = d2.toggle("Mostrar 🛡️ Administrador", value=bool(pdef.get("ver_administrador", False)), key="pdef_adm")
        nd_sim = d3.toggle("Mostrar 🧪 Simulador", value=bool(pdef.get("ver_simulador", True)), key="pdef_sim")
        nd_cir = d4.toggle("Mostrar 🎛️ Circuitos", value=bool(pdef.get("ver_circuitos", True)), key="pdef_cir")
        nuevo_pdef = {
            "ver_configuracion": bool(nd_cfg),
            "ver_administrador": bool(nd_adm),
            "ver_simulador": bool(nd_sim),
            "ver_circuitos": bool(nd_cir),
        }
        if nuevo_pdef != pdef:
            guardar_permisos_defecto(nuevo_pdef)
            st.session_state["permisos_defecto_nuevos"] = nuevo_pdef
            st.toast("Permisos predeterminados actualizados.")
            st.rerun()

    # ==================== BLOQUE 3: HISTORIAL DE ACCESOS (AUDITORÍA) ====================
    hist_filtrado = list(hist_ses[:100])

    with st.expander(f"📜 Historial de Accesos (Auditoría — últimos {len(hist_filtrado)})", expanded=True):
        if not hist_filtrado:
            st.info("Aún no hay accesos registrados en el historial.")
        else:
            filas_html_aud = []
            filas_excel_aud = []
            n_tot_f = len(hist_filtrado)
            for idx_h, reg_h in enumerate(hist_filtrado):
                id_num = n_tot_f - idx_h
                f_str, h_str = formatear_fecha_hora_12h(reg_h)
                u_h = str(reg_h.get("usuario", "—"))
                n_h = str(reg_h.get("nombre", "—"))
                e_h = str(reg_h.get("evento", "Inicio de sesión"))
                d_h = str(reg_h.get("detalle", ""))

                cls_evt = (
                    "audit-evt-err" if "fallido" in e_h.lower() or "eliminado" in e_h.lower()
                    else ("audit-evt-warn" if "cambio" in e_h.lower() or "recuperación" in e_h.lower() or "cierre" in e_h.lower()
                          else "audit-evt-ok")
                )
                filas_html_aud.append(
                    f"<tr>"
                    f"<td>{id_num}</td>"
                    f"<td>{html.escape(u_h)}</td>"
                    f"<td>{html.escape(n_h)}</td>"
                    f"<td class='{cls_evt}'>{html.escape(e_h)}</td>"
                    f"<td>{html.escape(f_str)}</td>"
                    f"<td>{html.escape(h_str)}</td>"
                    f"</tr>"
                )
                filas_excel_aud.append({
                    "Fecha y Hora (RD)": f"{f_str} {h_str}",
                    "Usuario": u_h,
                    "Nombre": n_h,
                    "Correo": str(reg_h.get("correo", "—")),
                    "Rol": str(reg_h.get("rol", "—")),
                    "Evento": e_h,
                    "Detalle": d_h,
                })

            tabla_aud_html = (
                '<div class="audit-table-wrap">'
                '<table class="audit-table">'
                '<thead><tr>'
                '<th>id</th><th>username</th><th>name</th><th>event</th><th>date</th><th>time</th>'
                '</tr></thead>'
                f'<tbody>{"".join(filas_html_aud)}</tbody>'
                '</table>'
                '</div>'
            )
            st.markdown(limpiar_html(tabla_aud_html), unsafe_allow_html=True)

            xlsx_ses, err_ses = generar_excel_historial_sesiones(pd.DataFrame(filas_excel_aud))
            if xlsx_ses is not None:
                st.download_button(
                    "📊 Descargar Historial de Accesos (Excel .xlsx)",
                    data=xlsx_ses,
                    file_name="historial_accesos_guardian.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                )
            else:
                st.warning(err_ses)

    # ==================== BLOQUE 4: CÓDIGO DE INVITACIÓN PARA 'CREAR CUENTA' (OPCIONAL) ====================
    with st.expander("🔐 Código de Invitación para 'Crear Cuenta' (Opcional)", expanded=False):
        st.caption(
            "Si estableces un código de invitación, cualquier persona que quiera registrarse desde "
            "'Crear Cuenta' deberá ingresarlo. Déjalo vacío para permitir registro libre."
        )
        cod_actual = str(st.session_state.get("codigo_invitacion_registro", "") or cargar_codigo_invitacion())
        ci1, ci2 = st.columns([2.0, 1.0], gap="small")
        nuevo_cod_inv = ci1.text_input(
            "Código de invitación activo",
            value=cod_actual,
            placeholder="Vacío = registro abierto (ej. GUARDIAN2026)",
            key="adm_inp_cod_inv",
        )
        with ci2:
            st.markdown("<div style='height:27px;'></div>", unsafe_allow_html=True)
            if st.button("💾 Guardar Código", key="adm_btn_save_cod_inv", type="primary", use_container_width=True):
                pdef_cur = st.session_state.get("permisos_defecto_nuevos") or cargar_permisos_defecto()
                guardar_permisos_defecto(pdef_cur, codigo_invitacion=nuevo_cod_inv.strip())
                st.session_state["codigo_invitacion_registro"] = nuevo_cod_inv.strip()
                if nuevo_cod_inv.strip():
                    st.success(f"Código de invitación activado: `{nuevo_cod_inv.strip()}`")
                else:
                    st.info("Código de invitación desactivado (registro libre).")
                st.rerun()


# ==================== ENRUTADOR DE VISTAS Y AUTO-REFRESCO 24/7 ====================
vista = st.session_state["vista_actual"]
if vista == "panel":
    vista_panel_principal()
elif vista == "historial":
    vista_historial_habitos()
elif vista == "circuitos" and permisos_actuales.get("ver_circuitos", True):
    vista_control_circuitos()
elif vista == "calidad":
    vista_calidad_red()
elif vista == "tarifas":
    vista_tabla_tarifas()
elif vista == "simulador" and permisos_actuales.get("ver_simulador", True):
    vista_simulador()
elif vista == "configuracion" and permisos_actuales.get("ver_configuracion", False):
    vista_configuracion()
elif vista == "administrador" and permisos_actuales.get("ver_administrador", False):
    vista_administrador()
else:
    st.session_state["vista_actual"] = "panel"
    vista_panel_principal()

# Auto-refresco no intrusivo en vistas de monitoreo en vivo (requiere Streamlit >= 1.37)
auto_ref_s = int(st.session_state.get("auto_refresh_s", 0))
if (
    st.session_state["origen_datos"] == "Lectura en vivo desde Supabase"
    and auto_ref_s > 0
    and vista in ("panel", "historial", "circuitos", "calidad", "tarifas")
    and hasattr(st, "fragment")
):
    @st.fragment(run_every=timedelta(seconds=auto_ref_s))
    def _pulso_actualizacion_247() -> None:
        clave_pulso = f"_pulso_count_{vista}_{auto_ref_s}"
        n = int(st.session_state.get(clave_pulso, 0))
        st.session_state[clave_pulso] = n + 1
        if n > 0:
            st.rerun()

    _pulso_actualizacion_247()
