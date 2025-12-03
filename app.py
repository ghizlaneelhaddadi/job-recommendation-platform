import cx_Oracle
from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import re
import logging
import sys
import os
import json
import numpy as np

# Configuration de l'application Flask
app = Flask(__name__, template_folder='templates', static_folder='static')
CORS(app)

# Configuration Oracle
ORACLE_DSN = cx_Oracle.makedsn(
    host="localhost",
    port=1521,
    service_name="xe"
)
ORACLE_USER = "SYSTEM"
ORACLE_PASSWORD = "Ghizlane123@"

# Configuration du logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(levelname)s - %(message)s',
    stream=sys.stdout
)
logger = logging.getLogger(__name__)

# Variables globales pour le modèle de recommandation
vectorizer = None
X_offres = None
df = None

def get_oracle_connection():
    """Établit une connexion à la base Oracle"""
    try:
        conn = cx_Oracle.connect(
            user=ORACLE_USER,
            password=ORACLE_PASSWORD,
            dsn=ORACLE_DSN,
            encoding="UTF-8"
        )
        logger.info("Connexion Oracle établie avec succès")
        return conn
    except cx_Oracle.DatabaseError as e:
        error, = e.args
        logger.error(f"Erreur de connexion Oracle (code {error.code}): {error.message}")
        return None
    except Exception as e:
        logger.error(f"Erreur inattendue: {str(e)}")
        return None

def validate_email(email):
    """Valide le format d'un email"""
    if not email or not re.match(r"[^@]+@[^@]+\.[^@]+", email):
        return False
    return True

def lob_to_string(lob_value):
    """Convertit un objet LOB Oracle en chaîne de caractères"""
    if lob_value is None:
        return ""
    if hasattr(lob_value, 'read'):
        try:
            return lob_value.read()
        except:
            return str(lob_value)
    return str(lob_value)

def normalize_text(text):
    """Normalise le texte pour une meilleure comparaison"""
    if not text:
        return ""
    # Convertir en minuscules et supprimer les accents
    text = text.lower()
    text = re.sub(r'[àáâãäå]', 'a', text)
    text = re.sub(r'[èéêë]', 'e', text)
    text = re.sub(r'[ìíîï]', 'i', text)
    text = re.sub(r'[òóôõö]', 'o', text)
    text = re.sub(r'[ùúûü]', 'u', text)
    text = re.sub(r'[ýÿ]', 'y', text)
    text = re.sub(r'[ç]', 'c', text)
    # Supprimer la ponctuation excessive
    text = re.sub(r'[^\w\s]', ' ', text)
    # Supprimer les espaces multiples
    text = re.sub(r'\s+', ' ', text)
    return text.strip()

def extract_skills_from_text(text):
    """Extrait les compétences d'un texte"""
    if not text:
        return []
    
    # Liste de compétences techniques communes
    tech_skills = [
        'python', 'java', 'javascript', 'react', 'angular', 'vue', 'node',
        'sql', 'mysql', 'postgresql', 'oracle', 'mongodb', 'redis',
        'docker', 'kubernetes', 'aws', 'azure', 'gcp', 'jenkins',
        'git', 'github', 'gitlab', 'agile', 'scrum', 'devops',
        'machine learning', 'deep learning', 'tensorflow', 'pytorch',
        'data science', 'data analysis', 'pandas', 'numpy', 'scipy',
        'html', 'css', 'bootstrap', 'tailwind', 'sass', 'less',
        'php', 'laravel', 'symfony', 'django', 'flask', 'spring',
        'c++', 'c#', '.net', 'unity', 'android', 'ios', 'flutter',
        'photoshop', 'illustrator', 'figma', 'sketch', 'adobe',
        'marketing digital', 'seo', 'sem', 'google analytics', 'facebook ads',
        'excel', 'power bi', 'tableau', 'spss', 'r', 'stata'
    ]
    
    text_normalized = normalize_text(text)
    found_skills = []
    
    for skill in tech_skills:
        if normalize_text(skill) in text_normalized:
            found_skills.append(skill)
    
    return found_skills

