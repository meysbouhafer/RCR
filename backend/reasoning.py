import sqlite3
import numpy as np
from scipy.integrate import simpson  # Remplacez simps par simpson
import matplotlib.pyplot as plt
import io

# Chemin vers la BDD (à la racine du projet)
DB_PATH = '../medical.db'  # Depuis backend/ vers racine

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS patients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            hypertension BOOLEAN,
            creatinine FLOAT,
            proteines FLOAT,
            risque_modal TEXT,
            risque_defauts TEXT,
            risque_flou FLOAT,
            risque_ds_malade FLOAT,
            risque_ds_non_malade FLOAT,
            risque_ds_incertain FLOAT
        )
    ''')
    conn.commit()
    return conn, c

# Fonctions de raisonnement
def membership_triangulaire(x, a, b, c):
    if x <= a or x >= c:
        return 0.0
    elif a < x <= b:
        return (x - a) / (b - a)
    else:
        return (c - x) / (c - b)

def raisonnement_modal(hypertension, creatinine, proteines):
    if hypertension or (proteines > 150):
        possibilite = "Il est possible que le patient ait une insuffisance rénale (symptômes présents)."
    else:
        possibilite = "Pas de possibilité évidente d'insuffisance rénale."

    if creatinine > 1.3 and proteines > 300:
        necessite = "Il est nécessaire de confirmer l'insuffisance rénale (valeurs anormales confirmées)."
    else:
        necessite = "Pas de nécessité immédiate."

    return f"Possibilité: {possibilite}\nNécessité: {necessite}"

def logique_defauts(hypertension, creatinine):
    if hypertension:
        if creatinine < 1.2:
            return "Hypertension présente, mais créatinine normale: pas de risque rénal par défaut."
        else:
            return "Hypertension présente, assume risque rénal par défaut (pas d'info contraire)."
    else:
        return "Pas d'hypertension: pas de risque par défaut."

def fuzzy_risque(creatinine, proteines):
    mu_creat_eleve = membership_triangulaire(creatinine, 1.2, 1.5, 3)
    mu_prot_anormal = membership_triangulaire(proteines, 100, 200, 500)
    risque_fort = min(mu_creat_eleve, mu_prot_anormal)

    x = np.linspace(0, 1, 100)
    mu_risque = np.minimum(risque_fort, [membership_triangulaire(v * 100, 50, 75, 100) / 100 for v in x])
    centroid = simpson(x * mu_risque, x) / simpson(mu_risque, x) if simpson(mu_risque, x) != 0 else 0
    return centroid * 100

def dempster_shafer_combine(m1, m2):
    hypotheses = ['malade', 'non_malade', 'incertain']
    combo = {h: 0 for h in hypotheses}
    combo['conflit'] = 0
    for h1 in hypotheses:
        for h2 in hypotheses:
            if h1 == h2:
                inter = h1
            elif 'incertain' in (h1, h2):
                inter = 'incertain'
            else:
                inter = 'conflit'
            combo[inter] += m1.get(h1, 0) * m2.get(h2, 0)

    k = combo['conflit']
    if k == 1:
        return {'malade': 0, 'non_malade': 0, 'incertain': 1}
    for h in hypotheses:
        combo[h] /= (1 - k)
    return {h: combo[h] for h in hypotheses}

def dempster_shafer(hypertension, creatinine, proteines):
    m1 = {'malade': 0.7 if creatinine > 1.3 else 0.1, 'non_malade': 0.1 if creatinine > 1.3 else 0.7, 'incertain': 0.2}
    m2 = {'malade': 0.6 if (hypertension and proteines > 150) else 0.2, 'non_malade': 0.2 if (hypertension and proteines > 150) else 0.6, 'incertain': 0.2}
    return dempster_shafer_combine(m1, m2)

def plot_fuzzy_memberships(creatinine, proteines):
    fig, axs = plt.subplots(1, 2, figsize=(12, 4))
    # Créatinine
    x_creat = np.linspace(0, 3, 100)
    axs[0].plot(x_creat, [membership_triangulaire(v, 0, 0.8, 1.2) for v in x_creat], label='Faible')
    axs[0].plot(x_creat, [membership_triangulaire(v, 0.8, 1.2, 1.5) for v in x_creat], label='Moyen')
    axs[0].plot(x_creat, [membership_triangulaire(v, 1.2, 1.5, 3) for v in x_creat], label='Élevé')
    axs[0].axvline(creatinine, color='r', linestyle='--', label=f'Valeur: {creatinine}')
    axs[0].set_title('Fonctions d\'appartenance - Créatinine')
    axs[0].legend()
    # Protéines
    x_prot = np.linspace(0, 500, 100)
    axs[1].plot(x_prot, [membership_triangulaire(v, 0, 100, 150) for v in x_prot], label='Faible')
    axs[1].plot(x_prot, [membership_triangulaire(v, 100, 200, 500) for v in x_prot], label='Anormal')
    axs[1].axvline(proteines, color='r', linestyle='--', label=f'Valeur: {proteines}')
    axs[1].set_title('Fonctions d\'appartenance - Protéines')
    axs[1].legend()

    buf = io.BytesIO()
    plt.savefig(buf, format='png', bbox_inches='tight')
    plt.close(fig)
    buf.seek(0)
    return buf

def calculer_et_sauvegarder(hypertension, creatinine, proteines):
    modal = raisonnement_modal(hypertension, creatinine, proteines)
    defauts = logique_defauts(hypertension, creatinine)
    flou = fuzzy_risque(creatinine, proteines)
    ds = dempster_shafer(hypertension, creatinine, proteines)

    conn, c = get_db_connection()
    c.execute('''
        INSERT INTO patients (hypertension, creatinine, proteines, risque_modal, risque_defauts, risque_flou,
                              risque_ds_malade, risque_ds_non_malade, risque_ds_incertain)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (hypertension, creatinine, proteines, modal, defauts, flou,
          ds['malade'], ds['non_malade'], ds['incertain']))
    conn.commit()
    conn.close()

    return {'modal': modal, 'defauts': defauts, 'flou': flou, 'ds': ds}

def get_historique():
    conn, c = get_db_connection()
    c.execute("SELECT * FROM patients")
    rows = c.fetchall()
    conn.close()
    return rows

def analyse_comparative():
    return """
Analyse comparative :
- Logique modale → Distingue bien possibilité et nécessité, mais qualitative seulement.
- Logique des défauts → Excellente pour données incomplètes, mais sensible aux exceptions.
- Logique floue → Gère très bien l'imprécision des valeurs biologiques (degrés continus).
- Dempster-Shafer → La plus robuste pour combiner sources incertaines et gérer conflits.
Combinaison recommandée pour une IA médicale explicable, fiable et tolérante à l'incertitude.
"""