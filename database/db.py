import sqlite3

def create_db():
    conn = sqlite3.connect("medical.db")
    c = conn.cursor()

    c.execute("""
    CREATE TABLE IF NOT EXISTS Patient (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nom TEXT,
        age INTEGER
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS Symptomes (
        patient_id INTEGER,
        fatigue INTEGER,
        oedeme INTEGER,
        hypertension INTEGER
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS Analyses (
        patient_id INTEGER,
        creatinine REAL,
        dfg REAL,
        proteines INTEGER
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS Diagnostic (
        patient_id INTEGER,
        niveau TEXT,
        risque_flou REAL,
        croyance REAL
    )
    """)

    conn.commit()
    conn.close()
    print("Base de données créée avec succès")

if __name__ == "__main__":
    create_db()