def calculate_advanced_job_score(job_data, user_profile):
    """Calcule un score de correspondance avancé entre un emploi et un profil utilisateur"""
    score = 0
    max_score = 0
    details = {}
    
    # Extraire les données de l'emploi
    job_title = normalize_text(lob_to_string(job_data.get('TITLE', '')))
    job_competences = normalize_text(lob_to_string(job_data.get('COMPETENCES', '')))
    job_domaine = normalize_text(lob_to_string(job_data.get('DOMAINE', '')))
    job_location = normalize_text(lob_to_string(job_data.get('LOCATION', '')))
    job_experience = normalize_text(lob_to_string(job_data.get('EXPERIENCE', '')))
    job_description = normalize_text(lob_to_string(job_data.get('DESCRIPTION', '')))
    job_type_contrat = normalize_text(lob_to_string(job_data.get('TYPE_CONTRAT', '')))
    job_teletravail = lob_to_string(job_data.get('TELETRAVAIL', '')).upper()
    
    # Créer un texte combiné pour l'emploi
    job_full_text = f"{job_title} {job_competences} {job_domaine} {job_description}"
    
    # Extraire le profil utilisateur
    user_skills = normalize_text(lob_to_string(user_profile.get('SKILLS', '')))
    user_sector = normalize_text(lob_to_string(user_profile.get('SECTOR', '')))
    user_cities = user_profile.get('PREFERRED_CITIES', '') or user_profile.get('CITY', '')
    user_cities = normalize_text(lob_to_string(user_cities))
    user_exp_level = normalize_text(user_profile.get('EXPERIENCE_LEVEL', ''))
    user_contract_type = normalize_text(user_profile.get('CONTRACT_TYPE', ''))
    user_work_remote = user_profile.get('WORK_REMOTE', 0)
    user_work_hybrid = user_profile.get('WORK_HYBRID', 0)
    user_about = normalize_text(lob_to_string(user_profile.get('ABOUT', '')))
    user_goals = normalize_text(lob_to_string(user_profile.get('GOALS', '')))
    
    # 1. Score basé sur les compétences (poids: 40%)
    skill_score = 0
    max_skill_score = 40
    max_score += max_skill_score
    
    if user_skills:
        user_skills_list = [s.strip() for s in user_skills.split(',') if s.strip()]
        matched_skills = []
        
        for skill in user_skills_list:
            if skill and (skill in job_competences or skill in job_full_text):
                skill_score += 8  # Chaque compétence matchée = 8 points
                matched_skills.append(skill)
        
        # Bonus pour correspondance exacte dans les compétences
        for skill in user_skills_list:
            if skill and skill in job_competences:
                skill_score += 4  # Bonus pour match exact dans competences
        
        skill_score = min(skill_score, max_skill_score)
        details['matched_skills'] = matched_skills
    
    score += skill_score
    
    # 2. Score basé sur le secteur/domaine (poids: 25%)
    sector_score = 0
    max_sector_score = 25
    max_score += max_sector_score
    
    if user_sector:
        if user_sector in job_domaine:
            sector_score = 25
        elif user_sector in job_full_text:
            sector_score = 15
        elif any(word in job_domaine for word in user_sector.split() if len(word) > 2):
            sector_score = 10
    
    score += sector_score
    details['sector_match'] = sector_score > 0
    
    # 3. Score basé sur la localisation (poids: 15%)
    location_score = 0
    max_location_score = 15
    max_score += max_location_score
    
    if user_cities:
        user_cities_list = [c.strip() for c in user_cities.split(',') if c.strip()]
        for city in user_cities_list:
            if city and city in job_location:
                location_score = 15
                break
            elif city and any(word in job_location for word in city.split() if len(word) > 2):
                location_score = 8
    
    score += location_score
    details['location_match'] = location_score > 0
    
    # 4. Score basé sur l'expérience (poids: 10%)
    exp_score = 0
    max_exp_score = 10
    max_score += max_exp_score
    
    if user_exp_level:
        exp_mapping = {
            'débutant': ['junior', 'débutant', 'stagiaire', 'apprenti', 'entry', 'graduate', '0-2'],
            'intermédiaire': ['confirmé', 'expérimenté', 'senior', '2-5', '3-7', 'mid-level'],
            'expert': ['expert', 'lead', 'manager', 'directeur', 'senior', '5+', '7+', 'principal']
        }
        
        if user_exp_level in exp_mapping:
            for keyword in exp_mapping[user_exp_level]:
                if keyword in job_experience or keyword in job_title:
                    exp_score = 10
                    break
            
            # Si pas de match exact, chercher des indices
            if exp_score == 0:
                if user_exp_level == 'débutant' and ('junior' in job_full_text or 'débutant' in job_full_text):
                    exp_score = 5
                elif user_exp_level in ['intermédiaire', 'expert'] and 'senior' in job_full_text:
                    exp_score = 5
    
    score += exp_score
    details['experience_match'] = exp_score > 0
    
    # 5. Score basé sur le type de contrat (poids: 5%)
    contract_score = 0
    max_contract_score = 5
    max_score += max_contract_score
    
    if user_contract_type and user_contract_type in job_type_contrat:
        contract_score = 5
    
    score += contract_score
    
    # 6. Score basé sur le télétravail (poids: 5%)
    remote_score = 0
    max_remote_score = 5
    max_score += max_remote_score
    
    if user_work_remote == 1 and job_teletravail == 'OUI':
        remote_score = 5
    elif user_work_hybrid == 1 and ('hybride' in job_full_text or 'hybrid' in job_full_text):
        remote_score = 3
    elif user_work_remote == 0 and user_work_hybrid == 0 and job_teletravail != 'OUI':
        remote_score = 2
    
    score += remote_score
    
    # Score de pertinence sémantique avec TF-IDF si disponible
    semantic_score = 0
    if vectorizer and X_offres is not None:
        try:
            user_text = f"{user_skills} {user_sector} {user_about} {user_goals}"
            if user_text.strip():
                user_vector = vectorizer.transform([user_text])
                job_idx = job_data.get('_index', -1)
                if job_idx >= 0 and job_idx < X_offres.shape[0]:
                    similarity = cosine_similarity(user_vector, X_offres[job_idx:job_idx+1])[0][0]
                    semantic_score = similarity * 10  # Bonus sémantique (max 10 points)
        except Exception as e:
            logger.warning(f"Erreur calcul sémantique: {e}")
    
    total_score = score + semantic_score
    
    # Calcul du pourcentage
    if max_score > 0:
        percentage = min((total_score / max_score) * 100, 100)
    else:
        percentage = 0
    
    details.update({
        'skill_score': skill_score,
        'sector_score': sector_score,
        'location_score': location_score,
        'experience_score': exp_score,
        'contract_score': contract_score,
        'remote_score': remote_score,
        'semantic_score': semantic_score,
        'total_score': total_score,
        'max_score': max_score,
        'percentage': round(percentage, 1)
    })
    
    return total_score, details

