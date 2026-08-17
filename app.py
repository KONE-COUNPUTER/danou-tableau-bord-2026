"""
Tableau de bord territorial — Commune rurale de Danou (GAMS-MALI)
------------------------------------------------------------------
Lit trois classeurs Excel :
  - villages_danou.xlsx  (coordonnees GPS et population RGPH5 2023)
  - budget_pdesc.xlsx    (budget PDESC 2023-2027 par secteur / financement)
  - villages_infos.xlsx  (distance, hameaux, leaders, patrimoine par village)

Lancement :
    pip install -r requirements.txt
    streamlit run app.py
"""

import pandas as pd
import streamlit as st
import folium
import plotly.express as px
import plotly.graph_objects as go
from streamlit_folium import st_folium

VILLAGES_PATH = "villages_danou.xlsx"
BUDGET_PATH = "budget_pdesc.xlsx"
INFOS_PATH = "villages_infos.xlsx"

# ---------------- Palette (mode sombre) ----------------
PARCHMENT = "#1B2228"        # fond principal (sombre)
PARCHMENT_DARK = "#242C33"   # fond des cartes/onglets (légèrement plus clair)
CLAY = "#DD7E52"             # terre cuite éclaircie pour contraste sur fond sombre
CLAY_DARK = "#E8A17C"        # accent clair (labels, eyebrow)
INDIGO = "#3A4B58"           # bleu-gris moyen (onglet sélectionné, titres)
SAGE = "#93A87E"             # sauge éclaircie
OCHRE = "#DDBB6E"            # ocre éclairci
INK = "#EDE6D8"              # texte clair sur fond sombre
LINE = "#3A434B"             # lignes/bordures discrètes
MARKER_STROKE = "#F5F0E6"    # contour des marqueurs sur la carte (toujours clair)

st.set_page_config(page_title="Danou — Tableau de bord territorial", page_icon="🗺️", layout="wide")

# ---------------- Habillage visuel ----------------
st.markdown(f"""
<style>
  html, body, [class*="css"] {{
    font-family: Georgia, 'Iowan Old Style', serif;
    color: {INK};
  }}
  .stApp {{ background-color: {PARCHMENT}; }}
  .block-container {{ padding-top: 1.6rem; max-width: 1100px; }}
  p, span, label, div {{ color: {INK}; }}

  .dd-eyebrow {{
    font-family: 'Courier New', monospace;
    font-size: 11px; letter-spacing: 2px; text-transform: uppercase;
    color: {CLAY_DARK}; margin-bottom: 2px;
  }}
  .dd-title {{
    font-size: 30px; font-weight: 700; color: {INK}; margin: 0 0 4px 0; line-height: 1.15;
  }}
  .dd-subtitle {{
    font-size: 14px; color: #b8ad98; font-style: italic; margin-bottom: 6px;
  }}
  .dd-banner {{
    background: rgba(221,126,82,0.12); border: 1px solid {CLAY};
    padding: 12px 16px; margin: 14px 0 18px 0; font-size: 13px; line-height: 1.55; color: {INK};
  }}
  .dd-banner b {{ color: {CLAY_DARK}; }}

  /* Onglets */
  .stTabs [data-baseweb="tab-list"] {{ gap: 4px; border-bottom: 1px solid {LINE}; }}
  .stTabs [data-baseweb="tab"] {{
    font-family: 'Courier New', monospace; font-size: 12.5px; letter-spacing: 0.3px;
    background: transparent; border: 1px solid {LINE}; border-bottom: none;
    color: {INK}; padding: 8px 16px; border-radius: 2px 2px 0 0;
  }}
  .stTabs [aria-selected="true"] {{
    background: {CLAY} !important; color: #1B2228 !important; border-color: {CLAY} !important;
  }}
  .stTabs [data-baseweb="tab"] p {{ color: inherit !important; }}

  /* Cartes KPI */
  .dd-kpi {{
    background: {PARCHMENT_DARK}; border: 1px solid {LINE}; padding: 14px 16px; height: 100%;
  }}
  .dd-kpi-label {{
    font-family: 'Courier New', monospace; font-size: 10.5px; letter-spacing: 1px;
    text-transform: uppercase; color: {CLAY_DARK}; margin: 0 0 4px 0;
  }}
  .dd-kpi-value {{ font-size: 26px; font-weight: 700; color: {INK}; margin: 0; line-height: 1.1; }}
  .dd-kpi-sub {{ font-size: 11.5px; color: #a99e8a; margin-top: 3px; }}

  h3 {{ color: {INK} !important; font-size: 17px !important; }}

  /* Tableaux */
  [data-testid="stDataFrame"] {{ border: 1px solid {LINE}; }}

  hr {{ border-color: {LINE} !important; }}
</style>
""", unsafe_allow_html=True)


