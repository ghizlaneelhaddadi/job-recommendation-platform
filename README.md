# Plateforme intelligente de recommandations d’emploi 

##  Description

Ce projet est une **application web développée entièrement avec Flask** permettant de recommander des offres d’emploi personnalisées.  
Les données sont scrappées à partir de sites d’emploi, nettoyées, enrichies, analysées puis stockées dans une **base Oracle**.  
L’utilisateur crée un profil, consulte les offres correspondant à ses compétences et préférences, explore des formations pertinentes et accède à des statistiques adaptées.

##  Pages principales

###  Profil 
- Saisie d’informations personnelles et professionnelles  
- Choix du type d’emploi (hybride, sur site, télétravail…)  
- Enregistrement des données dans Oracle  

###  Recommandations 
- Affichage dynamique des emplois correspondant au profil utilisateur  
- Matching basé sur compétences, expérience et préférences  

###  Formations
- Liste de formations liées au domaine du profil  
- Recherche + filtres  
- Possibilité de sauvegarder une formation  
- Redirection vers la formation pour maximiser les chances d’obtenir un emploi  

### Tableau de bord & Statistiques
- Points forts et points à améliorer  
- Analyse basée sur les compétences et expériences saisies  
- Conseils personnalisés  

##  Technologies utilisées

### Backend
- Python  
- Flask (routes, templates, sessions)  

### Data & Machine Learning
- Web scraping (Selenium)  
- Pandas, NumPy, Scikit-learn  
- Data cleaning / feature engineering  
- Recommandation basée sur similarité  

### Base de données
- Oracle Database (tables emplois, utilisateurs, formations, recommandations…)  

### Frontend
- HTML5, CSS3  
- Bootstrap  
- Templates Jinja  

### Outils
- Git / GitHub  
- VS Code  
- Jupyter Notebook  