def get_user_profile_by_id(user_id):
    """Récupère le profil utilisateur par ID"""
    try:
        conn = get_oracle_connection()
        if not conn:
            return None
            
        cursor = conn.cursor()
        cursor.execute("""
            SELECT USER_ID, FULL_NAME, EMAIL, PHONE, CITY, ABOUT, SKILLS,
                   EXPERIENCE_LEVEL, EDUCATION, INSTITUTION, GRADUATION_YEAR,
                   SECTOR, GOALS, MIN_SALARY, CONTRACT_TYPE, PREFERRED_CITIES,
                   COMPANY_SIZE, WORK_REMOTE, WORK_HYBRID, WORK_ONSITE
            FROM USER_PROFILES WHERE USER_ID = :user_id
        """, {'user_id': user_id})
        
        row = cursor.fetchone()
        if row:
            columns = ['USER_ID', 'FULL_NAME', 'EMAIL', 'PHONE', 'CITY', 'ABOUT', 'SKILLS',
                      'EXPERIENCE_LEVEL', 'EDUCATION', 'INSTITUTION', 'GRADUATION_YEAR',
                      'SECTOR', 'GOALS', 'MIN_SALARY', 'CONTRACT_TYPE', 'PREFERRED_CITIES',
                      'COMPANY_SIZE', 'WORK_REMOTE', 'WORK_HYBRID', 'WORK_ONSITE']
            
            profile = dict(zip(columns, row))
            return profile
        
        cursor.close()
        conn.close()
        return None
        
    except Exception as e:
        logger.error(f"Erreur récupération profil: {e}")
        return None

