# MED CASE

> Live demo & project dossier: https://touihrimedamine.github.io/portfolio/work/med-case/

Plateforme d'étude de cas cliniques pour étudiants en médecine et formateurs.
Le frontend est une application React. Le backend est une API Django.
Les cas, copies, notes, messages et comptes sont enregistrés dans SQLite.

```
frontend/     React (Vite) — écrans, design system, authentification
backend/      Django REST — modèles, score automatique, seed de démonstration
```

L'application tourne sur [http://localhost:5173](http://localhost:5173).
L'API est sur [http://127.0.0.1:8000/api/](http://127.0.0.1:8000/api/).

## Installation sur une machine vide

`setup.bat` (Windows), `setup.sh` (Linux) et `setup-mac.sh` (macOS) préparent un ordinateur qui n'a encore ni Python, ni Node, ni Ollama. Ils téléchargent :

- Python 3.12
- Node.js 24
- Ollama, puis les modèles `qwen3:4b` et `nomic-embed-text`
- les paquets de `backend/requirements.txt` et ceux du frontend

Ils créent l'environnement virtuel, copient `backend/.env.example` vers `backend/.env` s'il manque, appliquent les migrations et chargent les comptes de démonstration. Les modèles occupent plusieurs gigaoctets. Une carte graphique n'est pas exigée : sans elle, Ollama répond plus lentement.

Windows, depuis le dossier du projet :

```powershell
.\setup.bat
```

Linux :

```bash
bash setup.sh
```

macOS :

```bash
bash setup-mac.sh
```

Une seconde exécution laisse en place un outil déjà installé. Sous Windows, Python et Node s'installent pour l'utilisateur courant ; une invite administrateur les installe pour tout le monde. Ollama reste dans le profil utilisateur. Sous Linux et macOS, le script demande `sudo` pour installer Python, Node et Ollama pour tout le monde. Sans ces droits, macOS les installe dans le dossier personnel.

Deux terminaux suffisent ensuite.

Windows :

```powershell
backend\.venv\Scripts\python.exe backend\manage.py runserver
```

```powershell
npm run dev --prefix frontend
```

Linux et macOS : le Python du venv est `backend/.venv/bin/python`. La commande du frontend est la même.

## Démarrage manuel

Si Python 3.12 et Node 20 ou plus récent sont déjà installés :

```powershell
python -m venv backend\.venv
backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
backend\.venv\Scripts\python.exe backend\manage.py migrate
backend\.venv\Scripts\python.exe backend\manage.py seed
backend\.venv\Scripts\python.exe backend\manage.py runserver
```

Dans un second terminal :

```powershell
npm install --prefix frontend
npm run dev --prefix frontend
```

Sous Linux et macOS, remplacer `backend\.venv\Scripts\python.exe` par `backend/.venv/bin/python`.

`seed` recharge les comptes et les huit cas de démonstration sans effacer une base déjà remplie : les enregistrements existants sont mis à jour.

## Comptes de démonstration

| Profil | Identifiant | Mot de passe | Arrivée |
|---|---|---|---|
| Étudiant | `etudiant@medcase.ma` | `medcase` | Tableau de bord |
| Formateur | `formateur@medcase.ma` | `medcase` | Administration |
| Admin | `admin` | `admin` | Administration |

Deux autres étudiants existent aussi : `yasmine.mansouri@med.ma` et `omar.elfassi@med.ma`, mot de passe `medcase`.
Un nouvel étudiant peut s'inscrire depuis l'écran de connexion. Un formateur ou un admin peut créer un compte depuis l'administration. Le mot de passe initial d'un compte créé ainsi est `medcase`.

## Parcours

**Étudiant.** Il ouvre un cas, enregistre des mots-clés, un résumé, une carte conceptuelle et un diagnostic, puis soumet. La note automatique reste provisoire.

**Formateur.** Il crée un cas, règle le barème (la somme des quatre axes doit faire 100 %) et publie la note finale avec un commentaire. Cette publication crée une notification pour l'étudiant.

