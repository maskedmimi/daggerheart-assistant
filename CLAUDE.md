# CLAUDE.md

## Le projet

Assistant de MJ pour le JDR **Daggerheart**, construit comme projet portfolio IA.
Le but n'est pas le jeu : c'est de montrer que je sais **mettre un système LLM en production et l'évaluer**.
Daggerheart est le premier corpus, mais le code doit rester indépendant du domaine pour pouvoir brancher un autre corpus plus tard.

Le contexte complet (motivations, phases, décisions, coûts) est dans `docs/vision.md`. Lis-le au début d'une session, mais considère ce fichier-ci comme la référence en cas de conflit.

## Priorités

1. Production et évaluation passent avant les fonctionnalités.
2. Tout choix d'architecture important doit pouvoir être mesuré sur le golden set.
3. Simple d'abord : pas de framework ou d'abstraction tant qu'on n'en a pas besoin.

## Environnement

- Windows + **WSL2 (Ubuntu)**, on travaille uniquement côté WSL (repo dans le système de fichiers Linux, pas sous `/mnt/c`).
- Python 3.12, gestion des dépendances avec **uv** (`pyproject.toml` + `uv.lock`).
- Docker Desktop avec intégration WSL.
- GPU : RTX 3060 laptop, 6 Go de VRAM. Suffisant pour les embeddings en local, pas pour un LLM utile aux agents.
- Nouveau repo, on part de zéro (pas de reprise de l'ancien projet RAG).

## Corpus

- Source : le **SRD Daggerheart au format PDF**, dans `data/raw/`.
- `data/raw/` est dans le `.gitignore` tant que la licence (DPCGL de Darrington Press) n'a pas été vérifiée. Ne jamais commiter de PDF ni de texte extrait sans mon accord.
- Seul le SRD est autorisé. Aucun contenu de module (The Wish Thief, kit de démarrage) dans le repo, les tests ou la démo.
- Le SRD est en anglais, les questions seront souvent en français : le cross-lingue est un vrai sujet, pas un détail.

## Pile technique retenue

- API : FastAPI
- Base vectorielle : Chroma
- Recherche hybride : BM25 + embeddings (embeddings multilingues en local, ex. bge-m3)
- LLM : Claude Haiku via API, derrière une couche d'abstraction (LiteLLM) pour changer de modèle par configuration
- Éval : métriques de retrieval maison (hit@k, MRR) + RAGAS
- Tests : pytest
- Conteneur : Docker
- Déploiement : Google Cloud Run (`europe-west1`), via GitHub Actions
- Plus tard : LangGraph (multi-agents), serveur MCP, tracing (Langfuse ou LangSmith)

Ne pas ajouter d'autre dépendance majeure sans me demander.

## Phases

- [x] **Phase 0 : chaîne sans IA.** API FastAPI avec `/health`, Dockerfile, lancement local, tests. Puis déploiement Cloud Run (je crée moi-même le projet GCP, la facturation et l'alerte de budget avant).
- [ ] **Phase 1 : Oracle des règles.** Extraction du PDF, découpage intelligent (un stat block = un chunk, tableaux préservés), métadonnées (type, tier, classe, page), recherche hybride, endpoint `/ask` avec citation de section et de page.
- [ ] **Phase 2 : Évaluation.** Golden set d'environ 30 questions (catégories : règle simple, lookup de stat block, multi-étapes, question en français, hors corpus à refuser, hors sujet à refuser). Retrieval à chaque push, RAGAS en nightly ou sur PR, seuil qui fait échouer la CI.
  - Comparaison obligatoire : **RAG contre SRD complet dans le contexte (avec cache de prompt)**, sur précision, coût par question et latence.
- [ ] **Phase 3 : Production.** CI/CD complète, secrets hors du code, code d'accès, rate limit, plafond de coûts, timeouts et retries, logs avec latence et coût par requête.
- [ ] **Phase 4 : Couche agentique.** Outils (`lancer_des`, `tracker_peur`, `chercher_adversaire`, `adapter_adversaire`, `generer_fiches`), serveur MCP, puis comparaison mono-agent contre multi-agent (LangGraph) sur le golden set.
- [ ] **Phase 5 (bonus) : bot Discord.**

**Phase en cours : aucune. Phase 0 terminée le 2026-12-14 (API, Docker, Cloud Run, CI/CD avec Workload Identity Federation) ; Phase 1 pas encore commencée.** Ne pas commencer une phase suivante sans que je le demande.

## Structure du repo (cible)

```
app/            API FastAPI (routes, config, dépendances)
core/           logique indépendante du domaine (ingestion, retrieval, génération)
corpora/
  daggerheart/  tout ce qui est propre au domaine (parsing des stat blocks, glossaire FR/EN, prompts)
eval/           golden sets (un par corpus), scripts d'éval, résultats
tests/          tests pytest
data/raw/       PDF source (ignoré par git)
data/processed/ chunks extraits (ignoré par git pour l'instant)
docs/           vision.md, décisions d'architecture
```

Règle : rien de spécifique à Daggerheart dans `core/` ou `app/`.

## Règles de sécurité

- Aucune clé API dans le code, l'image Docker ou les logs. Variables d'environnement en local (`.env` ignoré par git, avec un `.env.example` commité), Secret Manager ou variables Cloud Run en production.
- Ne jamais déployer, créer ou modifier une ressource GCP, ni pousser sur GitHub, sans mon accord explicite.
- Rien qui puisse générer des coûts d'API en boucle (tests compris) : les tests unitaires utilisent des faux appels LLM, les tests avec vrais appels sont séparés et lancés volontairement.

## Façon de travailler

- Avant de coder une tâche non triviale : propose un plan court et attends ma validation.
- Petites étapes, chacune testable. Petits commits avec des messages clairs.
- Quand tu fais un choix technique, note-le en une ou deux lignes dans `docs/decisions.md` (quoi, pourquoi, alternative écartée). Ça servira au README et aux entretiens.
- Je veux comprendre ce qui est construit : explique les concepts nouveaux brièvement quand ils apparaissent (Docker, Cloud Run, CI…), sans cours magistral.
- Langue : on discute en français, le code, les noms de variables et les commentaires sont en anglais.