def load_recommendation_model():
    """Charge le modèle de recommandation depuis la base de données"""
    global vectorizer, X_offres, df
    try:
        conn = get_oracle_connection()
        if not conn:
            logger.warning("Impossible de charger le modèle - pas de connexion DB")
            return
            
        cursor = conn.cursor()
        
        # Récupérer toutes les offres pour le modèle TF-IDF
        cursor.execute("""
            SELECT ID, TITLE, DESCRIPTION, COMPETENCES, DOMAINE, LOCATION, EXPERIENCE
            FROM OFFRES_EMPLOI_FINAL 
            WHERE ROWNUM <= 5000
        """)
        
        rows = cursor.fetchall()
        logger.info(f"Données chargées pour le modèle: {len(rows)} offres")
        
        if not rows:
            logger.warning("Aucune donnée trouvée pour le modèle")
            return
            
        # Préparer les données
        data = []
        for i, row in enumerate(rows):
            # Combiner tous les champs textuels
            text_parts = []
            if row[1]:  # TITLE
                text_parts.append(str(row[1]))
            if row[2]:  # DESCRIPTION
                text_parts.append(lob_to_string(row[2]))
            if row[3]:  # COMPETENCES
                text_parts.append(lob_to_string(row[3]))
            if row[4]:  # DOMAINE
                text_parts.append(lob_to_string(row[4]))
            if row[5]:  # LOCATION
                text_parts.append(str(row[5]))
            if row[6]:  # EXPERIENCE
                text_parts.append(str(row[6]))
                
            combined_text = normalize_text(' '.join(text_parts))
            data.append({
                'ID': row[0],
                'TEXTE': combined_text,
                '_index': i
            })
        
        df = pd.DataFrame(data)
        
        # Entraîner le modèle TF-IDF avec des paramètres optimisés
        vectorizer = TfidfVectorizer(
            max_features=8000,
            ngram_range=(1, 2),  # Utiliser des bigrammes aussi
            min_df=2,  # Ignorer les termes très rares
            max_df=0.8,  # Ignorer les termes très fréquents
            stop_words='english'
        )
        X_offres = vectorizer.fit_transform(df['TEXTE'].fillna(''))
        logger.info("Modèle TF-IDF entraîné avec succès")
        
        cursor.close()
        conn.close()
        
    except Exception as e:
        logger.error(f"Erreur lors du chargement du modèle: {str(e)}")

def create_table_if_not_exists():
    """Crée la table user_profiles si elle n'existe pas"""
    conn = None
    cursor = None
    try:
        conn = get_oracle_connection()
        if not conn:
            return False
            
        cursor = conn.cursor()
        
        # Vérifier si la table existe
        cursor.execute("""
            SELECT COUNT(*) FROM user_tables WHERE table_name = 'USER_PROFILES'
        """)
        
        if cursor.fetchone()[0] == 0:
            # Créer la table
            create_table_sql = """
            CREATE TABLE user_profiles (
                user_id NUMBER PRIMARY KEY,
                full_name VARCHAR2(100),
                email VARCHAR2(100) UNIQUE NOT NULL,
                phone VARCHAR2(20),
                city VARCHAR2(100),
                about CLOB,
                skills CLOB,
                experience_level VARCHAR2(50),
                education VARCHAR2(200),
                institution VARCHAR2(200),
                graduation_year NUMBER,
                sector VARCHAR2(100),
                goals CLOB,
                min_salary NUMBER,
                contract_type VARCHAR2(50),
                preferred_cities VARCHAR2(500),
                company_size VARCHAR2(50),
                work_remote NUMBER(1) DEFAULT 0,
                work_hybrid NUMBER(1) DEFAULT 0,
                work_onsite NUMBER(1) DEFAULT 0,
                created_at DATE DEFAULT SYSDATE,
                updated_at DATE DEFAULT SYSDATE
            )
            """
            cursor.execute(create_table_sql)
            
            # Créer la séquence
            cursor.execute("CREATE SEQUENCE user_seq START WITH 1 INCREMENT BY 1")
            
            conn.commit()
            logger.info("Table user_profiles créée avec succès")
            
    except cx_Oracle.DatabaseError as e:
        error, = e.args
        if error.code == 955:  # Table déjà existante
            logger.info("Table user_profiles existe déjà")
        else:
            logger.error(f"Erreur création table: {error.message}")
            return False
    except Exception as e:
        logger.error(f"Erreur inattendue lors de la création de table: {str(e)}")
        return False
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()
    
    return True

