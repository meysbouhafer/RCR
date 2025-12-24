import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st
import pandas as pd
from backend.reasoning import calculer_et_sauvegarder, get_historique, plot_fuzzy_memberships, analyse_comparative

st.set_page_config(page_title="Diagnostic Insuffisance Rénale", layout="wide")
 
 
st.title("🩸 Système d'Aide au Diagnostic d'Insuffisance Rénale")
st.markdown("**TP Raisonnement Non Classique et Incertain** – Université de Guelma 2025/2026")

with st.sidebar:
    st.header("Données Patient")
    hypertension = st.checkbox("Hypertension présente", value=False)
    creatinine = st.number_input("Taux de créatinine (mg/dL)", min_value=0.0, value=1.0, step=0.1)
    proteines = st.number_input("Protéinurie (mg/jour)", min_value=0.0, value=100.0, step=10.0)
    st.markdown("---")
    st.caption("Dr Benhamza – Module Représentation de Connaissances et Raisonnement")

if st.button("🧠 Lancer les Raisonnements et Sauvegarder"):
    with st.spinner("Calcul en cours..."):
        results = calculer_et_sauvegarder(hypertension, creatinine, proteines)

    st.success("Résultats calculés et sauvegardés dans medical.db !")

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Étape 2 – Raisonnement Modal")
        st.text(results['modal'])
        st.subheader("Étape 3 – Logique des Défauts")
        st.text(results['defauts'])

    with col2:
        st.subheader("Étape 4a – Logique Floue")
        st.metric("Degré de risque", f"{results['flou']:.1f} %")
        st.subheader("Étape 4b – Dempster-Shafer")
        ds = results['ds']
        st.write(f"**Malade** : {ds['malade']:.2f} | **Non malade** : {ds['non_malade']:.2f} | **Incertain** : {ds['incertain']:.2f}")

    st.subheader("Fonctions d'Appartenance (Logique Floue)")
    st.image(plot_fuzzy_memberships(creatinine, proteines))

st.subheader("Historique des Patients (Base de données)")
rows = get_historique()
if rows:
    df = pd.DataFrame(rows, columns=['ID', 'Hypertension', 'Créatinine', 'Protéines', 'Modal', 'Défauts', 'Flou %',
                                     'DS Malade', 'DS Non Malade', 'DS Incertain'])
    st.dataframe(df, use_container_width=True)
else:
    st.info("Aucun patient enregistré.")

st.subheader("Étape 5 – Analyse Comparative")
st.markdown(analyse_comparative())