def kpi(label, value, sub=None):
    html = f"""
    <div class="dd-kpi">
      <p class="dd-kpi-label">{label}</p>
      <p class="dd-kpi-value">{value}</p>
      {f'<p class="dd-kpi-sub">{sub}</p>' if sub else ''}
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)


def plotly_theme(fig, height=420, showlegend=True):
    fig.update_layout(
        height=height,
        showlegend=showlegend,
        plot_bgcolor=PARCHMENT,
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Georgia, serif", color=INK, size=12),
        legend_title_text="",
        margin=dict(l=10, r=10, t=30, b=10),
    )
    fig.update_xaxes(gridcolor=LINE, zerolinecolor=LINE)
    fig.update_yaxes(gridcolor=LINE, zerolinecolor=LINE)
    return fig


@st.cache_data
def load_villages(path):
    df = pd.read_excel(path, sheet_name="Villages Danou", header=3)
    df = df.dropna(subset=["Village"])
    df = df[df["Village"] != "TOTAL COMMUNE DE DANOU"].copy()
    df["Village"] = df["Village"].astype(str)
    df["Croissance_%"] = (
        (df["Population 2023 - Ensemble"] - df["Population 2009 (RGPH4, réf.)"])
        / df["Population 2009 (RGPH4, réf.)"] * 100
    ).round(1)
    return df


@st.cache_data
def load_budget(path):
    secteurs = pd.read_excel(path, sheet_name="Budget_Secteurs")
    financement = pd.read_excel(path, sheet_name="Financement")
    return secteurs, financement


@st.cache_data
def load_infos(path):
    df = pd.read_excel(path, sheet_name="Villages_Infos")
    df = df.fillna("")
    return df


# ---------------- En-tête ----------------
st.markdown('<p class="dd-eyebrow">Commune rurale de Danou · GAMS-MALI</p>', unsafe_allow_html=True)
st.markdown('<p class="dd-title">🗺️ Tableau de bord territorial</p>', unsafe_allow_html=True)
st.markdown('<p class="dd-subtitle">Population RGPH5 2023 · Coordonnées OSM · Budget PDESC 2023-2027</p>', unsafe_allow_html=True)

st.markdown(
    '<div class="dd-banner"><b>Données provisoires.</b> Ce tableau de bord sera mis à jour après '
    "un diagnostic de terrain approfondi (localisation précise des patrimoines et infrastructures, "
    "vérification des effectifs par village, actualisation des priorités budgétaires).</div>",
    unsafe_allow_html=True,
)

try:
    villages = load_villages(VILLAGES_PATH)
    budget_secteurs, financement = load_budget(BUDGET_PATH)
except FileNotFoundError as e:
    st.error(f"Fichier introuvable : {e}. Placez villages_danou.xlsx et budget_pdesc.xlsx dans le même dossier que app.py.")
    st.stop()

try:
    infos = load_infos(INFOS_PATH)
    villages = villages.merge(infos, on="Village", how="left")
    has_infos = True
except FileNotFoundError:
    has_infos = False

tab_carte, tab_demo, tab_budget, tab_acteurs = st.tabs(
    ["🗺️  CARTE & VILLAGES", "👥  DÉMOGRAPHIE", "💰  BUDGET PDESC", "🤝  ACTEURS & PATRIMOINE"]
)

# ================= ONGLET CARTE =================
with tab_carte:
    col_map, col_info = st.columns([2, 1])

    with col_map:
        center = [villages["Latitude"].mean(), villages["Longitude"].mean()]
        m = folium.Map(location=center, zoom_start=11, tiles="CartoDB positron")
        max_pop = villages["Population 2023 - Ensemble"].max()

        for _, v in villages.iterrows():
            is_chef = "chef-lieu" in v["Village"].lower()
            radius = 6 + (v["Population 2023 - Ensemble"] / max_pop) * 18
            popup_html = (
                f"<div style='font-family:Georgia,serif;'>"
                f"<b style='color:{INDIGO};'>{v['Village']}</b><br>"
                f"Population 2023 : <b>{int(v['Population 2023 - Ensemble']):,}</b>".replace(",", " ") + "<br>"
                f"Population 2009 : {int(v['Population 2009 (RGPH4, réf.)']):,}".replace(",", " ") + "<br>"
                f"Croissance : <b style='color:{CLAY};'>+{v['Croissance_%']}%</b>"
            )
            if has_infos:
                if v.get("Distance_chef_lieu_km", "") != "":
                    popup_html += f"<br>Distance au chef-lieu : {v['Distance_chef_lieu_km']} km"
                if v.get("Chef_de_village", ""):
                    popup_html += f"<br>Chef de village : {v['Chef_de_village']}"
            popup_html += "</div>"
            folium.CircleMarker(
                location=[v["Latitude"], v["Longitude"]],
                radius=radius,
                color=MARKER_STROKE,
                weight=2,
                fill=True,
                fill_color=CLAY if is_chef else SAGE,
                fill_opacity=0.88,
                popup=folium.Popup(popup_html, max_width=260),
                tooltip=v["Village"],
            ).add_to(m)

        st_folium(m, use_container_width=True, height=460)
        st.caption("Taille des points proportionnelle à la population 2023 · touche un point pour ses statistiques.")

    with col_info:
        kpi("Villages recensés", len(villages))
        st.write("")
        kpi("Population totale 2023", f"{int(villages['Population 2023 - Ensemble'].sum()):,}".replace(",", " "))
        st.write("")
        kpi("Croissance moyenne 2009-2023", f"+{villages['Croissance_%'].mean():.0f}%")
        st.write("")
        st.markdown("**🏆 Villages à plus forte croissance**")
        top3 = villages.sort_values("Croissance_%", ascending=False).head(3)
        for _, v in top3.iterrows():
            st.markdown(f"- {v['Village']} · **+{v['Croissance_%']}%**")

# ================= ONGLET DEMOGRAPHIE =================
with tab_demo:
    total_23 = villages["Population 2023 - Ensemble"].sum()
    total_09 = villages["Population 2009 (RGPH4, réf.)"].sum()
    c1, c2 = st.columns(2)
    with c1:
        kpi("Population 2023", f"{int(total_23):,}".replace(",", " "), f"+{((total_23 - total_09) / total_09 * 100):.0f}% depuis 2009")
    with c2:
        kpi("Population 2009 (réf. RGPH4)", f"{int(total_09):,}".replace(",", " "))

    st.write("")
    st.subheader("Population par village (2009 → 2023)")
    plot_df = villages.melt(
        id_vars="Village",
        value_vars=["Population 2009 (RGPH4, réf.)", "Population 2023 - Ensemble"],
        var_name="Année", value_name="Population",
    )
    plot_df["Année"] = plot_df["Année"].map({
        "Population 2009 (RGPH4, réf.)": "2009",
        "Population 2023 - Ensemble": "2023",
    })
    fig = px.bar(
        plot_df.sort_values("Population", ascending=True),
        x="Population", y="Village", color="Année", barmode="group",
        orientation="h",
        color_discrete_map={"2009": OCHRE, "2023": CLAY},
    )
    st.plotly_chart(plotly_theme(fig, height=440), use_container_width=True)

    st.subheader("Détail par village")
    st.dataframe(
        villages[["Village", "Population 2009 (RGPH4, réf.)", "Population 2023 - Ensemble", "Croissance_%"]]
        .rename(columns={
            "Population 2009 (RGPH4, réf.)": "Population 2009",
            "Population 2023 - Ensemble": "Population 2023",
            "Croissance_%": "Croissance (%)",
        })
        .sort_values("Population 2023", ascending=False),
        use_container_width=True, hide_index=True,
    )

# ================= ONGLET BUDGET =================
with tab_budget:
    total_budget = budget_secteurs["Montant_Millions_FCFA"].sum()
    kpi("Programme quinquennal 2023-2027", f"{total_budget:,.1f} M FCFA".replace(",", " "), "120+ projets prioritaires · 11 villages consultés")
    st.write("")

    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Répartition par secteur")
        macro = budget_secteurs.groupby("Macro-secteur", as_index=False)["Montant_Millions_FCFA"].sum()
        fig1 = px.pie(
            macro, values="Montant_Millions_FCFA", names="Macro-secteur", hole=0.35,
            color_discrete_sequence=[CLAY, SAGE, OCHRE, INDIGO],
        )
        fig1.update_traces(textinfo="percent+label", textfont_size=11, marker=dict(line=dict(color=PARCHMENT, width=2)))
        st.plotly_chart(plotly_theme(fig1, height=320, showlegend=False), use_container_width=True)

    with c2:
        st.subheader("Sources de financement")
        fig2 = px.pie(
            financement, values="Montant_Millions_FCFA", names="Source", hole=0.55,
            color_discrete_sequence=[CLAY, INDIGO, SAGE],
        )
        fig2.update_traces(textinfo="percent+label", textfont_size=11, marker=dict(line=dict(color=PARCHMENT, width=2)))
        st.plotly_chart(plotly_theme(fig2, height=320, showlegend=False), use_container_width=True)

    st.subheader("Budget par sous-secteur (M FCFA)")
    fig3 = px.bar(
        budget_secteurs.sort_values("Montant_Millions_FCFA", ascending=True),
        x="Montant_Millions_FCFA", y="Sous-secteur", orientation="h",
        color_discrete_sequence=[SAGE],
    )
    st.plotly_chart(plotly_theme(fig3, height=540, showlegend=False), use_container_width=True)

    st.caption(
        "Modifiez les montants dans budget_pdesc.xlsx (feuilles Budget_Secteurs et Financement) "
        "pour mettre à jour ce tableau après reprogrammation budgétaire ou diagnostic de terrain."
    )

# ================= ONGLET ACTEURS & PATRIMOINE =================
with tab_acteurs:
    if not has_infos:
        st.info("Fichier villages_infos.xlsx introuvable — placez-le dans le même dossier que app.py pour activer cet onglet.")
    else:
        st.caption(
            "Chefs de village, présidentes des femmes, présidents des jeunes et patrimoine "
            "mentionnés dans le PDESC 2023-2027. Contacts datant de 2023 — à revérifier sur le terrain."
        )

        village_choice = st.selectbox("Choisir un village", villages["Village"].tolist())
        v = villages[villages["Village"] == village_choice].iloc[0]

        c1, c2, c3 = st.columns(3)
        with c1:
            kpi("Chef de village", v.get("Chef_de_village", "—") or "—",
                f"📞 {v['Contact_chef']}" if v.get("Contact_chef", "") else None)
        with c2:
            kpi("Présidente des femmes", v.get("Presidente_des_femmes", "—") or "—",
                f"📞 {v['Contact_femmes']}" if v.get("Contact_femmes", "") else None)
        with c3:
            kpi("Président des jeunes", v.get("President_des_jeunes", "—") or "—",
                f"📞 {v['Contact_jeunes']}" if v.get("Contact_jeunes", "") else None)

        st.write("")
        cc1, cc2 = st.columns(2)
        with cc1:
            kpi("Distance au chef-lieu", f"{v.get('Distance_chef_lieu_km', '—')} km",
                f"Hameaux : {v['Hameaux_de_culture']}" if v.get("Hameaux_de_culture", "") else None)
        with cc2:
            patrimoine = v.get("Patrimoine_touristique_mentionne", "")
            kpi("Patrimoine touristique (PDESC)", patrimoine if patrimoine else "—",
                None if patrimoine else "Non mentionné — à recenser sur le terrain")

        st.divider()
        st.subheader("Vue d'ensemble des 11 villages")
        st.dataframe(
            villages[[
                "Village", "Distance_chef_lieu_km", "Hameaux_de_culture",
                "Chef_de_village", "Presidente_des_femmes", "President_des_jeunes",
                "Patrimoine_touristique_mentionne",
            ]].rename(columns={
                "Distance_chef_lieu_km": "Distance (km)",
                "Hameaux_de_culture": "Hameaux",
                "Chef_de_village": "Chef de village",
                "Presidente_des_femmes": "Présidente des femmes",
                "President_des_jeunes": "Président des jeunes",
                "Patrimoine_touristique_mentionne": "Patrimoine mentionné",
            }),
            use_container_width=True, hide_index=True,
        )
        st.caption(
            "⚠️ Le PDESC attribue le même chef de village (Djinèméry DIARRA) à Torakoro et "
            "Séribadjambougou — probablement une coïncidence de nom ou une erreur de saisie du "
            "document source, à vérifier sur le terrain."
        )