@app.route('/api/save_profile', methods=['POST'])
def save_profile():
    """Sauvegarde le profil utilisateur"""
    try:
        logger.info("=== DÉBUT SAVE_PROFILE ===")
        
        # Vérifier le Content-Type
        if not request.is_json:
            logger.error("Requête non-JSON reçue")
            return jsonify({"status": "error", "message": "Content-Type application/json requis"}), 400
            
        data = request.get_json()
        logger.info(f"Données reçues: {data}")

        # Validation de l'email
        email = data.get('email', '').strip()
        if not email:
            logger.error("Email manquant")
            return jsonify({"status": "error", "message": "Email requis"}), 400
            
        if not validate_email(email):
            logger.error(f"Email invalide: {email}")
            return jsonify({"status": "error", "message": "Format email invalide"}), 400

        # Connexion Oracle
        conn = None
        cursor = None
        try:
            conn = get_oracle_connection()
            if not conn:
                logger.error("Impossible de se connecter à Oracle")
                return jsonify({"status": "error", "message": "Erreur de connexion base de données"}), 500
                
            cursor = conn.cursor()
            
            # Vérifier si l'utilisateur existe déjà
            cursor.execute("SELECT user_id FROM user_profiles WHERE email = :email", {'email': email})
            existing_user = cursor.fetchone()
            
            # Préparer les données avec des valeurs par défaut
            profile_data = {
                'email': email,
                'full_name': data.get('full_name', '').strip() or None,
                'phone': data.get('phone', '').strip() or None,
                'city': data.get('city', '').strip() or None,
                'about': data.get('about', '').strip() or None,
                'skills': data.get('skills', '').strip() or None,
                'experience_level': data.get('experience_level', '').strip() or None,
                'education': data.get('education', '').strip() or None,
                'institution': data.get('institution', '').strip() or None,
                'graduation_year': None,
                'sector': data.get('sector', '').strip() or None,
                'goals': data.get('goals', '').strip() or None,
                'min_salary': None,
                'contract_type': data.get('contract_type', '').strip() or None,
                'preferred_cities': data.get('preferred_cities', '').strip() or None,
                'company_size': data.get('company_size', '').strip() or None,
                'work_remote': 1 if data.get('work_remote') else 0,
                'work_hybrid': 1 if data.get('work_hybrid') else 0,
                'work_onsite': 1 if data.get('work_onsite') else 0
            }
            
            # Traitement des champs numériques
            if data.get('graduation_year'):
                try:
                    profile_data['graduation_year'] = int(data['graduation_year'])
                except (ValueError, TypeError):
                    logger.warning(f"Année de diplôme invalide: {data.get('graduation_year')}")
                    
            if data.get('min_salary'):
                try:
                    profile_data['min_salary'] = int(data['min_salary'])
                except (ValueError, TypeError):
                    logger.warning(f"Salaire minimum invalide: {data.get('min_salary')}")
            
            if existing_user:
                # Mise à jour
                logger.info(f"Mise à jour utilisateur existant: {email}")
                
                # Construire la requête UPDATE
                update_fields = []
                update_params = {'email': email}
                
                for field, value in profile_data.items():
                    if field != 'email':  # Exclure l'email de la mise à jour
                        update_fields.append(f"{field} = :{field}")
                        update_params[field] = value
                
                update_fields.append("updated_at = SYSDATE")
                sql = f"UPDATE user_profiles SET {', '.join(update_fields)} WHERE email = :email"
                
                logger.info(f"Requête UPDATE: {sql}")
                logger.info(f"Paramètres: {update_params}")
                cursor.execute(sql, update_params)
                
            else:
                # Insertion
                logger.info(f"Insertion nouvel utilisateur: {email}")
                
                sql = """
                INSERT INTO user_profiles (
                    user_id, full_name, email, phone, city, about, skills,
                    experience_level, education, institution, graduation_year,
                    sector, goals, min_salary, contract_type, preferred_cities,
                    company_size, work_remote, work_hybrid, work_onsite, 
                    created_at, updated_at
                ) VALUES (
                    user_seq.NEXTVAL, :full_name, :email, :phone, :city, :about, :skills,
                    :experience_level, :education, :institution, :graduation_year,
                    :sector, :goals, :min_salary, :contract_type, :preferred_cities,
                    :company_size, :work_remote, :work_hybrid, :work_onsite,
                    SYSDATE, SYSDATE
                )
                """
                
                logger.info(f"Requête INSERT avec params: {profile_data}")
                cursor.execute(sql, profile_data)
            
            # Valider la transaction
            conn.commit()
            logger.info("Transaction validée avec succès")
            
            # Vérification finale
            cursor.execute("SELECT COUNT(*) FROM user_profiles WHERE email = :email", {'email': email})
            count = cursor.fetchone()[0]
            logger.info(f"Vérification: {count} entrée(s) trouvée(s) pour {email}")

            return jsonify({
                "status": "success",
                "message": "Profil sauvegardé avec succès",
                "email": email
            })
            
        except cx_Oracle.DatabaseError as e:
            error, = e.args
            logger.error(f"ERREUR ORACLE (code {error.code}): {error.message}")
            if conn:
                conn.rollback()
            return jsonify({
                "status": "error",
                "message": f"Erreur base de données: {error.message}"
            }), 500
            
        except Exception as e:
            logger.error(f"Erreur lors de la sauvegarde: {str(e)}", exc_info=True)
            if conn:
                conn.rollback()
            return jsonify({
                "status": "error",
                "message": f"Erreur interne: {str(e)}"
            }), 500
            
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()
            logger.info("=== FIN SAVE_PROFILE ===")
                
    except Exception as e:
        logger.error(f"ERREUR GÉNÉRALE: {str(e)}", exc_info=True)
        return jsonify({
            "status": "error",
            "message": "Erreur interne du serveur"
        }), 500

