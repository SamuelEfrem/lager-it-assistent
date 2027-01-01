"""Lager-IT-assistent – demo. Start med:  python -m streamlit run app.py"""
import streamlit as st
from rag import Assistent, MODELL, TERSKEL

st.set_page_config(page_title="Lager-IT-assistent", page_icon="📦")
st.title("📦 Lager-IT-assistent")
st.caption("Demo med lokal AI (Ollama). Ingen data sendes ut av maskinen.")

with st.sidebar:
    st.subheader("Teknisk")
    st.write(f"Modell: `{MODELL}`")
    terskel = st.slider("Terskel for relevans", 0.30, 0.90, TERSKEL, 0.01,
                        help="Høyere = strengere. Under terskelen svarer den 'meld fra til IT'.")
    vis_poeng = st.checkbox("Vis relevans-poeng", value=False)
    bruk_ai = st.checkbox("La AI skrive om svaret (eksperimentelt)", value=False,
                          help="Av: viser den offisielle rutinen ordrett. På: AI-en formulerer svaret.")
    st.caption("Tips: spør om ett problem om gangen.")

@st.cache_resource
def hent_assistent():
    return Assistent()

assistent = hent_assistent()
if "logg" not in st.session_state:
    st.session_state.logg = []

for rolle, tekst in st.session_state.logg:
    st.chat_message(rolle).write(tekst)

if sporsmal := st.chat_input("Hva er problemet? F.eks. «Skanneren kobler seg ikke til»"):
    st.chat_message("user").write(sporsmal)
    with st.spinner("Leter i rutinene..."):
        svar, kilder, poeng = assistent.svar(sporsmal, bruk_ai=bruk_ai, terskel=terskel)
    tekst = svar
    if kilder:
        tekst += "\n\n*Kilde: " + "; ".join(kilder) + "*"
    if vis_poeng:
        tekst += f"\n\n`Relevans: {poeng}`"
    st.chat_message("assistant").write(tekst)
    st.session_state.logg += [("user", sporsmal), ("assistant", tekst)]
