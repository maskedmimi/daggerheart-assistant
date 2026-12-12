# Vision : Assistant de MJ Daggerheart

## 1. Objectif

Construire un assistant de MJ pour le JDR **Daggerheart**, en le traitant comme un système LLM de production : déploiement, sécurité, coûts, observabilité et surtout **évaluation mesurée**.

- Daggerheart, c'est le corpus, pas le produit. Les phases production/éval passent avant les fonctionnalités "fun".
- Le code reste indépendant du domaine pour pouvoir brancher un autre corpus plus tard.

## 2. Pourquoi Daggerheart est un bon terrain

- **Corpus technique réel** : le SRD mélange règles en prose, stat blocks structurés, cartes de domaine et tableaux. Même difficulté que des manuels ou des normes techniques.
- **Vérité terrain vérifiable** : une question de règle a une bonne réponse et une page source. Idéal pour un golden set.
- **Problème cross-lingue** : questions en français, SRD en anglais. À traiter avec des embeddings multilingues ou une traduction de la requête, plus un glossaire FR/EN.
- **Vrais utilisateurs** : les joueurs d'une table Discord.
- **Licence** : le SRD est publié sous la licence communautaire de Darrington Press (DPCGL, conditions à relire). Les modules (The Wish Thief, kit de démarrage) ne sont pas libres : seul le SRD va dans le repo public et la démo en ligne.

## 3. Plan par phases

### Phase 1 : Oracle des règles (RAG)
- Ingestion du SRD avec découpage intelligent (un stat block = un chunk) et métadonnées (type, tier, classe, page).
- Recherche hybride BM25 + embeddings (les noms de capacités/adversaires sont des termes exacts).
- Réponses avec citation de la section et de la page.
- FastAPI, endpoint `/ask`, Chroma comme base vectorielle.