@app.route('/api/get_profile/<email>', methods=['GET'])
def get_profile(email):
    """Récupère le profil d'un utilisateur"""
    try:
        conn = get_oracle_connection()
        if not conn:
            return jsonify({"status": "error", "message": "Erreur de connexion DB"}), 500
            
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM user_profiles WHERE email = :email", {'email': email})
        
        row = cursor.fetchone()
        if row:
            # Récupérer les noms des colonnes
            columns = [desc[0].lower() for desc in cursor.description]
            profile = dict(zip(columns, row))
            
            # Convertir les CLOB en chaînes
            for key, value in profile.items():
                if hasattr(value, 'read'):
                    profile[key] = lob_to_string(value)
            
            return jsonify({
                "status": "success",
                "profile": profile
            })
        else:
            return jsonify({
                "status": "error", 
                "message": "Profil non trouvé"
            }), 404
            
    except Exception as e:
        logger.error(f"Erreur get_profile: {str(e)}")
        return jsonify({
            "status": "error",
            "message": str(e)
        }), 500
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

@app.route('/api/jobs')
def get_jobs():
    """Récupère les emplois avec recommandations personnalisées améliorées"""
    try:
        # Récupérer les paramètres
        user_id = request.args.get('user_id', 1, type=int)
        filter_type = request.args.get('filter', 'all')
        search = request.args.get('search', '')
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 10))
        
        logger.info(f"Requête jobs - user_id: {user_id}, filter: {filter_type}, search: '{search}', page: {page}")
        
        # Connexion à la base de données
        connection = get_oracle_connection()
        if not connection:
            logger.error("Impossible de se connecter à Oracle")
            return jsonify({'error': 'Erreur de connexion à la base de données'}), 500
            
        cursor = connection.cursor()
        
        # Récupérer le profil utilisateur complet
        user_profile = get_user_profile_by_id(user_id)
        logger.info(f"Profil utilisateur trouvé: {user_profile is not None}")
        
        if user_profile:
            logger.info(f"Compétences utilisateur: {lob_to_string(user_profile.get('SKILLS', ''))}")
            logger.info(f"Secteur utilisateur: {user_profile.get('SECTOR', '')}")
        
        # Construction de la requête de base
        base_query = """
            SELECT ID, TITLE, COMPANY, LOCATION, DESCRIPTION, DOMAINE, 
                   EXPERIENCE, COMPETENCES, TYPE_CONTRAT, TELETRAVAIL
            FROM OFFRES_EMPLOI_FINAL
            WHERE 1=1
        """
        
        params = {}
        
        # Application des filtres intelligents
        if filter_type == 'recommended' and user_profile:
            conditions = []
            
            # Filtre par compétences
            user_skills = lob_to_string(user_profile.get('SKILLS', ''))
            if user_skills:
                skills_list = [s.strip() for s in user_skills.split(',') if s.strip()]
                skill_conditions = []
                for i, skill in enumerate(skills_list[:5]):  # Limiter à 5 compétences
                    param_name = f'skill_{i}'
                    skill_conditions.append(f"UPPER(COMPETENCES) LIKE UPPER(:{param_name}) OR UPPER(DESCRIPTION) LIKE UPPER(:{param_name})")
                    params[param_name] = f'%{skill}%'
                
                if skill_conditions:
                    conditions.append(f"({' OR '.join(skill_conditions)})")
            
            # Filtre par secteur
            user_sector = user_profile.get('SECTOR', '')
            if user_sector:
                conditions.append("UPPER(DOMAINE) LIKE UPPER(:sector_pattern)")
                params['sector_pattern'] = f'%{user_sector}%'
            
            # Filtre par localisation préférée
            user_cities = user_profile.get('PREFERRED_CITIES', '') or user_profile.get('CITY', '')
            if user_cities:
                cities_list = [c.strip() for c in str(user_cities).split(',') if c.strip()]
                if cities_list:
                    city_conditions = []
                    for i, city in enumerate(cities_list[:3]):  # Limiter à 3 villes
                        param_name = f'city_{i}'
                        city_conditions.append(f"UPPER(LOCATION) LIKE UPPER(:{param_name})")
                        params[param_name] = f'%{city}%'
                    
                    if city_conditions:
                        conditions.append(f"({' OR '.join(city_conditions)})")
            
            # Appliquer les conditions avec OR pour être plus inclusif
            if conditions:
                base_query += f" AND ({' OR '.join(conditions)})"
                
        elif filter_type == 'high-match' and user_profile:
            # Filtre strict pour les matches élevés
            conditions = []
            
            user_skills = lob_to_string(user_profile.get('SKILLS', ''))
            user_sector = user_profile.get('SECTOR', '')
            
            if user_skills and user_sector:
                skills_list = [s.strip() for s in user_skills.split(',') if s.strip()]
                skill_conditions = []
                for i, skill in enumerate(skills_list[:3]):
                    param_name = f'skill_{i}'
                    skill_conditions.append(f"UPPER(COMPETENCES) LIKE UPPER(:{param_name})")
                    params[param_name] = f'%{skill}%'
                
                conditions.append(f"({' OR '.join(skill_conditions)})")
                conditions.append("UPPER(DOMAINE) LIKE UPPER(:sector_pattern)")
                params['sector_pattern'] = f'%{user_sector}%'
                
                base_query += f" AND {' AND '.join(conditions)}"
        
        # Filtre de recherche
        if search.strip():
            base_query += """ AND (
                UPPER(TITLE) LIKE UPPER(:search_pattern) OR 
                UPPER(COMPANY) LIKE UPPER(:search_pattern) OR 
                UPPER(COMPETENCES) LIKE UPPER(:search_pattern) OR
                UPPER(DESCRIPTION) LIKE UPPER(:search_pattern)
            )"""
            params['search_pattern'] = f'%{search.strip()}%'
        
        # Tri par ID décroissant
        base_query += " ORDER BY ID DESC"
        
        # Pagination
        offset = (page - 1) * per_page
        paginated_query = f"""
            SELECT * FROM (
                SELECT a.*, ROWNUM rn FROM ({base_query}) a 
                WHERE ROWNUM <= :end_row
            ) WHERE rn > :start_row
        """
        
        params.update({
            'start_row': offset,
            'end_row': offset + per_page
        })
        
        logger.info(f"Exécution de la requête avec {len(params)} paramètres")
        
        # Exécution de la requête
        cursor.execute(paginated_query, params)
        jobs_data = cursor.fetchall()
        
        logger.info(f"Nombre d'emplois récupérés: {len(jobs_data)}")
        
        # Compter le total pour la pagination
        count_params = {k: v for k, v in params.items() if k not in ['start_row', 'end_row']}
        count_query = f"SELECT COUNT(*) FROM ({base_query})"
        cursor.execute(count_query, count_params)
        total_count = cursor.fetchone()[0]
        
        # Formatage des résultats avec scores avancés
        jobs_list = []
        high_match_count = 0
        
        for job_row in jobs_data:
            try:
                # Préparer les données de l'emploi
                job_data = {
                    'ID': job_row[0],
                    'TITLE': job_row[1],
                    'COMPANY': job_row[2],
                    'LOCATION': job_row[3],
                    'DESCRIPTION': job_row[4],
                    'DOMAINE': job_row[5],
                    'EXPERIENCE': job_row[6],
                    'COMPETENCES': job_row[7],
                    'TYPE_CONTRAT': job_row[8],
                    'TELETRAVAIL': job_row[9]
                }
                
                # Calculer le score de correspondance avancé
                match_score = 0
                match_details = {}
                
                if user_profile:
                    match_score, match_details = calculate_advanced_job_score(job_data, user_profile)
                
                # Compter les matches élevés (score > 30)
                if match_score > 30:
                    high_match_count += 1
                
                # Gérer les LOB pour l'affichage
                description = lob_to_string(job_row[4]) if job_row[4] else ""
                competences = lob_to_string(job_row[7]) if job_row[7] else ""
                domaine = lob_to_string(job_row[5]) if job_row[5] else ""
                
                # Limiter la description
                if len(description) > 200:
                    description = description[:200] + "..."
                
                job_dict = {
                    'id': job_row[0],
                    'title': job_row[1] or 'Titre non spécifié',
                    'company': job_row[2] or 'Entreprise non spécifiée',
                    'location': job_row[3] or 'Localisation non spécifiée',
                    'description': description,
                    'domaine': domaine,
                    'experience': job_row[6] or '',
                    'competences': competences,
                    'type_contrat': job_row[8] or '',
                    'teletravail': job_row[9] or 'Non',
                    'match_score': round(match_score, 1),
                    'match_percentage': match_details.get('percentage', 0),
                    'match_details': match_details
                }
                jobs_list.append(job_dict)
                
            except Exception as e:
                logger.error(f"Erreur lors du formatage de l'emploi: {e}")
                continue
        
        # Trier par score de correspondance si on a un profil utilisateur
        if user_profile:
            jobs_list.sort(key=lambda x: x['match_score'], reverse=True)
        
        logger.info(f"Jobs formatés avec succès: {len(jobs_list)}")
        logger.info(f"Correspondances élevées: {high_match_count}")
        
        response_data = {
            'jobs': jobs_list,
            'total': total_count,
            'high_matches': high_match_count,
            'page': page,
            'per_page': per_page,
            'user_id': user_id,
            'filter_applied': filter_type,
            'search_term': search,
            'has_profile': user_profile is not None
        }
        
        return jsonify(response_data)
        
    except Exception as e:
        logger.error(f"Erreur dans get_jobs: {str(e)}", exc_info=True)
        return jsonify({
            'error': f'Erreur serveur: {str(e)}',
            'jobs': [],
            'total': 0,
            'high_matches': 0
        }), 500
        
    finally:
        try:
            if cursor:
                cursor.close()
            if connection:
                connection.close()
        except:
            pass

