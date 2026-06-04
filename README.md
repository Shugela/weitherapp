# WeitherApp

Petit projet FastAPI avec :

- une page d'inscription
- une page de connexion
- une page `/plan` avec une carte Leaflet
- récupération de la météo via OpenWeather
- proposition de 3 activités proches via Geoapify

L'objectif est de permettre à un utilisateur de s'inscrire ou se connecter, puis de cliquer sur une carte pour obtenir des informations météo et quelques idées d'activités autour du point choisi.

## Stack

- Python
- FastAPI
- Jinja2
- MySQL
- JWT
- OpenWeather API
- Geoapify Places API
- Leaflet

## Structure du projet

```text
api/
├── requirements.txt
├── .env
├── src/
│   ├── app.py
│   ├── auth.py
│   ├── model.py
│   └── templates/
│       ├── inscription.html
│       ├── login.html
│       └── plan.html
└── venv/
```

## Fichiers principaux

- `src/app.py`
  application FastAPI, routes HTML et routes API (`/api/weather`, `/api/activities`)

- `src/model.py`
  modèle `User`, connexion MySQL, création de la table `users`, helpers SQL

- `src/auth.py`
  hash du mot de passe, vérification du mot de passe, création du JWT

- `src/templates/`
  pages HTML

## Pré-requis

Avant de lancer le projet, il faut :

1. Python installé
2. un serveur MySQL démarré
3. une base MySQL existante
4. une clé OpenWeather
5. une clé Geoapify

## Installation

Depuis la racine du projet :

```bash
python3 -m venv venv
source venv/bin/activate
python -m pip install -r requirements.txt
```

## Base de données MySQL

Le projet utilise MySQL.  
La base doit exister avant le lancement de l'application.

Exemple :

```bash
mysql -u root -p
```

Puis dans MySQL :

```sql
CREATE DATABASE coda;
EXIT;
```

La table `users` est créée automatiquement au démarrage par `init_db()`.

## Configuration `.env`

Créer un fichier `.env` à la racine du projet avec ce format :

```env
# JWT
JWT_SECRET=une_cle_secrete
ALGORITHME=HS256

# MySQL
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=
DB_NAME=coda

# OpenWeather
OPENWEATHER_KEY=ta_cle_openweather
OPENWEATHER_BASE_URL=https://api.openweathermap.org/data/2.5

# Geoapify
GEOAPIFY_KEY=ta_cle_geoapify
```

## Lancement du projet

Important : dans l'état actuel du code, il faut lancer l'application depuis le dossier `src/`, car les templates sont référencés avec `directory="templates"`.

```bash
cd src
../venv/bin/python -m uvicorn app:app --reload
```

Application disponible sur :

```text
http://127.0.0.1:8000
```

## Parcours utilisateur

### Inscription

- `GET /users`
- formulaire d'inscription
- après inscription réussie :
  - insertion en base
  - hash du mot de passe
  - création d'un JWT
  - stockage du JWT dans un cookie
  - redirection vers `/plan`

### Connexion

- `GET /login`
- formulaire de connexion
- après connexion réussie :
  - vérification de l'utilisateur en base
  - vérification du mot de passe hashé
  - création d'un JWT
  - stockage du JWT dans un cookie
  - redirection vers `/plan`

### Page `/plan`

- affiche une carte Leaflet
- clic sur la carte :
  - récupération des coordonnées
  - appel à `/api/weather`
  - appel à `/api/activities`
  - affichage météo + 3 activités

## Routes principales

| Route | Méthode | Description |
|---|---|---|
| `/` | GET | redirige vers `/users` |
| `/users` | GET | page d'inscription |
| `/users` | POST | traitement de l'inscription |
| `/login` | GET | page de connexion |
| `/login` | POST | traitement de la connexion |
| `/plan` | GET | page avec la carte |
| `/api/weather` | GET | météo selon `lat` et `lon` |
| `/api/activities` | GET | 3 activités proches selon `lat` et `lon` |

## Exemples d'appels API

### Météo

```text
GET /api/weather?lat=48.8566&lon=2.3522
```

### Activités

```text
GET /api/activities?lat=48.8566&lon=2.3522
```

## Authentification

Le projet crée un JWT contenant :

- `id`
- `expires`

Le token est stocké dans un cookie `access_token`.

## Remarques importantes

Le projet fonctionne, mais il y a quelques limites actuelles à connaître :

1. `src/app.db` est présent dans le dépôt, mais l'application utilise actuellement **MySQL**, pas SQLite.

2. Le lancement est sensible au dossier courant :
   il faut lancer `uvicorn` depuis `src/` dans l'état actuel.

3. Dans `src/templates/inscription.html`, le champ HTML du nom utilise actuellement `name="name"` alors que le backend attend `nom`.
   Cette incohérence peut bloquer l'inscription via le formulaire tant que les deux côtés ne sont pas alignés.

4. Dans `src/auth.py`, `decode_jwt()` lit `payload["email"]` alors que `encode_jwt()` stocke `id`.
   La fonction n'est donc pas cohérente avec le contenu du token.

5. Sur la page `/plan`, si l'appel Geoapify échoue, le message d'erreur remplace visuellement le texte météo.
   Cela peut donner l'impression que les deux APIs sont en panne alors que seule l'API activités a échoué.

## Dépendances principales

Installées via `requirements.txt` :

- `fastapi`
- `uvicorn`
- `jinja2`
- `pydantic`
- `python-dotenv`
- `python-multipart`
- `mysql-connector-python`
- `PyJWT`
- `email-validator`

## Résumé rapide pour lancer

```bash
python3 -m venv venv
source venv/bin/activate
python -m pip install -r requirements.txt
mysql -u root -p
```

Puis dans MySQL :

```sql
CREATE DATABASE coda;
EXIT;
```

Puis créer `.env`, ensuite :

```bash
cd src
../venv/bin/python -m uvicorn app:app --reload
```

Et ouvrir :

```text
http://127.0.0.1:8000/users
```
