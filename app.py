from flask import Flask, render_template, request, redirect, url_for, jsonify
from datetime import datetime
import requests
import json
import sqlite3
import os

app = Flask(__name__)
app.secret_key = 'votre_cle_secrete_ici'

# ⚙️ CONFIGURATION
API_PREDICTION_URL = "http://localhost:5000/predict"
DATABASE_PATH = "predictions.db"

# ============= GESTION DE LA BASE DE DONNÉES =============

def init_database():
    """Initialise la base de données et crée la table si elle n'existe pas"""
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS predictions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            prediction_value INTEGER NOT NULL,
            diabetes_status TEXT NOT NULL,
            risk_level TEXT NOT NULL,
            
            -- Données du patient
            age INTEGER,
            sex INTEGER,
            bmi REAL,
            education INTEGER,
            income INTEGER,
            
            -- Conditions médicales
            high_bp INTEGER,
            high_chol INTEGER,
            chol_check INTEGER,
            stroke INTEGER,
            heart_disease INTEGER,
            
            -- Style de vie
            smoker INTEGER,
            phys_activity INTEGER,
            fruits INTEGER,
            veggies INTEGER,
            alcohol INTEGER,
            
            -- Santé générale
            gen_health INTEGER,
            mental_health INTEGER,
            physical_health INTEGER,
            diff_walk INTEGER,
            any_healthcare INTEGER,
            no_doc_cost INTEGER
        )
    ''')
    
    conn.commit()
    conn.close()
    print("✅ Base de données initialisée")

def save_prediction(prediction_data):
    """Sauvegarde une prédiction dans la base de données"""
    try:
        conn = sqlite3.connect(DATABASE_PATH)
        cursor = conn.cursor()
        
        data = prediction_data['data']
        
        cursor.execute('''
            INSERT INTO predictions (
                prediction_value, diabetes_status, risk_level,
                age, sex, bmi, education, income,
                high_bp, high_chol, chol_check, stroke, heart_disease,
                smoker, phys_activity, fruits, veggies, alcohol,
                gen_health, mental_health, physical_health, 
                diff_walk, any_healthcare, no_doc_cost
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            prediction_data['prediction_value'],
            prediction_data['diabetes_status'],
            prediction_data['risk_level'],
            data['Age'], data['Sex'], data['BMI'], data['Education'], data['Income'],
            data['HighBP'], data['HighChol'], data['CholCheck'], data['Stroke'], 
            data['HeartDiseaseorAttack'],
            data['Smoker'], data['PhysActivity'], data['Fruits'], data['Veggies'], 
            data['HvyAlcoholConsump'],
            data['GenHlth'], data['MentHlth'], data['PhysHlth'],
            data['DiffWalk'], data['AnyHealthcare'], data['NoDocbcCost']
        ))
        
        conn.commit()
        prediction_id = cursor.lastrowid
        conn.close()
        
        print(f"💾 Prédiction sauvegardée avec l'ID: {prediction_id}")
        return prediction_id
        
    except Exception as e:
        print(f"❌ Erreur lors de la sauvegarde: {e}")
        return None