@app.route('/recommend', methods=['POST'])
def recommend():
    """Génère des recommandations d'emplois avec TF-IDF"""
    try:
        if not request.is_json:
            return jsonify({"status": "error", "message": "JSON requis"}), 400
            
        data = request.get_json()
        user_profile = data.get('profile', '')
        
        if not user_profile:
            return jsonify({"status": "error", "message": "Profil utilisateur requis"}), 400
        
        # Vérification du modèle
        if not vectorizer or X_offres is None:
            load_recommendation_model()
            if not vectorizer:
                return jsonify({
                    "status": "error", 
                    "message": "Modèle de recommandation indisponible"
                }), 500
            
        # Calcul des similarités
        X_user = vectorizer.transform([user_profile])
        similarities = cosine_similarity(X_user, X_offres)[0]
        df['similarity'] = similarities
        
        # Extraction des meilleurs résultats
        results = df.sort_values('similarity', ascending=False).head(10)
        
        return jsonify({
            "status": "success",
            "results": results.to_dict(orient='records')
        })
        
    except Exception as e:
        logger.error(f"Erreur de recommandation: {str(e)}")
        return jsonify({
            "status": "error",
            "message": str(e)
        }), 500

# Routes des pages
@app.route('/')
def home():
    return render_template('home.html')