### Phase 2 : Évaluation
- Golden set d'environ 30 questions, par catégorie : règle simple, lookup de stat block, multi-étapes, question en français, hors corpus (doit refuser).
- Partir des vrais moments de blocage en session (gain de Peur sur un jet de Peur même en cas d'échec, Death Moves, Tag Team Roll).
- Deux niveaux : retrieval déterministe (hit@k, gratuit) à chaque push ; RAGAS (fidélité, pertinence) en nightly ou sur les PR.
- Seuil de score dans GitHub Actions : le test échoue si ça baisse.
- Ajouter un test "hors sujet" (ex : "écris-moi un mail de motivation" doit être refusé).

### Phase 3 : Docker et Cloud Run
- Image Docker, puis Artifact Registry, puis Cloud Run (région `europe-west1`, en Belgique), avec URL publique.
- CI/CD GitHub Actions : tests, build de l'image, déploiement automatique.

### Phase 4 : Couche agentique
Outils appelés par le LLM :
- `lancer_des` (Espoir/Peur, mise à jour des compteurs)
- `tracker_peur` (état de session persistant pour le suivi de la Peur)
- `chercher_adversaire` (stat block en JSON)
- `adapter_adversaire` (changer de tier, fusionner des ennemis faibles en mob)
- `generer_fiches` (fiches PNJ, adversaires par rencontre, récap PJ)

À exposer sous forme de **serveur MCP**, utilisable depuis un client comme Claude Code. Tracing avec Langfuse ou LangSmith.

### Phase 5 (bonus) : bot Discord
Les vraies questions des joueurs alimentent le golden set.

## 4. Multi-agents

### Pas besoin de plusieurs modèles
Un agent = une boucle autour d'un LLM avec son rôle (prompt), ses outils et son état. Tous les agents peuvent appeler le même modèle et tourner dans le même programme Python. Le multi-agent est une question d'architecture, pas de matériel.

### Architecture proposée (prep de mission)
Exemple de demande : "Prépare la mission du monstre du lac pour 3 joueurs niveau 2".
- **Agent Lore** : fouille les notes de campagne (cohérence avec la campagne).
- **Agent Rencontres** : choisit et adapte des adversaires du SRD.
- **Vérificateur** : contrôle chaque stat contre le SRD via l'Oracle, renvoie le travail en cas d'erreur (max 3 tentatives).
- **Rédacteur** : produit les trois fiches.
- **Orchestrateur / routeur** : seulement utile quand les demandes varient (question de règle vs prep). C'est une arête conditionnelle après START.
- En session : un seul agent léger (dés, Peur/Espoir, Oracle), la vitesse prime.

### Mesurer plutôt que supposer
Le duo générateur/vérificateur est un vrai pattern de production. **Comparer mono-agent et multi-agent sur le même golden set** (erreurs, coût, latence). Les deux résultats sont défendables ; ce qui ne l'est pas, c'est du multi-agent sans mesure.

### Ordre
Le multi-agent vient après les phases 1 à 3 : l'Oracle sert d'outil au Vérificateur et le golden set sert à évaluer les agents.

## 5. LangGraph en bref

- Bibliothèque **Python** (pas une interface graphique). Le graphe est défini dans le code.
- 4 concepts : **état** partagé (TypedDict), **nœuds** (fonctions Python qui renvoient ce qu'elles modifient), **arêtes**, **arêtes conditionnelles** (fonction qui choisit le nœud suivant, permet les boucles).
- **LangGraph Studio** (`langgraph dev`) affiche le graphe et permet de suivre une exécution pas à pas. Sert au debug, la source de vérité reste le code.
- Garde-fou indispensable sur les boucles (compteur de tentatives).
- Conseil : coder d'abord le graphe avec de fausses fonctions sans LLM pour comprendre la mécanique, puis brancher les vrais appels un par un.

Squelette :

```python
from typing import TypedDict
from langgraph.graph import StateGraph, START, END

class EtatPrep(TypedDict):
    demande: str
    notes_lore: str
    rencontres: list[dict]
    erreurs: list[str]
    tentatives: int
    fiches: str

def agent_lore(etat): return {"notes_lore": chercher_dans_notes(etat["demande"])}
def agent_rencontres(etat): return {"rencontres": llm_concevoir_rencontres(etat["demande"], etat["notes_lore"], etat["erreurs"])}
def verificateur(etat): return {"erreurs": verifier_contre_srd(etat["rencontres"]), "tentatives": etat["tentatives"] + 1}
def agent_redacteur(etat): return {"fiches": llm_rediger_fiches(etat)}

def apres_verification(etat):
    if etat["erreurs"] and etat["tentatives"] < 3:
        return "rencontres"
    return "redacteur"

graphe = StateGraph(EtatPrep)
graphe.add_node("lore", agent_lore)
graphe.add_node("rencontres", agent_rencontres)
graphe.add_node("verificateur", verificateur)
graphe.add_node("redacteur", agent_redacteur)
graphe.add_edge(START, "lore")
graphe.add_edge("lore", "rencontres")
graphe.add_edge("rencontres", "verificateur")
graphe.add_conditional_edges("verificateur", apres_verification)
graphe.add_edge("redacteur", END)
app = graphe.compile()
```

## 6. Choix du modèle et coûts (tarifs vérifiés fin novembre 2026)

### Gamme Claude
- **Haiku** : le plus rapide et le moins cher. Version actuelle : Claude Haiku 5.5 (`claude-haiku-5-5`).
- **Sonnet** : milieu de gamme. **Opus** : le plus puissant, plus cher.
- Tarifs API par million de tokens : Haiku 5.5 = 0,10 $ en entrée / 0,50 $ en sortie (prompts jusqu'à 100k tokens ; au-delà 0,50 $ / 2,50 $). Sonnet 5.5 = 2 $ / 10 $. Opus 5.5 = 4 $ / 20 $.
- Cache en lecture Haiku : 0,01 $/M. API Batch Haiku : 0,05 $ / 0,25 $.

### Estimations pour le projet (ordres de grandeur)
| Usage | Haiku 5.5 | Sonnet 5.5 |
|---|---|---|
| Une question à l'Oracle (~4k tokens in, ~400 out) | ~0,0006 $ | ~0,012 $ |
| Un run d'éval complet (30 questions + juge RAGAS) | ~0,10 $ | ~1,30 $ |
| Une prep de mission multi-agents (~15 appels) | ~0,02 $ | ~0,30 $ |

- Avec Haiku : quelques dollars par mois maximum. Poste à surveiller : un gros modèle comme juge lancé chaque nuit (~40 $/mois avec Sonnet).
- Économies : cache de prompt (prompt système et outils), API Batch pour l'éval nightly, éval en deux niveaux.
- Choisir le modèle par agent selon l'éval (Haiku partout, plus costaud seulement là où ça change le score) et comparer plusieurs modèles/fournisseurs (qualité, coût, latence).

### Modèle local (GPU : RTX 3060 laptop, 6 Go de VRAM)
- OK : embeddings en local (ex : bge-m3), petits modèles 3-4B pour itérer sur le RAG simple. Les 7-8B en 4 bits rentrent mais c'est serré (peu de place pour le contexte RAG).
- Pas OK : agents avec plusieurs outils (tool calling peu fiable à cette taille), juge d'éval (trop faible), déploiement Cloud Run (pas de GPU).
- **Setup retenu : hybride.** Local pour embeddings et dev ; API pour agents, juge, CI et démo. Couche d'abstraction (LiteLLM) pour changer de modèle par configuration.

## 7. Concepts de déploiement

### "Production ready", c'est quoi
- Build reproductible (Docker)
- Déploiement automatisé (CI/CD)
- Secrets hors du code (Secret Manager / variables Cloud Run)
- Sécurité (code d'accès, rate limit, plafond de coûts)
- Robustesse (timeouts, retries, message d'erreur propre, modèle de repli)
- Observabilité (logs, tracing, latence et coût par requête)
- Éval de non-régression (spécifique LLM : un changement de prompt peut casser la qualité sans faire planter le code)
- Versioning et rollback (natif sur Cloud Run)

Ces pratiques sont appliquées à petite échelle : pas de fort trafic, pas de SLA.

### Image Docker
- Paquet qui contient tout : base Linux, Python, bibliothèques aux versions exactes, code, commande de démarrage. Résout le "ça marche sur ma machine".
- Image = classe, conteneur = objet (instance qui tourne).
- Décrite dans un `Dockerfile`, puis `docker build` et `docker run`.
- Jamais de clé API dans l'image : passée au lancement.

### Cloud Run
- Service Google Cloud **serverless** : on donne une image, il fournit une URL HTTPS, lance des conteneurs selon le trafic et descend à zéro quand personne n'appelle.
- Facturation à l'usage, probablement dans l'offre gratuite pour ce projet (alerte de budget en place).
- Équivalents : Azure Container Apps, AWS App Runner.
- Défaut : le **cold start** (première requête plus lente, accentuée si on charge un modèle d'embeddings au démarrage). Compromis coût/latence.
- Chaîne complète : code → Dockerfile → image → Artifact Registry → Cloud Run → URL, automatisée par GitHub Actions.

### Sécurité de l'URL publique
- Une URL publique est accessible à tout le monde, bots compris, et chaque requête est payée avec la clé API.
- Niveaux : (1) public bridé (rate limit par IP, réponses limitées en tokens, max d'instances, limite de dépenses) ; (2) code d'accès ; (3) authentification Google Cloud Run ; (4) pas de démo en ligne, juste vidéo/GIF.
- **Retenu : niveau 2 + garde-fous du niveau 1.** Plus un prompt système qui refuse le hors-sujet.

### Serveur maison : écarté
Possible techniquement (mini PC + Docker, Tailscale ou Cloudflare Tunnel pour ne pas ouvrir de ports), mais risques de sécurité et disponibilité fragile. Un cloud managé (GCP/Azure/AWS) est plus représentatif d'un vrai déploiement.

## 8. Décisions prises

- Projet : assistant de MJ Daggerheart, avec la priorité sur production + éval.
- Pile : FastAPI + Chroma, embeddings locaux, Haiku via API, Docker, Cloud Run (`europe-west1`), GitHub Actions, RAGAS.
- Déploiement cloud (Cloud Run), pas de serveur maison.
- Démo protégée par code d'accès, rate limit et plafond de coûts.
- Multi-agents (LangGraph) et serveur MCP après les phases 1 à 3.

## 9. Livrables du README

- Schéma d'architecture, tableau des scores d'éval et de leur évolution, GIF de démo.
- Comparaisons mesurées : mono vs multi-agent, modèle local vs API, Haiku vs Sonnet (qualité, coût, latence), RAG vs SRD complet en contexte.
- Section sécurité et coûts (auth, rate limit, plafond).