def get_all_predictions():
    """Récupère toutes les prédictions de la base de données"""
    try:
        conn = sqlite3.connect(DATABASE_PATH)
        conn.row_factory = sqlite3.Row  # Pour accéder aux colonnes par nom
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM predictions 
            ORDER BY date DESC
        ''')
        
        rows = cursor.fetchall()
        conn.close()
        
        # Convertir les résultats en liste de dictionnaires
        predictions = []
        for row in rows:
            prediction = {
                'id': row['id'],
                'date': row['date'],
                'prediction_value': row['prediction_value'],
                'diabetes_status': row['diabetes_status'],
                'risk_level': row['risk_level'],
                'status_color': 'élevé' if row['risk_level'] == 'Élevé' else 'faible',
                'data': {
                    'Age': row['age'],
                    'Sex': row['sex'],
                    'BMI': row['bmi'],
                    'Education': row['education'],
                    'Income': row['income'],
                    'HighBP': row['high_bp'],
                    'HighChol': row['high_chol'],
                    'CholCheck': row['chol_check'],
                    'Stroke': row['stroke'],
                    'HeartDiseaseorAttack': row['heart_disease'],
                    'Smoker': row['smoker'],
                    'PhysActivity': row['phys_activity'],
                    'Fruits': row['fruits'],
                    'Veggies': row['veggies'],
                    'HvyAlcoholConsump': row['alcohol'],
                    'GenHlth': row['gen_health'],
                    'MentHlth': row['mental_health'],
                    'PhysHlth': row['physical_health'],
                    'DiffWalk': row['diff_walk'],
                    'AnyHealthcare': row['any_healthcare'],
                    'NoDocbcCost': row['no_doc_cost']
                }
            }
            predictions.append(prediction)
        
        return predictions
        
    except Exception as e:
        print(f"❌ Erreur lors de la récupération: {e}")
        return []

def get_prediction_by_id(prediction_id):
    """Récupère une prédiction spécifique par son ID"""
    try:
        conn = sqlite3.connect(DATABASE_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM predictions WHERE id = ?', (prediction_id,))
        row = cursor.fetchone()
        conn.close()
        
        if row:
            return {
                'id': row['id'],
                'date': row['date'],
                'prediction_value': row['prediction_value'],
                'diabetes_status': row['diabetes_status'],
                'risk_level': row['risk_level'],
                'data': {
                    'Age': row['age'],
                    'Sex': row['sex'],
                    'BMI': row['bmi'],
                    # ... etc
                }
            }
        return None
        
    except Exception as e:
        print(f"❌ Erreur: {e}")
        return None

def get_statistics():
    """Récupère des statistiques sur les prédictions"""
    try:
        conn = sqlite3.connect(DATABASE_PATH)
        cursor = conn.cursor()
        
        # Total de prédictions
        cursor.execute('SELECT COUNT(*) FROM predictions')
        total = cursor.fetchone()[0]
        
        # Nombre de diabétiques
        cursor.execute('SELECT COUNT(*) FROM predictions WHERE prediction_value = 1')
        diabetic = cursor.fetchone()[0]
        
        # Nombre de non-diabétiques
        cursor.execute('SELECT COUNT(*) FROM predictions WHERE prediction_value = 0')
        non_diabetic = cursor.fetchone()[0]
        
        conn.close()
        
        return {
            'total': total,
            'diabetic': diabetic,
            'non_diabetic': non_diabetic,
            'diabetic_percentage': round((diabetic / total * 100) if total > 0 else 0, 2)
        }
        
    except Exception as e:
        print(f"❌ Erreur: {e}")
        return {'total': 0, 'diabetic': 0, 'non_diabetic': 0, 'diabetic_percentage': 0}

# ============= ROUTES FLASK =============

@app.route('/')
def home():
    return render_template('home.html')

@app.route('/models1')
def models1():
    return render_template('models1.html')

@app.route('/models2')
def models2():
    return render_template('models2.html')

@app.route('/models2/predict', methods=['POST'])
def predict():
    if request.method == 'POST':
        try:
            # Préparer les données JSON exactement comme attendu par l'API
            data_json = {
                "HighBP": int(request.form.get('HighBP', 0)),
                "HighChol": int(request.form.get('HighChol', 0)),
                "CholCheck": int(request.form.get('CholCheck', 1)),
                "BMI": float(request.form.get('BMI', 0)),
                "Smoker": int(request.form.get('Smoker', 0)),
                "Stroke": int(request.form.get('Stroke', 0)),
                "HeartDiseaseorAttack": int(request.form.get('HeartDiseaseorAttack', 0)),
                "PhysActivity": int(request.form.get('PhysActivity', 0)),
                "Fruits": int(request.form.get('Fruits', 0)),
                "Veggies": int(request.form.get('Veggies', 0)),
                "HvyAlcoholConsump": int(request.form.get('HvyAlcoholConsump', 0)),
                "AnyHealthcare": int(request.form.get('AnyHealthcare', 1)),
                "NoDocbcCost": int(request.form.get('NoDocbcCost', 0)),
                "GenHlth": int(request.form.get('GenHlth', 1)),
                "MentHlth": int(request.form.get('MentHlth', 0)),
                "PhysHlth": int(request.form.get('PhysHlth', 0)),
                "DiffWalk": int(request.form.get('DiffWalk', 0)),
                "Sex": int(request.form.get('Sex', 0)),
                "Age": int(request.form.get('Age', 0)),
                "Education": int(request.form.get('Education', 1)),
                "Income": int(request.form.get('Income', 1))
            }
            
            print("📤 Envoi des données à l'API:", json.dumps(data_json, indent=2))
            
            # Envoyer la requête POST à l'API
            response = requests.post(
                API_PREDICTION_URL,
                json=data_json,
                headers={'Content-Type': 'application/json'},
                timeout=30
            )
            
            print(f"📥 Réponse de l'API - Status: {response.status_code}")
            print(f"📥 Contenu: {response.text}")
            
            # Vérifier si la requête a réussi
            if response.status_code == 200:
                result = response.json()
                prediction_value = result.get('prediction', -1)
                
                # Interpréter le résultat
                if prediction_value == 1:
                    diabetes_status = "Diabétique"
                    risk_level = "Élevé"
                    status_color = "élevé"
                elif prediction_value == 0:
                    diabetes_status = "Non Diabétique"
                    risk_level = "Faible"
                    status_color = "faible"
                else:
                    diabetes_status = "Indéterminé"
                    risk_level = "Inconnu"
                    status_color = "moyen"
                
                # Créer l'objet de prédiction
                prediction = {
                    'date': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    'prediction_value': prediction_value,
                    'diabetes_status': diabetes_status,
                    'risk_level': risk_level,
                    'status_color': status_color,
                    'data': data_json
                }
                
                # 💾 SAUVEGARDER DANS LA BASE DE DONNÉES
                prediction_id = save_prediction(prediction)
                prediction['id'] = prediction_id
                
                return render_template('result.html', prediction=prediction)
            else:
                error_message = f"Erreur API: {response.status_code} - {response.text}"
                return render_template('error.html', error=error_message)
                
        except requests.exceptions.ConnectionError:
            error_message = f"❌ Impossible de se connecter à l'API à l'adresse: {API_PREDICTION_URL}\n\nVérifiez que:\n- Le serveur API est démarré\n- L'URL est correcte\n- Le port est disponible"
            return render_template('error.html', error=error_message)
        except requests.exceptions.Timeout:
            error_message = "⏱️ La requête a expiré. Le serveur met trop de temps à répondre."
            return render_template('error.html', error=error_message)
        except ValueError as e:
            error_message = f"❌ Erreur de validation des données: {str(e)}"
            return render_template('error.html', error=error_message)
        except Exception as e:
            error_message = f"❌ Erreur inattendue: {str(e)}"
            return render_template('error.html', error=error_message)
    
    return redirect(url_for('models2'))

@app.route('/models2/history')
def history():
    # 📊 RÉCUPÉRER L'HISTORIQUE DEPUIS LA BASE DE DONNÉES
    predictions = get_all_predictions()
    stats = get_statistics()
    return render_template('history.html', predictions=predictions, stats=stats)

@app.route('/models2/view/<int:prediction_id>')
def view_prediction(prediction_id):
    """Voir les détails d'une prédiction spécifique"""
    prediction = get_prediction_by_id(prediction_id)
    if prediction:
        return render_template('result.html', prediction=prediction)
    else:
        return render_template('error.html', error="Prédiction non trouvée")

@app.route('/models3')
def models3():
    return render_template('models3.html')

@app.route('/about')
def about():
    return render_template('about.html')

if __name__ == '__main__':
    # Initialiser la base de données au démarrage
    init_database()
    
    print("🚀 Démarrage de l'application Flask...")
    print(f"📡 API configurée: {API_PREDICTION_URL}")
    print(f"💾 Base de données: {DATABASE_PATH}")
    print("🌐 Application accessible sur: http://127.0.0.1:5001")
    print("=" * 60)
    app.run(debug=True, port=5001)