Le score automatique reprend les poids du barème. Par défaut : 40 % mots-clés, 30 % résumé, 20 % carte, 10 % diagnostic. Le résumé est pleinement compté entre 50 et 400 mots. Un mot-clé en trop est signalé et ne retire pas de points.

## API

Toutes les routes sauf la connexion et l'inscription exigent `Authorization: Bearer <token>`.

| Méthode | Route | Rôle |
|---|---|---|
| POST | `/api/auth/login/` | Connexion (identifiant ou email) |
| POST | `/api/auth/register/` | Inscription étudiant |
| GET, PATCH | `/api/auth/me/` | Profil et mot de passe |
| GET | `/api/dashboard/` | Indicateurs selon le rôle |
| GET, POST | `/api/cases/` | Liste, recherche, création (formateur) |
| GET, PATCH | `/api/cases/<slug>/` | Détail et barème |
| GET, PATCH, POST | `/api/cases/<slug>/attempt/` | Brouillon, puis soumission |
| GET, PATCH | `/api/reviews/` | Copies à corriger, note finale |
| GET, POST | `/api/users/` | Annuaire ; création réservée au staff |
| GET, POST | `/api/messages/` | Lecture et envoi |
| GET, POST | `/api/notifications/` | Liste, puis tout marquer comme lu |
| GET | `/api/activity/` | Historique |
| GET | `/api/stats/` | Moyennes par spécialité |
| GET | `/api/resources/` | Guides (lecture seule) |
| GET | `/api/badges/` | Catalogue de badges (lecture seule) |
| GET | `/api/intelligence/profile/` | Compétences de l'étudiant (`?student=` pour un formateur) |
| GET | `/api/intelligence/recommendations/` | Prochain cas et micro-révision, sans modèle |
| GET | `/api/intelligence/cohort/` | Accompagnement et lecture des cas (formateur) |
| POST | `/api/intelligence/events/` | Événement d'atelier (étudiant) |
| POST | `/api/intelligence/evaluate/<id>/` | Score de raisonnement, après soumission |
| GET | `/api/intelligence/debrief/<id>/` | Débrief enregistré |
| GET | `/api/intelligence/why/<id>/` | Pourquoi la réponse est incomplète |
| GET | `/api/intelligence/replay/<id>/` | Rejeu des étapes de l'atelier |
| GET | `/api/intelligence/hints/<id>/` | Indices déjà donnés |
| POST | `/api/intelligence/tutor/<id>/` | Indice suivant, niveaux 0 à 4 |
| POST | `/api/intelligence/cases/generate/` | Brouillon de cas (formateur, jamais publié par le modèle) |
| POST | `/api/intelligence/cases/<slug>/rubric/` | Proposition de barème, sans enregistrement |
| GET | `/api/intelligence/graph/` | Graphe des cas publiés, ou nœuds de l'étudiant |
| GET, POST | `/api/intelligence/concept-map/<id>/` | Lecture de la carte, sans changer le score automatique |

## Intelligence locale

Ollama reste sur la machine. Le navigateur ne l’appelle pas. Le score déterministe des copies n’est pas remplacé.

Les réglages sont dans `backend/.env.example`. `setup.bat`, `setup.sh` et `setup-mac.sh` installent Ollama et téléchargent les modèles. Le détail est dans `OLLAMA_SETUP.md`.

```powershell
backend\.venv\Scripts\python.exe backend\manage.py check_ai
```

`AI_ENABLED=false` désactive l’analyse et laisse le reste de l’application utilisable.

## Limites

- Pas de suppression d'un cas, d'un utilisateur ou d'un message depuis l'interface.
- Les ressources et les badges s'affichent, sans écran de création.
- Le jeton de connexion est stocké dans le navigateur. C'est un mode de développement, pas une session durcie.
- Les pages d'aide, de statistiques et de badges sont branchées sur l'API et plus simples que les maquettes HTML d'origine.
