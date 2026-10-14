# Ollama pour MED CASE

Le modèle tourne sur la machine. Django l’appelle. Le navigateur ne contacte jamais le port 11434.

## Modèles

`nomic-embed-text` sert aux vecteurs. `qwen3:4b` sert à la génération. Le tag `qwen3:4b-instruct-2507` n’est pas publié dans le registre Ollama utilisé ici, donc le défaut est `qwen3:4b`.

```powershell
ollama pull qwen3:4b
ollama pull nomic-embed-text
ollama list
```

Ollama doit être démarré (`ollama serve`, ou l’application Ollama déjà ouverte).

## Variables

Copier `backend/.env.example` vers `backend/.env` si les valeurs par défaut ne conviennent pas.

```env
OLLAMA_BASE_URL=http://127.0.0.1:11434
OLLAMA_MODEL=qwen3:4b
OLLAMA_EMBED_MODEL=nomic-embed-text
AI_ENABLED=true
AI_MOCK_MODE=false
AI_TIMEOUT_SECONDS=120
AI_TEMPERATURE=0.2
```

`AI_ENABLED=false` laisse la plateforme utilisable : le score déterministe, les cas et les messages ne dépendent pas d’Ollama.

`AI_MOCK_MODE=true` renvoie des JSON valides sans appeler le modèle. À réserver aux tests.

## Vérification

```powershell
backend\.venv\Scripts\python.exe backend\manage.py check_ai
```

La commande demande un embedding, une réponse JSON de tuteur, puis une recherche dans un document jetable qu’elle supprime ensuite.

Le modèle 4B tient dans les 8 Go de VRAM d’une RTX 4060 laptop, avec `nomic-embed-text`. Ne pas mettre `qwen3:8b` ou `qwen3:14b` dans `OLLAMA_MODEL` sur cette machine.
