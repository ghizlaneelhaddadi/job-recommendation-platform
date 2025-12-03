import csv
import json
from pprint import pprint

def csv_to_json(csv_file_path, json_file_path):
    # Lire le fichier CSV
    with open(csv_file_path, mode='r', encoding='utf-8') as csv_file:
        csv_reader = csv.DictReader(csv_file)
        
        # Convertir chaque ligne en dictionnaire
        data = []
        for row in csv_reader:
            # Traiter les compétences (convertir en liste si séparées par des virgules)
            if 'COMPETENCES' in row:
                row['COMPETENCES'] = [c.strip() for c in row['COMPETENCES'].split(',')]
            
            # Convertir les noms de colonnes en minuscules/snake_case
            formatted_row = {
                'id': int(row.get('ID', 0)),
                'title': row.get('TITLE', ''),
                'company': row.get('COMPANY', ''),
                'location': row.get('LOCATION', ''),
                'description': row.get('DESCRIPTION', ''),
                'texte': row.get('TEXTE', ''),
                'domaine': row.get('DOMAINE', ''),
                'pays': row.get('PAYS', ''),
                'experience': row.get('EXPERIENCE', ''),
                'competences': row.get('COMPETENCES', []),
                'type_contrat': row.get('TYPE_CONTRAT', ''),
                'teletravail': row.get('TELETRAVAIL', '')
            }
            data.append(formatted_row)
    
    # Écrire le fichier JSON
    with open(json_file_path, mode='w', encoding='utf-8') as json_file:
        json.dump(data, json_file, ensure_ascii=False, indent=2)
    
    print(f"Conversion réussie. {len(data)} enregistrements convertis.")
    return data

# Exemple d'utilisation
if __name__ == "__main__":
    csv_path = 'offres_emploi_final.csv'  # Remplacez par votre chemin de fichier
    json_path = 'offres_emploi.json'  # Fichier de sortie
    
    result = csv_to_json(csv_path, json_path)
    pprint(result[:2])  # Affiche les 2 premières entrées pour vérification