@app.route('/profile')
def profile():
    return render_template('profile.html')

@app.route('/jobs')
def jobs():
    return render_template('jobs.html')

@app.route('/formations')
def formations():
    return render_template('formations.html')

@app.route('/analytics')
def analytics():
    return render_template('analytics.html')

# Route de test
@app.route('/test-db')
def test_db():
    """Route pour tester la connexion à la base de données"""
    try:
        conn = get_oracle_connection()
        if conn:
            cursor = conn.cursor()
            cursor.execute("SELECT SYSDATE FROM dual")
            date = cursor.fetchone()[0]
            cursor.close()
            conn.close()
            return jsonify({
                "status": "success",
                "message": f"Connexion Oracle OK. Date: {date}"
            })
        else:
            return jsonify({
                "status": "error",
                "message": "Connexion Oracle échouée"
            }), 500
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": str(e)
        }), 500

# Initialisation au démarrage
try:
    load_recommendation_model()
    create_table_if_not_exists()
except Exception as e:
    logger.error(f"Échec de l'initialisation: {str(e)}")

if __name__ == '__main__':
    logger.info("=== DÉMARRAGE DE L'APPLICATION ===")
    try:
        test_conn = get_oracle_connection()
        if test_conn:
            test_conn.close()
            logger.info("✅ Test de connexion Oracle réussi")
        else:
            logger.warning("❌ Connexion Oracle échouée")
    except Exception as e:
        logger.error(f"❌ Échec du test de connexion: {str(e)}")
    
    app.run(host='0.0.0.0', port=5000, debug=True, threaded=True)