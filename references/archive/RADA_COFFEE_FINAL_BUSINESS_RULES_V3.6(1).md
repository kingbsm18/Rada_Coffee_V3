# RADA COFFEE — FINAL BUSINESS RULES V3.6

**Version 3.6 — V3.5 + clarification de l'onboarding client, de la configuration caméra ↔ Edge et du réseau Ethernet ; P14–P27 restent proposés (à valider)** Source : V3.4.1, issue de V3.3 puis V3.2, elle-même consolidée à partir de RADA COFFEE — BUSINESS RULES V2 (98 règles). Document V2 non modifié. Conventions : **R** = règle métier · **TD** = décision technique · **P** = point de décision (journal en Partie C). Contenu : Partie A — Final Business Rules (sections 1–10) · Partie B — Consolidation Report · Partie C — Journal des décisions.

## Changements V3.5 → V3.6

- **Onboarding client et établissements** : distinction entre `ACCOUNT_ACTIVE` (état administratif du tenant) et `OPERATIONAL` (état indépendant de chaque établissement) ; définition des prérequis, de l'ordre des opérations et de la checklist d'activation (→ R23.1–R23.3, R26).
- **Client Onboarding Wizard** : parcours guidé SUPER_ADMIN, sauvegarde/reprise, progression, erreurs et validation finale ; les modules permanents restent administrables après l'onboarding (→ R23.3).
- **Configuration POS et menu** : séquence explicite de configuration, test, synchronisation, import/saisie de secours, validation des références, catégories et données incomplètes (→ R6.2, R6.4, R28–R30).
- **Caméras et Edge** : ordre obligatoire Box → Runtime → appairage → test RTSP local → aperçu ponctuel → zones → activation ; le Cloud ne se connecte jamais directement aux caméras (→ R16.2, R36.1–R36.3, TD12, TD16).
- **Réseau** : Ethernet RJ45 devient la méthode standard de raccordement de l'Edge AI Box ; DHCP par défaut, réservation DHCP recommandée ; Wi-Fi non requis pour les déploiements standard (→ TD31).
- **Périmètre par établissement** : POS, menu, Edge Box, caméras, zones, modèles et configuration CV sont rattachés à l'établissement et activables indépendamment (→ R22.2, R23.2).
- **Mapping CV** : contrôle des mappings nécessaires avant activation opérationnelle, sans transformer les classes non mappées en anomalies financières (→ R2.2, R14, R23.3).
- **Décisions** : P14–P27 restent proposés ; les exigences d'onboarding et de réseau décrites en V3.6 sont intégrées aux règles et décisions techniques sans déclarer P14–P27 validés.

## Changements V3.4.1 → V3.5

- **RADA POS Integration Hub adopté** : module central du backend Cloud (FastAPI) qui gère connecteurs, configurations clients, synchronisation, normalisation et suivi des erreurs de toutes les intégrations POS. Hébergé dans le Cloud RADA, jamais sur l'Edge Box (→ R6.4, TD19).
- **Règles** : **R6.4** (Hub) et **R6.5** (synchronisation, fiabilité, capacités par fournisseur) sont ajoutées à R6. **R6.1, R6.2 et R6.3 sont inchangées.** Justification : le Hub est la réalisation concrète du « registre centralisé de connecteurs » déjà posé par R6.1 ; il complète R6 sans la contredire.
- **Règles protégées R5, R7, R8, R12, R34, R35, R36, R37, R38 : texte inchangé.** Le Hub les met en œuvre (table de traçabilité en B.6).
- **Section 10.2 — TD19 à TD30** : architecture et composants, contrat de connecteur, format JSON normalisé, synchronisation, fiabilité, mapping, modèle de données, API, flux, ajout d'un fournisseur, tests POS, et durcissement de l'API Cloud ↔ Edge (codes d'erreur, limites, sécurité, performances). TD11 reste valable : le Hub la précise.
- **Journal : P20 à P27 proposés** (Partie C) ; contradictions et ambiguïtés traitées en B.6.
- **Autres modifications de texte** : en-tête du document, introduction de la section 10 (renvoi vers TD19–TD30), tableau B.1 (compteurs), actions restantes. Aucune autre règle n'est modifiée.

## Changements V3.4 → V3.4.1

- **Edge Runtime défini** : composant indépendant installé sur chaque Edge AI Box, avec ses 8 responsabilités (→ section 10.1).
- **TD15** : le modèle CV est un artefact distinct du Runtime, avec sa propre version (mise à jour et rollback sans réinstallation du Runtime).

## Changements V3.3 → V3.4

- **Caméras et Edge AI Box** : processus complet d'ajout, d'appairage, de test RTSP, d'activation et de supervision depuis l'interface SUPER\_ADMIN (→ R16.2, R36.3, R38).
- **Mapping CV Class → Business Category** : le modèle retourne une classe, le Backend l'associe à une catégorie ; classe non mappée = `DATA_INCOMPLETE`, sans anomalie (→ R2.2, R14, R9).
- **Catégories** : les 7 catégories deviennent un socle système extensible par le SUPER\_ADMIN, géré dans « Gestion du menu » (correction de « liste fixe » en V3.3) (→ R2.1, R28.3, R30).
- **Import de modèle CV par fichier** (`.pt`, `.onnx`, `.engine`), sans hébergement AWS imposé (→ R18.1, TD6).
- **Revue manuelle des anomalies par le MANAGER**, facultative et auditée (→ R33.3, R24.2).
- **Compléments techniques Edge ↔ Cloud** : API, enregistrement, installation, déploiement, configuration distante, contrat d'événements, ordre de développement (→ TD12–TD18, complètent R36–R38 et TD7).
- **Corrections induites** : principes de conception, flux nominal, R9, R10, R14, R22.1, R25, R27, R28.2, R35, R36.1, R37.
- Journal : **P14 à P19 proposés** (Partie C), contradictions traitées en B.5.

## Changements V3.2 → V3.3

- **MVP à deux rôles : SUPER\_ADMIN et MANAGER.** Les rôles OWNER et STAFF sont reportés après le MVP. Alertes, rapports et gestion du menu reviennent au MANAGER (→ R24, R30, R32).
- Le **SuperAdmin configure depuis l'interface** : délais par catégorie, horaires des établissements, seuils de confiance, tolérance, seuils d'alerte (→ R8.2, R13, R15, R20).
- **Alertes : dashboard uniquement au MVP** ; WhatsApp en phase 2 (→ R32).
- **Devise : MAD (DH)** ; prix **TTC** par défaut (→ R19.1).
- Les points **P1 à P13 sont tranchés** ; la Partie C devient un journal de décisions.
- **R13 et R40 de la V2** : numéros inutilisés dans l'original, aucun contenu perdu (→ P13).

---

# PARTIE A — FINAL BUSINESS RULES

## 1. Product Overview

**Objectif.** Détecter automatiquement les écarts entre les produits physiquement remis aux clients (Computer Vision) et les produits enregistrés dans le POS, sur une plateforme SaaS multi-clients pour cafés et restaurants.

**Flux nominal**

1. Le POS fournit les lignes de commande ; le menu les relie à des catégories canoniques et à des compositions de formules → quantités attendues.
2. L'Edge AI Box de l'établissement détecte et compte les remises physiques ; chaque détection porte une classe CV et un niveau de confiance.
3. Le Cloud convertit la classe CV en catégorie commerciale (→ R2.2), rapproche POS et CV et classe chaque cas : rapproché, ambigu, données incomplètes ou anomalie.
4. RADA estime l'impact financier, enregistre l'événement avec ses preuves et alerte le manager dans le dashboard ; le manager peut ensuite examiner l'anomalie (→ R33.3).
5. Dashboards et rapports (quotidiens, historiques) par établissement.

**Rôles (MVP).** SUPER\_ADMIN (RADA AI) et MANAGER. OWNER et STAFF sont reportés après le MVP. **Entités.** Client (tenant) → établissements → Edge AI Box, caméras, menu, intégration POS, configuration CV.

**Principes de conception confirmés**

- MVP : le modèle CV détecte des classes de produits ; le rapprochement avec le POS se fait au niveau de la catégorie commerciale (via le mapping), jamais produit par produit.
- Rapprochement automatique, sans confirmation obligatoire d'un manager ; la revue manuelle reste possible mais facultative (→ R33.3).
- Une anomalie est un écart commercial, jamais une preuve de vol.
- Multi-tenant dès la conception ; isolation garantie côté backend.
- Tous les paramètres (délais, seuils, tolérances, horaires) sont configurables par le SuperAdmin depuis l'interface et à calibrer sur les données du pilote.

## 2. Core Business Rules

### R1 — POS / CV Reconciliation

- RADA compare deux sources indépendantes : le POS (ce qui est enregistré) et la CV (ce qui est physiquement remis).
- Le rapprochement et la détection des écarts sont entièrement automatiques : aucune confirmation du manager n'est requise. Le manager peut toutefois examiner une anomalie (→ R33.3).
- RADA détecte, classifie, estime l'impact, enregistre l'événement et alerte (→ R32).
- Le rapprochement s'exécute dans le Cloud (→ R36.1).
- Une anomalie n'est pas une preuve juridique de vol ou de fraude (→ R4).

### R2 — Category Mapping

**R2.1 — Business Categories & Product Mapping**

- Chaque produit du menu est associé à une catégorie commerciale. Socle système (non supprimable) : `HOT_BEVERAGE`, `COLD_BEVERAGE`, `FRESH_JUICE`, `PACKAGED_DRINK`, `BREAKFAST_PLATE`, `SANDWICH`, `DESSERT`. Ex. : Espresso, Cappuccino → `HOT_BEVERAGE` ; Jus d'orange → `FRESH_JUICE` ; Milkshake → `COLD_BEVERAGE`.
- Les 7 catégories du socle sont définies par RADA. Le SUPER\_ADMIN peut créer des catégories supplémentaires dans « Gestion du menu » (→ R28.3) ; le MANAGER choisit la catégorie de chaque produit parmi les catégories actives de son périmètre (P15).
- Si la catégorie d'un produit ne peut pas être déterminée, le produit reste en attente de classification ; aucune catégorie arbitraire n'est attribuée.
- Un produit sans catégorie validée n'est pas utilisé dans un rapprochement considéré comme certain.

**R2.2 — CV Class → Business Category Mapping**

- Le modèle CV détecte chaque produit remis et retourne sa classe (ex. `coffee`, `espresso`, `tea`, `orange_juice`, `Coca-Cola`) avec son niveau de confiance (→ R14, R15).
- Le Backend dispose d'une table de correspondance configurable (classe CV → catégorie commerciale), gérée par le SUPER\_ADMIN dans « Gestion du menu » (→ R28.3). Ex. : `coffee` → `HOT_BEVERAGE` ; `orange_juice` → `FRESH_JUICE` ; `Coca-Cola` → `PACKAGED_DRINK`.
- Le Matching Engine utilise la catégorie attribuée par le Backend pour le rapprochement avec les ventes POS (→ R8). L'Edge n'attribue jamais la catégorie (→ R36.1).
- Toute classe non mappée (ou mappée à une catégorie inactive) place l'événement en `DATA_INCOMPLETE` : aucune anomalie, aucune alerte manager ; il compte dans le taux surveillé en R15.
- Un nouveau mapping s'applique aux événements suivants et aux événements `DATA_INCOMPLETE` de la journée de service non clôturée ; il ne modifie jamais les événements clôturés (→ R19.2, R27). Le mapping est propre à chaque client, initialisé depuis un modèle par défaut RADA (P14). Toute modification est journalisée (→ R33.2).

### R3 — Menu Composition & Expected Quantities

- Les formules sont décrites par leur composition : produits ou catégories + quantités. Ex. : formule petit-déjeuner = 1 assiette + 1 boisson ; formule café = 1 boisson chaude ; formule sandwich = 1 sandwich + 1 boisson (si configurée).
- La composition est configurable depuis l'interface par le SuperAdmin et par le manager autorisé (→ R30).
- Les quantités attendues par catégorie sont calculées en développant les compositions avant tout calcul d'écart.

**Exemple de référence.** Le POS enregistre un café + une formule petit-déjeuner → attendu : 2 boissons + 1 assiette. La caméra détecte 3 boissons + 1 assiette → 1 boisson supplémentaire ; après expiration du délai de grâce, anomalie `UNREGISTERED_HANDOVER`, impact estimé au prix de référence de la catégorie, alerte dans le dashboard.

### R4 — Official Vocabulary & Statuses

- Vocabulaire neutre et professionnel dans l'interface, les alertes et les rapports : écart commercial, remise non enregistrée, commande sans remise détectée, impact financier estimé, anomalie opérationnelle.
- RADA ne présente jamais une anomalie comme un vol prouvé ou une fraude intentionnelle.

| Groupe | Statut | Signification |
| --- | --- | --- |
| Rapprochement | `MATCHED` | Remise rapprochée avec le POS |
| Rapprochement | `PENDING_RECONCILIATION` | Rapprochement en attente (délai en cours, panne POS ou Internet) |
| Rapprochement | `AMBIGUOUS` | Identification ou rapprochement incertain (→ R15) |
| Rapprochement | `DATA_INCOMPLETE` | Données insuffisantes (dont classe CV non mappée, → R2.2) |
| Anomalies | `UNREGISTERED_HANDOVER` | Remise physique sans correspondance POS (→ R9) |
| Anomalies | `POS_NOT_HANDED_OVER` | Ligne POS sans remise détectée (→ R10) |
| Anomalies | `VOID_AFTER_HANDOVER` | Annulation après remise physique (→ R12.1) |
| Anomalies | `REFUND_AFTER_HANDOVER` | Remboursement après remise physique (→ R12.2) |
| Résolution | `LATE_POS_REGISTRATION` | Enregistrement POS tardif (→ R11) |
| Résolution | `AUTO_RESOLVED` | Anomalie résolue automatiquement (→ R11) |
| Résolution | `UNRESOLVED` | Statut final sans valeur financière, événement non résolu à la clôture de service (→ R13) |

**Cycle de vie (P6).** `PENDING_RECONCILIATION` → `MATCHED`, `AMBIGUOUS` ou anomalie → `AUTO_RESOLVED` ou `UNRESOLVED`. `DATA_INCOMPLETE` est un état d'incertitude pour tout événement invalide ou incomplet (→ R34.1).

La revue manager (→ R33.3) est une information distincte du statut : elle ne le modifie pas.

**Statuts qui déclenchent une alerte au manager.** `UNREGISTERED_HANDOVER` dans tous les cas ; `VOID_AFTER_HANDOVER` et `REFUND_AFTER_HANDOVER` seulement au-dessus du seuil d'alerte (→ R12) ; aucun autre statut (→ R32).

## 3. POS Integration & Reconciliation

### 3.1 Intégration POS

### R5 — POS Sales Capture

- Le système récupère les lignes individuelles de commande : produit ou catégorie, quantité, prix, date et heure, identifiant de commande, établissement, statut de ligne, annulation ou remboursement éventuel.
- Une ligne active et enregistrée compte comme produit déclaré, même si le paiement n'a pas été effectué.
- Les lignes annulées, supprimées ou remboursées sont traitées distinctement d'une vente active (→ R12.1, R12.2).

### R6 — POS Integration (Connectors, Administration & Health)

**R6.1 — POS Connectors & Client Integration Configuration**

- Un registre centralisé de connecteurs POS compatibles est réutilisable pour tous les clients d'un même fournisseur POS (→ TD11). L'ajout d'un client dont le POS est déjà supporté ne nécessite aucun développement.
- Chaque client a sa propre configuration POS : fournisseur, URL API, identifiants / token, paramètres de synchronisation, correspondance des champs, récupération des commandes et du catalogue.
- Les configurations sont indépendantes entre clients et, si nécessaire, entre établissements. Protection des secrets : → R35.

**R6.2 — POS Integration Administration & Validation**

- Le SuperAdmin gère les intégrations depuis l'interface : ajouter, choisir un connecteur, configurer et modifier les identifiants, tester la connexion, activer / désactiver, consulter le statut, la dernière synchronisation et les erreurs.
- Avant activation, des tests vérifient : validité des identifiants, accessibilité de l'API, disponibilité des données, compatibilité des réponses avec le connecteur, récupération des commandes et des produits.
- Une intégration avec erreurs critiques n'est pas considérée comme opérationnelle ; les erreurs sont enregistrées et présentées au SuperAdmin.

**R6.3 — POS Integration Health**

- RADA contrôle la disponibilité de l'intégration POS, la fraîcheur des données et les erreurs de synchronisation.
- Une panne ou un retard POS ne doit pas être interprété comme une absence de vente.
- Pendant une panne POS, les remises détectées restent en `PENDING_RECONCILIATION` ; aucune anomalie n'est créée. Le rapprochement a lieu au retour du POS (P1).

**R6.4 — RADA POS Integration Hub**

- Toutes les intégrations POS passent par un module unique du backend Cloud : le **RADA POS Integration Hub**. Il gère les connecteurs, les configurations clients, la synchronisation, la normalisation, la surveillance de santé et le suivi des erreurs (→ TD19).
- Le Hub est hébergé dans le Cloud RADA (FastAPI), **jamais sur l'Edge Box**. L'Edge Box reste responsable du traitement vidéo local et de l'envoi des événements CV (→ R36.1) ; elle ne communique jamais avec un POS.
- Un connecteur est développé **une seule fois par fournisseur** (→ TD11) et réutilisé pour tous les clients compatibles. Un nouveau client dont le fournisseur est déjà supporté ne demande aucun développement : uniquement de la configuration (→ R6.1, R27).
- Chaque connecteur convertit les données du fournisseur en un **format JSON normalisé RADA** (→ TD21). Le moteur de rapprochement POS / CV (→ R8) n'utilise que ce format et ne connaît ni le fournisseur ni son API.
- Ajouter un fournisseur ne modifie ni le moteur de rapprochement ni le cœur métier (→ TD28).
- Administration réservée au SUPER\_ADMIN (→ R6.2, R25) : sélectionner le fournisseur, configurer URL, identifiants, paramètres de synchronisation et correspondances de champs, tester, activer, désactiver, surveiller. Chaque client et chaque établissement conserve sa propre configuration et ses propres identifiants (→ R22.1, R35). Le MANAGER n'a aucun accès à la configuration POS. Toute action est journalisée (→ R33.2).

**R6.5 — POS Synchronization, Reliability & Provider Capabilities**

- **Synchronisation automatique** : Webhooks lorsque le fournisseur en offre de fiables, Polling lorsque nécessaire ou en complément ; récupération incrémentale des commandes ; prise en compte des mises à jour, annulations et remboursements (→ TD22).
- Un Webhook n'est jamais l'unique garantie d'exhaustivité : une vérification périodique par interrogation rattrape les événements manqués (→ TD22).
- **Fiabilité** : retry avec backoff, gestion des erreurs, détection des doublons, idempotence (→ R34.1), reprise de synchronisation depuis le dernier point validé après une interruption (→ TD23).
- **Panne ou retard POS** : le Hub publie pour chaque intégration une date de fraîcheur des données (`synced_through`, → TD22). Le rapprochement n'évalue une remise que si les données POS couvrent sa fenêtre ; sinon elle reste en `PENDING_RECONCILIATION` (→ R6.3, P1). Une panne POS n'est jamais interprétée comme une absence de vente et ne crée jamais d'anomalie.
- **Capacités réelles** : aucun fournisseur n'est supposé exposer les mêmes API ni les mêmes données. Chaque connecteur déclare ses capacités (→ TD20). Une donnée non exposée est marquée indisponible, jamais inventée. Si le fournisseur n'expose pas les annulations ou remboursements, les anomalies de R12 ne sont pas détectables pour cette intégration : la limite est affichée au SUPER\_ADMIN, et aucune fausse anomalie n'est créée.

### R7 — POS Catalog Synchronization

Lorsque le POS expose son catalogue, RADA peut récupérer automatiquement les nouveaux produits et modifications :

- identifier les produits POS, créer ou mettre à jour les références ;
- préserver les associations de catégories RADA déjà validées ;
- signaler les nouveaux produits à classifier (→ R2) ;
- enregistrer les erreurs de synchronisation.

Une synchronisation défaillante ne modifie ni ne supprime arbitrairement le menu existant.

### 3.2 Rapprochement

### R8 — POS / CV Matching (Quantity & Time)

**R8.1 — Quantity Matching**

- Les quantités détectées sont rapprochées des quantités attendues du POS (après composition, → R3).
- Chaque unité POS ne peut justifier qu'une seule remise physique.
- Le rapprochement tient compte de la catégorie, de la quantité, de l'établissement et du temps.

**R8.2 — Temporal Matching**

Une détection CV et une ligne POS sont rapprochées dans une fenêtre temporelle. Le **SuperAdmin** définit, depuis l'interface, pour chaque catégorie et chaque établissement (→ R27) :

- la **fenêtre de recherche** : intervalle dans lequel on cherche la ligne POS correspondant à une remise ;
- le **délai de grâce** : attente après la remise avant de créer l'anomalie ;
- le **délai de service** : attente après une ligne POS avant `POS_NOT_HANDED_OVER` (→ R10) ;
- la **fenêtre absolue maximale** : 30 min.

Valeurs de départ préremplies (modifiables, à calibrer pendant le pilote, pas des constantes) :

| Catégorie | Fenêtre de recherche | Délai de grâce |
| --- | --- | --- |
| `HOT_BEVERAGE` | 30 min | 15 min |
| `COLD_BEVERAGE` | 10 min | 5 min |
| `FRESH_JUICE` | 10 min | 5 min |
| `PACKAGED_DRINK` | 10 min | 5 min |
| `SANDWICH` | 20 min | 10 min |
| `BREAKFAST_PLATE` | 30 min | 15 min |
| `DESSERT` | 15 min | 10 min |

Toute catégorie créée par le SUPER\_ADMIN (→ R28.3) reçoit ses délais à sa création (valeurs préremplies modifiables) ; elle n'est activable qu'une fois ceux-ci renseignés.

### 3.3 Détection des anomalies

### R9 — Unregistered Handover (`UNREGISTERED_HANDOVER`)

Lorsqu'un produit est physiquement remis et qu'aucune ligne POS correspondante n'existe après le délai de grâce, RADA crée automatiquement une anomalie, avec alerte (→ R32). Exceptions : détection de confiance insuffisante (→ R15), panne POS (→ R6.3), panne Internet ou Edge Box hors ligne (→ R37), classe CV non mappée (→ R2.2), événement hors service (→ R13).

### R10 — POS Without Handover (`POS_NOT_HANDED_OVER`)

Lorsqu'une ligne POS active existe sans remise physique correspondante après le délai de service, RADA crée l'anomalie par défaut. Elle n'a **aucune valeur financière** et **ne déclenche aucune alerte** : elle apparaît dans le dashboard et le rapport quotidien. Elle n'est ni une perte financière ni un vol (P4). Elle n'est pas créée tant que l'Edge Box est hors ligne ou que le flux d'une caméra est perdu (→ R37, R38, P18).

### R11 — Late POS Registration & Automatic Resolution

- Une vente enregistrée après la remise est détectée comme arrivée tardive.
- Dans le délai de grâce : rapprochement normal.
- Si l'anomalie existe déjà : résolution automatique (`LATE_POS_REGISTRATION` / `AUTO_RESOLVED`), également possible via une correction valide permettant de retrouver une correspondance.
- Une anomalie peut être résolue automatiquement jusqu'à la clôture de la journée de service ; au-delà, elle reste en l'état (P2).
- L'historique complet de l'anomalie est conservé.

### R12 — Cancellations & Refunds

**R12.1 — Cancellation Handling (`VOID_AFTER_HANDOVER`).** Une ligne annulée ou supprimée est traitée distinctement d'une vente active. Si le produit a été physiquement remis puis la ligne annulée, RADA crée une anomalie spécifique, valorisée au prix de la ligne concernée (→ R19.1).

**R12.2 — Refund Handling (`REFUND_AFTER_HANDOVER`).** Un remboursement est distinct d'une annulation. Si le produit a déjà été remis et qu'un remboursement intervient ensuite, RADA conserve l'information, valorise l'événement au prix de la ligne et le signale.

**Alerte (P4).** Ces deux anomalies sont présentes dans le dashboard et le rapport. Une alerte n'est envoyée que si le montant dépasse un seuil configurable par le SuperAdmin (valeur de départ : 50 DH), car un remboursement peut être légitime.

### R13 — Service Window & End of Service

Paramètres définis par le **SuperAdmin**, par établissement, depuis l'interface (→ R27) :

- **Horaires de service** : jours et heures d'activité, modifiables par le SuperAdmin seul. Remises et commandes sont analysées selon ces horaires.
- **Événement hors service** : option parmi ignorer (enregistré, sans anomalie) ou signaler à part (dans le rapport, sans alerte). Défaut : ignorer.
- **Clôture de fin de service** : les événements encore en attente sont clôturés selon l'option `UNRESOLVED` (statut final sans valeur financière) ou anomalie opérationnelle (sans montant financier). Défaut : `UNRESOLVED`.
- Un événement en attente n'est jamais converti automatiquement en perte financière sans preuve suffisante.

## 4. Computer Vision & Detection

### R14 — Class Detection & Individual Counting

- Le modèle détecte et identifie chaque produit physiquement remis et retourne sa classe CV et sa confiance ; la classe est convertie en catégorie commerciale par le mapping (→ R2.2). Le rapprochement avec le POS reste au niveau de la catégorie, jamais produit par produit au MVP.
- Le modèle détecte et compte individuellement chaque article remis : trois boissons = trois unités détectées, pas un événement générique.

### R15 — Confidence Threshold

- Une détection de confiance insuffisante n'est pas une remise certaine : elle est classée `AMBIGUOUS` et ne produit pas d'anomalie financière.
- Seuils de départ : confiance ≥ 0,70 = détection certaine ; entre 0,40 et 0,70 = `AMBIGUOUS` ; < 0,40 = ignorée. Le **SuperAdmin** les modifie depuis l'interface, par client et par établissement (→ R16), et ils sont à calibrer sur le pilote.
- `AMBIGUOUS`, `DATA_INCOMPLETE` et `PENDING_RECONCILIATION` ne déclenchent **aucune alerte au manager** ; ils sont visibles dans le dashboard et les rapports. Si leur taux dépasse un seuil par établissement (valeur de départ : 20 % des événements du jour), l'équipe RADA reçoit une alerte opérationnelle (→ R38), car cela signale un problème de caméra, de POS ou de seuil (P6).

### R16 — Client CV Configuration & Camera Management

**R16.1 — Client CV Configuration**

Chaque client dispose de paramètres CV indépendants (déclinables par établissement, → R23.2) : catégories actives, seuils de confiance, zones de détection, paramètres de tracking et de remise, configuration des caméras (→ R16.2).

**R16.2 — Camera Management**

- Le SUPER\_ADMIN ajoute et configure une caméra depuis l'interface Cloud : sélection du tenant, de l'établissement et de l'Edge AI Box associée, nom, emplacement, adresse IP, URL RTSP et identifiants d'accès (→ R23.2, R36.3).
- **Prérequis d'ordre** : l'établissement doit exister ; l'Edge AI Box doit être enregistrée, équipée de RADA Edge Runtime, appairée et `ACTIVE` avant de pouvoir lancer un test RTSP. Le système bloque le test si aucune Box opérationnelle n'est associée (→ R36.3, TD13–TD14).
- Deux notions distinctes : l'**emplacement** de la caméra (comptoir, caisse, bar, cuisine ou autre) et ses **zones de détection** (régions de l'image où les remises sont analysées).
- Le SUPER\_ADMIN crée la caméra, l'associe à l'établissement et à sa Box, puis renseigne l'IP, l'URL RTSP et les identifiants. Le Cloud transmet la configuration de manière sécurisée à la Box ; **seul Edge Runtime teste et ouvre le flux RTSP sur le réseau local**. Le Cloud et le navigateur ne se connectent jamais directement à la caméra (→ TD12, TD16, TD32).
- Après test RTSP réussi, Edge Runtime peut retourner à la demande une image d'aperçu ponctuelle et transitoire. Le SUPER\_ADMIN configure ensuite au moins une zone de détection dans l'interface ; le Cloud publie une nouvelle version de configuration et la Box l'applique. Une caméra n'est activable qu'après test RTSP réussi et définition d'au moins une zone (P16).
- Les identifiants RTSP sont des secrets (→ R35) : chiffrés au repos et en transit, masqués dans l'interface et les logs, transmis uniquement à la Box associée.
- Le SUPER\_ADMIN peut modifier ou désactiver une caméra et consulter son état (flux disponible ou perdu). Une caméra n'est associée qu'à une Box du même établissement. Toute modification est journalisée (→ R33.2) ; limites d'usage : → R26.

### R17 — CV Model Registry, Versioning & Assignment

**R17.1 — CV Model Registry & Versioning**

- Registre centralisé : modèle de base RADA (partagé entre clients), modèles spécialisés ou fine-tunés (réservés à un client ou un établissement), versions, métadonnées techniques, statuts de validation et de déploiement.
- Chaque version conserve : identifiant, numéro, date d'import, informations techniques (dont classes CV détectées), fichier, checksum, statut de validation, historique de déploiement.
- Une nouvelle version n'écrase jamais définitivement la précédente.

**R17.2 — CV Model Assignment**

- Un modèle est associé explicitement à un client, à ses établissements et / ou à des caméras.
- Le SuperAdmin peut affecter, remplacer ou désactiver une affectation et consulter les modèles en usage.
- Un client ne peut ni utiliser ni modifier le modèle privé d'un autre client sans autorisation explicite de RADA AI.
- Avant qu'un établissement passe à `OPERATIONAL`, le modèle affecté doit être compatible et déployé sur sa Box ; les classes CV nécessaires aux catégories commerciales effectivement utilisées doivent disposer d'un mapping valide propre au tenant/établissement (→ R2.2, R23.3). Les autres classes non mappées restent traitées selon R2.2/R14 en `DATA_INCOMPLETE`, sans anomalie financière.

### R18 — CV Model Import, Validation, Deployment & Rollback

**R18.1 — CV Model Import & Validation**

- **Import par fichier** (« Import CV Model by File ») par le SuperAdmin depuis l'interface : téléversement direct d'un fichier de modèle depuis son ordinateur (`.pt`, `.onnx`, `.engine`), sans obligation de l'héberger au préalable sur AWS ; taille maximale configurable. Le SuperAdmin renseigne : nom, identifiant, version, format, classes CV détectées, informations techniques, client associé éventuel.
- Le système stocke le fichier (→ TD6), calcule et vérifie son intégrité (checksum) et contrôle sa compatibilité avec le moteur d'inférence RADA avant toute validation.
- Formats limités à ceux supportés par le moteur d'inférence RADA. L'import de code exécutable arbitraire ou de scripts Python non validés est interdit : un fichier `.pt` n'est jamais chargé tel quel par le backend ni par l'Edge, mais traité en environnement isolé (chargement sécurisé ou conversion) ; un `.engine` n'est valide que pour le matériel Edge et la version de runtime pour lesquels il a été généré (→ TD15) (P19).
- Un modèle importé n'est jamais activé automatiquement. Validation technique obligatoire avant activation : validité du fichier, format, compatibilité runtime, paramètres d'entrée, classes, sorties, performances minimales, compatibilité avec le pipeline vidéo. Un modèle incompatible ou à erreurs critiques est refusé ou maintenu en validation.
- À l'issue de l'import, les classes CV du modèle sont listées et confrontées au mapping (→ R2.2) : les classes non mappées sont signalées au SUPER\_ADMIN ; elles n'empêchent pas la validation (leurs événements seront `DATA_INCOMPLETE`).

**R18.2 — CV Model Deployment & Rollback**

- Déploiement contrôlé depuis l'interface SuperAdmin : modèle, version, client cible, établissement, Edge AI Box et caméras (→ R36.3, TD15). Statuts : `PENDING`, `VALIDATING`, `READY`, `DEPLOYING`, `ACTIVE`, `FAILED`, `ROLLED_BACK`.
- Aucun modèle n'est déployé sans validation (→ R18.1). Un déploiement ne modifie jamais les modèles d'un autre client ; un changement de modèle ne s'applique jamais automatiquement à tous les clients.
- Rollback vers la dernière version validée : restaure la version précédente, conserve l'historique, enregistre la raison, vérifie le bon fonctionnement ; ne supprime aucune donnée historique produite par les versions antérieures.

## 5. Financial Logic & Analytics

### R19 — Financial Estimation & Integrity

**R19.1 — Estimated Financial Impact**

- Écart estimé = quantité supplémentaire × prix moyen de référence de la catégorie (remises non enregistrées).
- Prix de référence : moyenne pondérée par fréquence de vente sur les ventes POS récentes, propre à chaque client et à son menu. Période de calcul paramétrable par client, 30 jours par défaut.
- Produit exact inconnu : prix de référence de la catégorie. Les catégories aux prix trop disparates sont subdivisées.
- Toujours présenté comme estimation, jamais comme montant exact ni perte prouvée.
- **Devise : MAD (DH)** ; **mode de prix : TTC** par défaut, modifiables par client (→ R27). Sans historique de ventes : moyenne des prix du menu pour la catégorie.
- Annulations et remboursements : valorisés au prix de la ligne concernée (→ R12). `POS_NOT_HANDED_OVER` : sans valeur financière (→ R10).

**R19.2 — Frozen Alert Amount.** Le montant estimé à la création de l'alerte est conservé dans son historique. Une modification ultérieure du menu ou des prix (→ R31) ne le modifie jamais rétroactivement.

**R19.3 — Decimal Financial Values.** Tous les montants et prix utilisent un type décimal exact (`NUMERIC`), jamais des flottants.

### R20 — Establishment Noise Baseline

- Chaque établissement a ses propres paramètres de bruit et de tolérance. Comportements normaux et anomalies récurrentes sont analysés séparément par établissement.
- **Tolérance** : nombre d'unités d'écart accepté avant la création d'une anomalie, par catégorie et par établissement. Valeur par défaut : 0. Réglable par le SuperAdmin (P6).

### R21 — Reports & Historical Analytics

- Rapport quotidien : quantité remise, quantité enregistrée, produits rapprochés, remises sans correspondance POS, commandes POS sans remise détectée, écarts financiers estimés, historique des anomalies.
- Le manager consulte l'évolution des écarts par jour, semaine, mois et historique disponible, filtrable par catégorie et par établissement.

## 6. Multi-Tenant & User Management

### R22 — Multi-Tenant Isolation & Independence

**R22.1 — Multi-Tenant Architecture & Data Isolation**

- Une plateforme centrale gère plusieurs entreprises clientes (tenants), chacune indépendante et identifiée par un `tenant_id` unique.
- Chaque événement, produit, configuration et ressource est rattaché au bon client et au bon établissement.
- Un utilisateur d'un client n'accède jamais aux données d'un autre (Café X ≠ Café Y) : ni données métier, ni identifiants ou configurations POS, ni modèles CV privés, ni fichiers de modèles, ni caméras, Edge AI Box et identifiants RTSP, ni catégories et mapping CV propres à un client, ni paramètres techniques. Seul le SuperAdmin a un accès transverse (→ R25).
- L'isolation est appliquée côté backend, base de données et stockage, pas seulement dans l'interface.

**R22.2 — Tenant Operational Independence.** Une panne, un problème POS, une caméra défectueuse, une erreur de configuration ou un déploiement (POS, modèle CV) chez un client n'interrompt ni ne perturbe les autres clients.

### R23 — Client Account, Provisioning & Establishments

**R23.1 — Client Account & Provisioning**

- Compte client : identifiant (`tenant_id`), nom de l'entreprise, établissements, statut administratif, abonnement (→ R26), utilisateurs et paramètres propres.
- La création d'un client se fait depuis l'interface SUPER_ADMIN, sans modification du code : créer le tenant, renseigner ses informations, créer un ou plusieurs établissements, inviter ou créer le MANAGER, puis configurer les ressources de chaque établissement.
- À la création, le système génère automatiquement le `tenant_id`, l'environnement et l'établissement initial, rattache les ressources au bon tenant et initialise les paramètres.
- **Deux niveaux de statut distincts :**
  - `ACCOUNT_ACTIVE` : le tenant existe et les utilisateurs autorisés peuvent accéder à la plateforme selon leurs permissions. Ce statut administratif n'atteste pas que les équipements ou intégrations sont prêts.
  - `OPERATIONAL` : statut propre à chaque établissement ; il signifie que cet établissement a satisfait tous les prérequis opérationnels de R23.3 et peut démarrer le traitement normal des données POS et CV.
- Un tenant peut donc être `ACCOUNT_ACTIVE` alors qu'un ou plusieurs de ses établissements sont encore `DRAFT`, `CONFIGURING` ou `BLOCKED`. Ne pas utiliser un statut opérationnel unique au niveau du tenant pour masquer l'état réel des établissements.
- Chaque client doit avoir au moins un MANAGER associé au bon tenant. Le SUPER_ADMIN peut créer ou inviter ce MANAGER pendant l'onboarding ou après la création initiale ; il doit être associé aux établissements auxquels il est autorisé à accéder conformément à R24.2. L'invitation en attente ne bloque pas les configurations techniques, mais au moins un MANAGER effectivement associé est obligatoire avant l'activation opérationnelle du premier établissement.

**R23.2 — Multiple Establishments & Resource Scope**

- Hiérarchie de rattachement : `CLIENT (TENANT) → ESTABLISHMENTS → POS / MENU / EDGE BOX / CAMERAS / DETECTION ZONES / CV CONFIGURATION`.
- Chaque établissement possède sa propre configuration opérationnelle : intégration POS et identifiants, menu et références POS, Edge AI Box associée, caméras et zones, affectation du modèle CV, mappings nécessaires et paramètres métier/CV.
- Une entreprise peut posséder plusieurs établissements. Chaque établissement est configuré, validé et activé indépendamment ; une panne ou une configuration incomplète dans l'un ne bloque pas les autres (→ R22.2).
- Les ressources restent rattachées au tenant et à l'établissement correspondants. Les secrets POS et RTSP ne sont jamais partagés entre établissements par simple copie ; seuls les paramètres non secrets peuvent être copiés selon les règles applicables (→ R22.1, TD25).

**R23.3 — Client Onboarding Wizard & Operational Readiness**

Le SUPER_ADMIN dispose d'un `Client Onboarding Wizard` dans l'interface Cloud. Il guide la configuration, mais ne remplace pas les modules permanents de gestion : POS, menu, utilisateurs, Edge Box, caméras, modèles CV et paramètres restent modifiables après l'onboarding selon les permissions.

**Étapes guidées du Wizard**

1. Informations de l'entreprise et création du tenant (`ACCOUNT_ACTIVE`).
2. Création des établissements et définition de leurs informations.
3. Configuration de l'intégration dans le POS Integration Hub pour chaque établissement : fournisseur, URL/identifiants propres, permissions de lecture et test de connexion (→ R6, TD19–TD30).
4. Synchronisation des données disponibles ; import CSV/Excel ou saisie manuelle si le catalogue POS n'est pas exposé ; vérification du menu, des prix, quantités, catégories et références POS (→ R28–R29).
5. Création ou invitation du MANAGER et affectation aux établissements autorisés (→ R24.2).
6. Enregistrement de l'Edge AI Box, installation de RADA Edge Runtime, appairage Cloud et vérification de son état `ACTIVE` (→ R36.3, TD13–TD14).
7. Création des caméras, association à l'établissement et à la Box, configuration RTSP et test local par Edge Runtime (→ R16.2, TD16, TD32).
8. Configuration d'au moins une zone de détection par caméra activée.
9. Affectation et déploiement d'un modèle CV compatible sur la Box (→ R17–R18).
10. Vérification des mappings CV nécessaires, des catégories, des délais et des paramètres métier (→ R2.2, R8.2, R27).
11. Exécution de la checklist finale et activation indépendante de chaque établissement éligible en `OPERATIONAL`.

**Comportement fonctionnel obligatoire**

- Afficher une progression ainsi que les états `COMPLETED`, `PENDING`, `IN_PROGRESS`, `BLOCKED` et `ERROR` pour chaque étape.
- Sauvegarder automatiquement les données et permettre au SUPER_ADMIN de quitter puis reprendre le Wizard.
- Permettre le retour aux étapes précédentes sans effacer les configurations déjà validées ; toute modification qui invalide une validation doit déclencher un nouveau contrôle de l'étape dépendante.
- Afficher des erreurs compréhensibles, leur cause connue et une action corrective ; conserver l'historique des validations.
- Gérer plusieurs établissements dans le même tenant sans mélanger leurs configurations ni leurs statuts.
- Le Wizard n'active pas automatiquement les ressources simplement parce qu'une étape est renseignée : les tests techniques et validations doivent être réellement réussis.

**Checklist obligatoire avant `OPERATIONAL` (par établissement)**

- [ ] Tenant créé et compte administratif `ACCOUNT_ACTIVE`.
- [ ] Établissement créé et rattaché au bon tenant.
- [ ] Abonnement, limites et statut de paiement vérifiés (→ R26).
- [ ] Au moins un MANAGER actif associé au tenant et autorisé sur l'établissement.
- [ ] POS connecté et testé avec les permissions de lecture requises, ou mode manuel/import explicitement sélectionné et validé lorsque le POS ne fournit pas le catalogue.
- [ ] Menu validé : produits utilisables, prix, quantités, catégories et références POS nécessaires vérifiés ; données incomplètes explicitement traitées.
- [ ] Intégration POS et synchronisation dans un état compatible avec l'exploitation ; une simple connexion API ne suffit pas.
- [ ] Edge AI Box appairée, `ACTIVE` et joignable.
- [ ] RADA Edge Runtime installé, démarré et déclaré opérationnel.
- [ ] Au moins une caméra associée à la bonne Box et à l'établissement.
- [ ] Test RTSP local réussi par Edge Runtime.
- [ ] Au moins une zone de détection valide configurée pour chaque caméra activée.
- [ ] Modèle CV compatible, validé et déployé sur la Box.
- [ ] Mapping valide pour les classes CV nécessaires aux catégories commerciales utilisées.
- [ ] Paramètres métier obligatoires renseignés (délais, seuils, horaires, tolérances et compositions applicables).

Les éléments non applicables doivent porter un état explicite `NOT_APPLICABLE` avec justification et validation SUPER_ADMIN ; ils ne sont jamais assimilés silencieusement à un succès. Le système enregistre pour chaque contrôle son résultat, la date, l'utilisateur responsable et, le cas échéant, la justification. Si un prérequis échoue ou reste en attente, l'établissement ne peut pas passer à `OPERATIONAL` et l'interface indique précisément les éléments bloquants.

Une validation POS manuelle ne doit pas être interprétée comme une intégration API POS active : l'établissement peut utiliser le mode menu manuel/importé uniquement si les règles de rapprochement disposent des données POS nécessaires. Si le POS ne transmet pas les commandes, le système ne doit pas prétendre effectuer le rapprochement automatique POS/CV ; ce cas doit rester bloqué pour l'exploitation normale ou être explicitement défini comme mode limité dans une décision ultérieure.

### R24 — Authentication, Roles & Permissions

**R24.1 — Authentication.** Chaque utilisateur a ses propres identifiants (email ou identifiant + mot de passe sécurisé). Les mots de passe sont stockés uniquement sous forme de hash sécurisé (→ R35). L'authentification multi-facteurs (MFA) est obligatoire pour le SUPER\_ADMIN et le MANAGER.

**R24.2 — Roles & Permissions (MVP)**

- **SUPER\_ADMIN** : administration globale RADA AI. Plusieurs comptes SuperAdmin sont possibles.
- **MANAGER** : utilisateur côté client, rattaché à ses établissements. Il consulte alertes, rapports et montants de ses établissements et gère leur menu (→ R30) et examine leurs anomalies (→ R33.3). Il ne crée pas de catégories et ne gère ni les utilisateurs, ni les caméras, Edge AI Box, modèles CV et mapping CV.
- **OWNER** et **STAFF** : reportés après le MVP.
- Les comptes MANAGER sont créés et gérés par le SuperAdmin.
- Un utilisateur ne reçoit jamais de permissions supérieures à son rôle ; toute autorisation est vérifiée côté serveur (→ R35).

### R25 — SuperAdmin

Compte RADA AI indépendant des comptes clients. Il peut : voir tous les clients et utilisateurs ; créer et gérer les clients et les comptes manager ; activer, suspendre, désactiver ; gérer les abonnements ; superviser intégrations POS, modèles CV, caméras et Edge AI Box (→ R16.2, R36.3) ; gérer catégories et mapping CV (→ R28.3) ; configurer délais, horaires, seuils et tolérances ; consulter les statistiques globales ; gérer les paramètres de la plateforme. L'accès aux preuves (snapshots) des clients est limité au support et journalisé. Tous ses accès sont journalisés (→ R33.2).

### R26 — Subscription Management

RADA AI gère pour chaque client : plan, prix, dates de début et d'expiration, statut de paiement, limites d'utilisation, suspension ou renouvellement.

- **Impayé ou expiration** : 7 jours de grâce, puis lecture seule. Le dashboard reste consultable ; il n'y a plus de nouvelles alertes ni de nouveaux rapprochements.
- Les données ne sont jamais supprimées. À la réactivation, la file Edge est synchronisée dans la limite de 72 h (→ R37).
- Le SuperAdmin peut aussi suspendre un client manuellement.
- **Limites d'usage** : nombre d'établissements, de caméras et de comptes manager (P10).

## 7. Client Configuration & Customization

### R27 — Configuration-Driven Behavior

Les paramètres propres aux clients et établissements (menus, catégories et mapping CV, intégration POS, paramètres CV, caméras et zones de détection, seuils de confiance, délais par catégorie, tolérances, horaires et politique de fin de service, devise et mode de prix, période du prix de référence, seuils d'alerte, compositions) sont des données configurables depuis l'interface. Ils sont définis par le SuperAdmin lors de la configuration initiale du client et modifiables ensuite ; chaque modification est journalisée (→ R33.2) et ne change jamais rétroactivement les anomalies passées (→ R19.2). L'ajout ou la configuration d'un client ne nécessite aucune modification du code métier commun.

### R28 — Menu Storage, Scope & Product Data

**R28.1 — Menu Storage & Scope**

- Les menus sont stockés et gérés en base de données, jamais codés en dur, et modifiables depuis l'interface.
- Chaque menu appartient à un établissement précis ; chaque produit est rattaché au bon tenant et au bon établissement. Une entreprise multi-établissements peut avoir des menus différents.
- Une modification de menu n'affecte que l'établissement concerné, jamais les autres établissements ni les autres clients.
- Un menu peut être **copié** vers un autre établissement de la même entreprise ; la copie est indépendante, sans partage en direct (P9).

**R28.2 — Menu Product Data.** Chaque produit comprend : nom, identifiant interne unique, référence POS (si disponible), catégorie (→ R2.1), prix de vente (→ R19.3), établissement, statut actif / inactif, composition éventuelle (→ R3).

**R28.3 — Category Management (« Gestion du menu »)**

- Aucune interface indépendante : toute la gestion des catégories est intégrée à l'interface « Gestion du menu » du SUPER\_ADMIN.
- Cette interface permet de créer, modifier et désactiver les catégories ; de gérer les produits et leur affectation aux catégories ; de configurer le mapping CV (→ R2.2). À la création d'une catégorie, le SUPER\_ADMIN sélectionne les produits concernés ou crée de nouveaux produits et les affecte, depuis la même interface.
- Une catégorie créée puis activée (délais renseignés, → R8.2) est automatiquement disponible dans la configuration des menus des établissements concernés, dans le mapping CV et dans le Matching Engine.
- Une catégorie utilisée n'est jamais supprimée définitivement : elle est désactivée, avec conservation de l'historique (→ R31). La désactivation est refusée tant que des produits actifs ou des classes CV mappées y sont rattachés (P15).
- Les compositions (→ R3), la séparation multi-tenant (→ R22.1) et la traçabilité des modifications (→ R33.2) sont conservées ; une catégorie créée a pour portée un client (P15).

### R29 — Menu Import & Validation

- Trois méthodes : saisie manuelle, import CSV / Excel, synchronisation POS (→ R7). Le choix et les données sont propres à chaque établissement (→ R23.2).
- Séquence de validation : sélectionner le fournisseur POS et configurer l'intégration dans le Hub ; saisir les identifiants propres à l'établissement ; tester la connexion et les permissions de lecture ; synchroniser les données disponibles ; importer ou créer les produits manquants ; vérifier les références POS, prix, quantités et catégories ; configurer les mappings nécessaires ; valider les données avant de considérer le menu prêt.
- Une connexion API réussie ne suffit pas à déclarer le menu ou l'intégration opérationnels : la disponibilité, la fraîcheur et la qualité des données doivent aussi être vérifiées (→ R6.2, R6.5).
- Si le POS est connecté mais n'expose pas de catalogue, le SUPER_ADMIN peut utiliser l'import CSV/Excel ou la saisie manuelle pour le menu. Cela ne remplace pas la nécessité de disposer des données de commandes POS pour le rapprochement automatique.
- Produit sans catégorie : signaler et maintenir en attente de classification/mapping ; ne pas attribuer de catégorie arbitraire (→ R2.1).
- Référence POS manquante ou incorrecte : signaler l'erreur et empêcher que la ligne concernée soit considérée comme validée pour le rapprochement.
- Synchronisation incomplète : conserver un état explicite, afficher la dernière synchronisation et `synced_through` ; ne pas la déclarer entièrement opérationnelle.
- Avant enregistrement définitif d'un import, le système vérifie : champs obligatoires, validité des prix, doublons, catégories, références POS et quantités.
- Les lignes invalides sont signalées ; aucune donnée incorrecte n'est enregistrée silencieusement. Une ligne non résolue peut rester `DATA_INCOMPLETE`, sans fausse anomalie financière.

### R30 — Menu Management Permissions

Gestion des menus conforme au RBAC (→ R24.2), autorisée côté backend :

- **SUPER\_ADMIN** : tous les clients, dont la création des catégories et le mapping CV (→ R28.3).
- **MANAGER** : produits, prix, affectation des produits aux catégories disponibles, formules et activation du menu de ses établissements ; ni création de catégories ni mapping CV ; jamais le menu d'un autre client.
- OWNER et STAFF : après le MVP.

### R31 — Menu History & Product Deactivation

- Les modifications importantes (prix, catégorie, composition, nom, activation / désactivation) conservent leur historique et sont journalisées (→ R33.2). Une modification de prix ne change jamais les montants historiques (→ R19.2).
- Un produit retiré de la vente est désactivé, non supprimé : plus proposé pour de nouvelles opérations ni considéré comme actif, mais il conserve ses références POS et ses données historiques et reste consultable dans les anciens événements et rapports. Aucune suppression physique ne doit compromettre l'intégrité de l'historique.

## 8. Alerts, Audit & Data Integrity

### R32 — Automatic Alerting

- RADA envoie automatiquement des alertes au manager lorsqu'une anomalie répond aux critères de notification (→ R4, R12, R15).
- **Canal (MVP)** : dashboard uniquement. WhatsApp est prévu en phase 2.
- **Destinataires** : les managers de l'établissement concerné. Les critères et seuils sont configurés par le SuperAdmin (P7).
- Contenu possible : type d'anomalie, catégorie, quantité, heure, établissement, impact financier estimé, niveau de confiance, référence de l'événement.
- Une anomalie ne génère qu'une seule alerte : pas de doublon dû aux synchronisations ou retraitements (→ R34.1).

### R33 — Evidence, Traceability & Audit

**R33.1 — Evidence & Traceability.** Chaque anomalie conserve : événement CV, événement POS associé ou manquant, horodatages, identifiants techniques, caméra et établissement, calcul financier, historique des changements de statut.

- **Snapshots** : aucune vidéo continue n'est stockée. Un snapshot n'est pris que pour une anomalie, conservé 30 jours, et activable ou désactivable par établissement (par le manager ou le SuperAdmin).
- Anomalies et historiques conservés 12 à 24 mois.
- Avant le pilote : vérification des obligations de conformité vie privée (CNDP au Maroc : déclaration, information des clients) avec un juriste (P11).

**R33.2 — Audit Trail.** Sont journalisés : connexions, création d'utilisateurs, modifications de menu, de prix, de catégories et de mapping CV, changements de modèle CV (import, validation, déploiement), ajout et modification de caméras et d'Edge AI Box (appairage, activation, désactivation, révocation), revues manager des anomalies, modifications de paramètres et d'intégrations POS, actions administratives (dont accès SuperAdmin), changements de statut des anomalies.

**R33.3 — Manager Review of Anomalies**

- Pour les anomalies de ses établissements, le MANAGER peut : consulter l'anomalie ; vérifier son snapshot si disponible (→ R33.1) ; **confirmer** ou **contester** l'écart ; ajouter un commentaire ; marquer l'anomalie comme **examinée**.
- La revue est facultative : elle n'est requise ni pour le rapprochement ni pour l'alerte (→ R1).
- La revue est distincte du statut (→ R4) : elle ne modifie ni le statut, ni le montant gelé (→ R19.2), ni les preuves. Une anomalie contestée reste conservée, visible et comptée ; elle est signalée « contestée » dans le dashboard et les rapports (P17).
- Chaque action est enregistrée dans l'historique d'audit : utilisateur, date et heure (UTC), valeur précédente et nouvelle ; une décision peut être modifiée, l'historique conserve toutes les versions (→ R33.2).
- Vocabulaire neutre (→ R4) : « écart confirmé » / « écart contesté », jamais « vol ». Un MANAGER n'agit que sur ses établissements (→ R22.1, R24.2).

### R34 — Idempotency, Event Integrity & Timestamps

**R34.1 — Idempotency & Event Integrity**

- Tout événement POS ou CV possède un identifiant unique, un horodatage et une origine identifiable. Les événements invalides ou incomplets sont rejetés ou placés en état d'incertitude (`DATA_INCOMPLETE`).
- Un même événement n'est jamais traité plusieurs fois comme nouveau : les synchronisations répétées (y compris la resynchronisation Edge, → R37) ne créent ni double vente, ni double détection, ni double alerte.

**R34.2 — UTC Timestamps.** Les événements sont enregistrés en UTC et présentés dans le fuseau horaire local de l'établissement.

### R35 — Security & Credential Protection

- Toute opération est authentifiée et autorisée côté serveur.
- Mots de passe (hash), clés API, tokens POS, identifiants RTSP, identifiants des Edge AI Box et autres secrets sont protégés : chiffrés au repos, protégés en transit, accessibles aux seuls composants autorisés, masqués dans l'interface et les logs, renouvelables et révocables.
- Les secrets d'un client ne sont jamais consultables par un autre client.
- Durcissement de l'infrastructure : → TD7.

## 9. Cloud & Edge AI Operational Rules

### R36 — Cloud / Edge Split & Communication

**R36.1 — Cloud / Edge Responsibility Split**

- Architecture hybride. Le **Cloud** est la source de vérité : backend et logique métier, **rapprochement POS / CV**, authentification, données multi-tenant, intégrations POS, menus, anomalies, alertes, analytics, registre des modèles CV, opérations SuperAdmin.
- L'**Edge AI Box** de chaque établissement gère : connexion aux caméras locales, acquisition RTSP, inférence CV temps réel, détection et suivi d'objets, détection de la remise physique, génération d'événements locaux horodatés, stockage temporaire en cas de coupure réseau. L'Edge n'envoie que des événements de détection, avec leur classe CV ; la catégorie commerciale est attribuée par le Cloud (→ R2.2) (P1).
- Le Cloud n'assure pas l'inférence vidéo continue dans l'architecture initiale.
- Les flux RTSP sont lus exclusivement par l'Edge AI Box, localement (→ R16.2).

**R36.2 — Edge-to-Cloud Communication**

- Chaque Edge Box communique de façon sécurisée et authentifiée avec le Cloud.
- Elle transmet : événements de détection et de remise, état de santé (heartbeat), snapshots autorisés, statut de synchronisation, résultats des commandes SUPER\_ADMIN (test RTSP, aperçu, diagnostic). La communication est toujours initiée par la Box. Détail technique : → TD12–TD18.
- Le streaming vidéo continu vers le Cloud n'est pas requis pour le fonctionnement normal.

**R36.3 — Edge AI Box Registration, Pairing & Lifecycle**

- Le SUPER\_ADMIN crée l'établissement, puis ajoute une Edge AI Box depuis l'interface : identifiant, tenant et établissement. Le système génère un code d'appairage temporaire permettant à la Box de s'enregistrer automatiquement auprès du Cloud lors de sa première installation (→ TD13).
- Le déploiement standard raccorde la Box au réseau local de l'établissement par Ethernet RJ45 (→ TD31). Après installation de RADA Edge Runtime, la Box s'appaire au Cloud et doit apparaître `ACTIVE` avant que le SUPER_ADMIN puisse lui associer des caméras ou lancer un test RTSP.
- Après authentification, la Box apparaît dans le tableau de bord SUPER\_ADMIN avec : état de connexion, version logicielle, ressources, connectivité réseau, caméras associées, modèle CV actif, dernière synchronisation.
- Le SUPER\_ADMIN peut associer la Box aux caméras de son établissement, déployer des modèles (→ R18.2), la désactiver, révoquer son accès et lancer un diagnostic. Une Box ne peut pas être utilisée pour tester une caméra tant que son Runtime n'est pas opérationnel.
- Une Box n'appartient qu'à un seul établissement ; elle ne reçoit que la configuration et les modèles de son client (→ R22.1). Le Cloud refuse tout événement d'une Box désactivée ou révoquée.
- Toutes ces opérations sont journalisées (→ R33.2).

### R37 — Internet Interruption Management

- Pendant une coupure Internet, l'Edge Box continue la détection et le traitement local des événements.
- Les événements non transmis sont conservés dans une file locale persistante : **72 h** ou limite du disque, avec suppression des snapshots avant les événements, et alerte à 80 % de remplissage (P12).
- À la reconnexion : synchronisation des événements en attente, horodatages d'origine conservés, doublons rejetés par idempotence (→ R34.1), aucune alerte dupliquée ni écart financier créé par la synchronisation. Le Cloud rapproche alors ces événements ; aucune anomalie n'est créée pendant la coupure.
- Le Cloud détecte la coupure par l'absence de heartbeat (→ R38) : tant que la Box est hors ligne, aucune anomalie n'est créée pour l'établissement et les lignes POS restent en `PENDING_RECONCILIATION` (P18).

### R38 — Operational Monitoring

- RADA surveille : caméras, flux RTSP, Edge Boxes (dont connectivité), modèles CV (modèle et version actifs, moteur d'inférence, erreurs de chargement et d'exécution, temps d'inférence, ressources, état du déploiement), intégrations POS (disponibilité API, erreurs, fraîcheur des données, dernière synchronisation réussie), synchronisation, backend, base de données, traitements d'arrière-plan, notifications, et le taux d'événements `AMBIGUOUS` / `DATA_INCOMPLETE` / `PENDING_RECONCILIATION` par établissement (→ R15).
- Toute défaillance critique génère une alerte opérationnelle pour l'équipe d'administration RADA AI.
- **Pannes et pertes de communication** : chaque Edge AI Box envoie un heartbeat (→ TD12) ; elle est déclarée hors ligne après plusieurs heartbeats manqués (départ : heartbeat 60 s, hors ligne après 3 manqués, réglable). Une caméra dont le flux est perdu est signalée. Le SUPER\_ADMIN voit ces états et la dernière synchronisation de chaque Box (→ R36.3) ; l'alerte est opérationnelle (équipe RADA), jamais envoyée au manager (P18).
- Une défaillance chez un client n'affecte pas les autres (→ R22.2). Seuils et métriques d'infrastructure : → TD8.

### R39 — Backup & Recovery

- Sauvegardes automatiques de : base PostgreSQL, configuration critique de l'application, fichiers importants et artefacts de modèles.
- Les sauvegardes de la base sont stockées séparément du serveur principal (copie sur S3).
- **Fréquence** : quotidienne, conservée 14 à 30 jours. **Test de restauration** : mensuel. **Objectifs** : perte maximale 24 h, restauration en moins de 4 h (P12).
- Une sauvegarde n'est pas considérée fiable tant que sa restauration n'a pas été testée.

## 10. Technical & Architecture Decisions

Décisions de déploiement et d'architecture : elles ne sont pas des règles métier. TD12–TD18 (section 10.1) complètent R36, R37, R38 et TD7 ; TD19–TD30 (section 10.2) précisent le POS Integration Hub (→ R6.4, R6.5) et complètent TD11 et TD12 ; TD31–TD32 définissent le réseau Ethernet et la connectivité locale caméra ↔ Edge. Les règles d'onboarding sont définies en R23. Aucune décision P14–P27 n'est déclarée validée par cette mise à jour.

| ID | Décision |
| --- | --- |
| TD1 | Hébergement : AWS ; AWS Lightsail privilégié pour le lancement en production. L'application ne dépend pas de logique spécifique AWS empêchant une migration future. |
| TD2 | Baseline initiale (1–5 cafés) : Lightsail, Ubuntu Server 24.04 LTS, 2 vCPU, 4 Go RAM, 80 Go SSD, Docker Compose ; évolutive selon la consommation mesurée. Budget cible hébergement Cloud < 50 EUR/mois (hors matériel Edge, caméras, installation, développement, autres frais d'exploitation). |
| TD3 | Conteneurisation : services Cloud conteneurisés — Frontend, Backend FastAPI, PostgreSQL, Redis, Background Worker, Reverse Proxy ; configuration propre à chaque service ; redémarrage automatique après défaillance. |
| TD4 | PostgreSQL : base relationnelle principale ; peut tourner sur la même instance Lightsail au lancement ; stockage persistant, sauvegardes automatiques (→ R39), intégrité transactionnelle, migrations ; jamais exposée directement sur Internet. |
| TD5 | Redis : cache temporaire et coordination des traitements d'arrière-plan (synchro POS, alertes, notifications, rapports, événements différés) ; jamais seul support d'événements métier critiques ni d'enregistrements financiers. |
| TD6 | Stockage objet : Amazon S3 supporté pour snapshots autorisés, artefacts et versions de modèles CV (les modèles importés par fichier, → R18.1, ne nécessitent pas d'hébergement préalable sur AWS : stockage S3 ou local, avec checksum), rapports exportés ; séparé des données relationnelles ; accès par permissions et credentials. |
| TD7 | Sécurité d'infrastructure : HTTPS pour tout trafic public, SSH restreint, firewall, aucun port PostgreSQL / Redis public, aucun secret dans Git, authentification sécurisée Edge ↔ Cloud (→ TD13). |
| TD8 | Supervision & capacité : suivi CPU, RAM, disque, réseau, taille de la base, files de tâches, disponibilité API / DB / worker / Redis, connectivité Edge ; montée en capacité lorsque des seuils (à définir) sont dépassés. |
| TD9 | Environnements : Development, Testing/Staging, Production ; déploiements de production contrôlés ; migrations de base vérifiées avant toute modification de production. |
| TD10 | Évolutivité : montée progressive possible (EC2, RDS, S3, serveurs de traitement dédiés, monitoring AWS, déploiement distribué) sans réécriture ; toute migration préserve données des tenants, historique des alertes, configurations POS, affectations de modèles CV, audit et règles métier. |
| TD11 | Connecteurs POS : développés et maintenus dans le code source RADA, un connecteur par fournisseur POS, réutilisé pour tous les clients compatibles (→ R6.1). |

### 10.1 Compléments techniques Edge ↔ Cloud (TD12–TD18)

**Edge Runtime.** RADA Coffee Edge Runtime est un composant logiciel indépendant, installé sur chaque Edge AI Box. Il est développé, versionné et déployé indépendamment de l'application Cloud, et ne communique avec le Backend que par les API sécurisées de TD12. Ses responsabilités :

1. connexion aux caméras IP et acquisition des flux RTSP (→ R16.2) ;
2. téléchargement et chargement des modèles CV validés et assignés par le Cloud (→ R17.2, R18) ;
3. inférence CV locale en temps réel ;
4. détection et suivi des objets et des remises physiques ;
5. génération et stockage local des événements CV (→ TD17) ;
6. communication sécurisée avec le Cloud et synchronisation des événements (→ R36.2) ;
7. continuité du traitement local en cas de coupure Internet (→ R37) ;
8. mise à jour contrôlée des modèles CV sans réinstallation du Runtime (→ TD15).

Référence technique pour le développement et le déploiement en production. Les valeurs numériques sont des valeurs de départ, réglables.

**TD12 — API Edge ↔ Cloud.** HTTPS (TLS), JSON, API versionnée (`/api/edge/v1`). Toutes les connexions sont initiées par la Box : aucun port entrant à ouvrir chez le client. Endpoints :

- `POST /register` : appairage (code → identifiants, → TD13).
- `GET /config` : configuration complète versionnée (→ TD16).
- `POST /events` : événements CV par lot, idempotent (→ TD17).
- `POST /heartbeat` : état, version, ressources, état des caméras, `config_version` appliquée ; la réponse signale une nouvelle configuration ou commande.
- `POST /sync` : état de la file locale et reprise après coupure (→ R37).
- `GET /commands` et `POST /commands/{id}/result` : commandes SUPER\_ADMIN (test RTSP, aperçu, diagnostic, mise à jour).
- `GET /models/{version}` et `GET /runtime/{version}` : téléchargement des artefacts (URL signée, checksum).
- `POST /snapshots` : preuves autorisées (→ R33.1).

Toute requête est authentifiée par les identifiants de la Box ; le Cloud en déduit client et établissement et ignore tout autre identifiant déclaré.

**TD13 — Enregistrement, activation, révocation.** La création de la Box par le SUPER\_ADMIN la place en `PENDING` et génère un code d'appairage à usage unique, lié à cette Box, expirant (départ : 24 h). La Box échange le code contre des identifiants propres (secret ou certificat) générés par le Cloud, stockés chiffrés localement et renouvelables. Statuts : `PENDING` → `ACTIVE` ↔ `DISABLED` ; `REVOKED` est définitif (identifiants invalidés immédiatement, nouvel appairage nécessaire). Seule une Box `ACTIVE` est acceptée par l'API.

**TD14 — Installation et supervision du Edge Runtime.** Edge Runtime livré en conteneurs versionnés (Docker Compose, cohérent avec TD3) sur la machine locale. Installation par script ; configuration locale minimale (URL du Cloud + code d'appairage), le reste via `GET /config`. Démarrage automatique au boot (service système + redémarrage automatique des conteneurs) et watchdog local. Supervision distante par heartbeat (état des services, version, CPU / RAM / disque / température, caméras) ; logs de diagnostic remontés à la demande. La file locale d'événements est persistante (→ R37). **Raccordement réseau standard :** la Box est reliée au routeur ou au switch de l'établissement par Ethernet RJ45 (→ TD31) ; le Wi-Fi n'est pas requis pour une installation standard.

**TD15 — Déploiement et mise à jour.** Les versions du Edge Runtime et des modèles CV sont publiées dans le registre Cloud (→ R17) et déployées Box par Box (lot pilote d'abord). Le modèle CV est un artefact distinct du Runtime, avec sa propre version : il se met à jour et se restaure sans réinstaller le Runtime. La Box télécharge l'artefact, vérifie checksum et signature, l'installe à côté de la version active, exécute une validation locale (chargement, inférence sur image de test, flux caméra) puis bascule. Échec de validation ou dégradation constatée après bascule : retour automatique à la version précédente, conservée localement jusqu'à confirmation ; résultat remonté au Cloud (statuts R18.2). Mises à jour planifiées hors horaires de service (→ R13) sauf forçage du SUPER\_ADMIN. Un `.engine` n'est déployé que sur les Boxes de matériel et de runtime compatibles.

**TD16 — Configuration à distance.** Le SUPER\_ADMIN gère depuis le Cloud les caméras, adresses IP et paramètres RTSP, zones, paramètres CV (dont le seuil minimal d'émission des détections) et version de modèle assignée. Pour une caméra, le Cloud enregistre la configuration et la transmet à la Box associée ; Edge Runtime teste et ouvre localement le flux RTSP, puis retourne l'état du test et, uniquement sur demande, une image d'aperçu ponctuelle transitoire. Après configuration des zones dans l'interface Cloud, une nouvelle version est publiée et récupérée par la Box (`GET /config`) ; elle est appliquée de façon atomique et la Box accuse réception (`applied_version`). En cas d'échec, elle conserve la dernière configuration valide ; hors ligne, elle fonctionne sur la dernière configuration reçue. **Le Cloud ne contacte jamais directement l'adresse IP ou le flux RTSP de la caméra.** Les identifiants RTSP ne transitent que chiffrés, vers la seule Box associée.

**TD17 — Contrat des événements.** JSON versionné (`schema_version`), envoyé par lots. Champs : `event_id` (UUID généré par la Box, clé d'idempotence, → R34.1), `event_type` (`HANDOVER_DETECTED`), `tenant_id`, `establishment_id`, `box_id`, `camera_id`, `cv_class`, `confidence` (0–1), `quantity` (entier ≥ 1 ; 1 par article, → R14), `detected_at` (UTC, ISO 8601, → R34.2), `model_version`, `evidence` (optionnel : référence du snapshot si activé, → R33.1). La catégorie commerciale est absente du contrat : le Cloud l'attribue (→ R2.2). Réponse par événement : `accepted`, `duplicate` ou `rejected` (motif) ; un événement invalide est rejeté ou placé en `DATA_INCOMPLETE` (→ R34.1).

**TD18 — Ordre de développement et d'intégration.**

1. API Cloud et réception d'événements simulés (simulateur d'Edge) sur le contrat TD17.
2. Fonctionnalités Cloud : menu, catégories et mapping, POS, rapprochement, anomalies, alertes, dashboards, revue manager, administration des caméras, Boxes et modèles.
3. Edge Runtime : appairage, configuration, RTSP, inférence, file locale, heartbeat, mises à jour.
4. Intégration et tests réels : caméras et POS du pilote, coupures Internet et POS, rollback, calibration des paramètres.

### 10.2 RADA POS Integration Hub (TD19–TD30)

Référence technique du Hub (→ R6.4, R6.5). Elle complète TD11 et ne modifie aucune règle métier validée. Les valeurs numériques sont des valeurs de départ, réglables et à calibrer pendant le pilote.

**TD19 — Architecture et composants.** Le Hub est un module du backend FastAPI (monolithe modulaire, → TD3), exécuté par le Backend pour les API et par le Background Worker pour la synchronisation (→ TD5). Il n'est pas un service séparé au lancement ; ses frontières internes permettent de l'extraire plus tard (→ TD10).

```
Fournisseur POS ──► [Webhook Receiver] ─┐
                                        ├─► [Raw Payload Store] ─► [Connector] ─► [Normalization Engine]
Fournisseur POS ◄── [Poller / Sync Orchestrator] ─┘                                        │
                                                                    [Mapping Service] ◄────┤
                                                                                           ▼
 SUPER_ADMIN ► [Admin API] ► [Integration Config + Credential Vault]       Tables POS normalisées (PostgreSQL)
                              [Health Monitor] ◄── toutes les étapes                       │
                                                                                           ▼
                                                                            Matching Engine POS / CV (R8)
```

| Composant | Responsabilité |
| --- | --- |
| Connector Registry | Liste des connecteurs disponibles, version, capacités déclarées (→ TD20). Le cœur ne référence jamais un fournisseur par son nom. |
| Connector (un par fournisseur) | Appels API du fournisseur, authentification, lecture des commandes et du catalogue, analyse des webhooks, conversion vers le format normalisé. |
| Integration Config Service | Configuration par établissement : fournisseur, URL, mode de synchronisation, paramètres, correspondances de champs et de statuts. |
| Credential Vault | Stockage chiffré des identifiants et tokens, par intégration ; jamais renvoyés par l'API ni écrits dans les logs (→ R35). |
| Webhook Receiver | Point d'entrée public : vérifie la signature, enregistre le brut, répond rapidement, traite en arrière-plan. |
| Sync Orchestrator / Poller | Planifie les interrogations, gère curseurs, points de reprise, rattrapage et resynchronisation manuelle. |
| Normalization Engine | Applique le connecteur et la configuration, valide le résultat contre le schéma `rada.pos.order/v1`, applique l'idempotence. |
| Mapping Service | Associe produits et catégories POS aux produits et catégories RADA (→ TD24, R7). |
| Health Monitor | État, fraîcheur (`synced_through`), erreurs, circuit breaker ; alimente R38 et le dashboard SUPER\_ADMIN. |
| Admin API | Opérations SUPER\_ADMIN : test, activation, désactivation, supervision (→ TD26). |

Règle de dépendance : le Matching Engine lit uniquement les tables normalisées (→ TD25). Il n'importe aucun connecteur. PostgreSQL est la source de vérité ; Redis ne sert qu'à la coordination des tâches (→ TD5).

**TD20 — Contrat de connecteur et capacités.** Tout connecteur implémente la même interface :

- `test_connection()` : identifiants valides, API joignable.
- `fetch_orders(since, cursor)` et `fetch_order(external_id)` : lecture incrémentale et unitaire.
- `fetch_catalog()` : catalogue, si exposé (→ R7).
- `parse_webhook(request)` et `verify_webhook(request)` : si le fournisseur propose des webhooks.
- `normalize(raw)` : produit un `NormalizedOrder` (→ TD21).
- `refresh_auth()` : renouvellement du token, si applicable.

Chaque connecteur déclare ses **capacités**, vérifiées à l'activation et affichées au SUPER\_ADMIN :

| Capacité | Conséquence si absente |
| --- | --- |
| `webhooks` | Polling seul. |
| `list_orders_incremental` | Seul le polling par fenêtre de dates ou l'interrogation complète est possible ; fréquence limitée (→ TD22). |
| `line_status` | Statut de ligne déduit du statut de commande (`status_source = ORDER`) ; sinon ligne considérée active (→ R5) et annulations de ligne non détectables. |
| `void_events` | `VOID_AFTER_HANDOVER` non détectable pour cette intégration (→ R6.5). |
| `refund_events` | `REFUND_AFTER_HANDOVER` non détectable pour cette intégration (→ R6.5). |
| `line_category` | Catégorie issue du mapping RADA (→ TD24). |
| `catalog` | Pas de synchronisation de catalogue ; menu saisi ou importé (→ R29). |
| `order_timestamps` | Voir TD21 : sans horodatage de création fiable, l'intégration n'est pas activable. |

Un connecteur est développé d'après la documentation et les essais réels de son fournisseur. Aucun champ n'est supposé présent.

**TD21 — Format JSON normalisé (`rada.pos.order/v1`).** Contrat unique, commun à tous les fournisseurs. Les montants sont des chaînes décimales (→ R19.3), les dates en UTC ISO 8601 (→ R34.2).

```json
{
  "schema_version": "rada.pos.order/v1",
  "order_id": "uuid-rada",
  "source": {
    "provider": "odoo",
    "integration_id": "uuid",
    "external_order_id": "POS-2026-001234",
    "external_version": "2026-11-27T09:14:05Z",
    "received_at": "2026-11-27T09:14:07Z"
  },
  "tenant_id": "uuid",
  "establishment_id": "uuid",
  "order_status": "OPEN",
  "created_at": "2026-11-27T09:12:41Z",
  "updated_at": "2026-11-27T09:14:05Z",
  "currency": "MAD",
  "price_mode": "TTC",
  "lines": [
    {
      "line_id": "uuid-rada",
      "external_line_id": "L1",
      "pos_product_ref": "P-102",
      "product_name": "Cappuccino",
      "category": "HOT_BEVERAGE",
      "category_source": "MAPPING",
      "quantity": "1",
      "unit_price": "22.00",
      "line_status": "ACTIVE",
      "status_source": "LINE",
      "voided_at": null,
      "refunded_at": null,
      "refund_quantity": null,
      "refund_amount": null
    }
  ],
  "data_quality": { "missing_fields": [], "warnings": [] }
}
```

| Champ | Règle |
| --- | --- |
| `order_id` | Identifiant RADA stable, dérivé de (`integration_id`, `external_order_id`). |
| `order_status` | `OPEN`, `PAID`, `CLOSED`, `VOIDED`, `PARTIALLY_REFUNDED`, `REFUNDED`. Statuts du fournisseur convertis par la table de statuts de l'intégration (→ TD24). |
| `created_at` | Heure de création de la commande ou de la ligne chez le fournisseur : celle utilisée par le rapprochement (→ R8.2). `received_at` n'est jamais utilisée à sa place. |
| `category` | Peut être `null` (catégorie « si disponible »). `category_source` : `POS`, `MAPPING` ou `NONE`. Une ligne sans catégorie validée est traitée selon R2.1 (→ `DATA_INCOMPLETE`, pas d'anomalie). |
| `quantity` | `NUMERIC`. Une quantité non entière est conservée et signalée dans `data_quality`. Le rapprochement par unités (→ R8.1) ne l'utilise que si elle est entière ; sinon `DATA_INCOMPLETE`. |
| `unit_price` | Prix unitaire dans le mode de prix (`TTC` par défaut, → R19.1). |
| `line_status` | `ACTIVE`, `VOIDED`, `DELETED`, `REFUNDED`. `status_source` : `LINE`, `ORDER` ou `UNKNOWN`. |
| Remboursements | Portés par la ligne (`refund_quantity`, `refund_amount`) ; un remboursement non rattachable à une ligne est conservé dans `refunds[]` au niveau commande et signalé. |
| Rejet | Un objet qui ne respecte pas le schéma n'entre pas dans les tables normalisées : mise en quarantaine (→ TD23). |

**TD22 — Synchronisation.**

- **Mode par intégration** : `WEBHOOK`, `POLLING` ou `HYBRID` (recommandé quand les deux existent). Le mode est choisi à la configuration selon les capacités du connecteur.
- **Webhooks** : signature vérifiée avant tout traitement ; le brut est enregistré puis le Hub répond `2xx` sans attendre le traitement ; l'identifiant de livraison sert à écarter les doublons.
- **Polling** : récupération incrémentale par curseur du fournisseur ou, à défaut, par `updated_since`. Fréquence de départ : 60 s pendant les horaires de service (→ R13), 5 min hors service, réglable par intégration, dans le respect des limites du fournisseur.
- **Fenêtre de recouvrement** : chaque interrogation redemande les 2 min précédant le dernier point validé, pour ne manquer aucune commande modifiée en limite ; l'idempotence absorbe les doublons.
- **Point de reprise** : le curseur n'avance qu'après enregistrement réussi du lot. Après une interruption, la synchronisation reprend depuis ce point ; un rattrapage rétroactif de 7 jours maximum est possible, ainsi qu'une resynchronisation manuelle depuis une date (SUPER\_ADMIN).
- **Rattrapage des webhooks manqués** : en mode `HYBRID` ou `WEBHOOK`, une interrogation de contrôle (départ : toutes les 5 min) compare à ce qui est reçu ; une comparaison de clôture quotidienne (nombre de commandes, total) est faite lorsque le fournisseur l'expose.
- **Mises à jour, annulations, remboursements** : chaque changement est enregistré comme événement d'une commande (journal en ajout seul, → TD25) ; l'état courant est mis à jour. Une suppression chez le fournisseur sans événement est détectée par comparaison des commandes de la journée de service lors des interrogations (`DELETED`).
- **Fraîcheur (`synced_through`)** : date T garantissant que toutes les modifications chez le fournisseur jusqu'à T ont été reçues. Elle est calculée à partir du début de la dernière interrogation réussie, moins une marge de latence du fournisseur (départ : 60 s). Un silence de webhook ne fait pas avancer T. Si l'intégration n'est pas `HEALTHY` (→ TD23), T n'avance plus.
- **Utilisation par le rapprochement** : une anomalie liée à une remise (→ R9) n'est évaluée que si `synced_through` ≥ heure de la remise + délai de grâce ; sinon la remise reste en `PENDING_RECONCILIATION` (→ R6.3, P1). Les ventes arrivées tardivement (→ R11) sont comparées sur `created_at`, non sur `received_at`.
- **Intégration sans accès en lecture** : un fournisseur qui ne permet ni liste ni lecture de commandes (webhooks seuls) ne peut pas prouver sa fraîcheur : il n'est pas éligible à la création automatique d'anomalies (P23).

**TD23 — Fiabilité et gestion des erreurs.**

| Situation | Traitement |
| --- | --- |
| Réseau, timeout, `5xx` | Retry avec backoff exponentiel et gigue : 5 s, 15 s, 1 min, 5 min, 15 min, puis 1 h au maximum. |
| `429` | Respect de `Retry-After` ; limitation de débit par intégration. |
| `401` / token expiré | Un renouvellement automatique (un seul à la fois par intégration) puis nouvel essai. Échec : intégration `AUTH_FAILED`, synchronisation suspendue, alerte opérationnelle RADA. |
| `403`, `4xx` non récupérable | Pas de retry ; erreur enregistrée, intégration `DEGRADED` ou `AUTH_FAILED` selon le code. |
| Réponse invalide ou schéma modifié | Brut conservé, commande en quarantaine (`pos_errors`), pas d'écriture partielle ; alerte opérationnelle au-delà d'un seuil (départ : 3 occurrences). |
| Doublon (même clé et même contenu) | Ignoré, comptabilisé (`duplicate`) ; jamais de nouvelle vente, ni nouvelle alerte (→ R34.1, R32). |
| Version plus ancienne reçue après une plus récente | Ignorée (arrivée dans le désordre). |
| Version plus récente | Appliquée, événement ajouté au journal. |
| Échecs consécutifs (départ : 5) | Circuit breaker : intégration `UNAVAILABLE` ; essais de reprise espacés ; au retour, rattrapage depuis le dernier point validé. |
| Échec définitif après tous les essais | Mise en file des échecs (dead letter) ; visible au SUPER\_ADMIN ; relançable. |

- **Clé d'idempotence** : (`integration_id`, `external_order_id`, `external_version` ou empreinte du contenu). Les lignes sont identifiées par (`order_id`, `external_line_id`).
- **États de l'intégration** : cycle de vie `DRAFT` → `TESTING` → `ACTIVE` ↔ `DISABLED` ; santé `HEALTHY`, `DEGRADED`, `UNAVAILABLE`, `AUTH_FAILED`.
- **Indépendance** : files, limites et circuit breaker sont propres à chaque intégration ; une panne chez un client ne retarde pas les autres (→ R22.2).
- **Panne POS** : aucune anomalie n'est créée et aucune absence de vente n'est déduite (→ R6.3, TD22). Les remises détectées restent en `PENDING_RECONCILIATION`.
- Chaque échec, retry et changement de santé est journalisé et supervisé (→ R38).

**TD24 — Mapping POS.**

- **Produits** : table de correspondance par intégration (`pos_product_ref` → produit RADA → catégorie RADA). Les associations déjà validées sont préservées lors des synchronisations (→ R7).
- **Résolution de la catégorie d'une ligne**, dans l'ordre : (1) association validée du produit POS ; (2) correspondance catégorie POS → catégorie RADA, si le fournisseur expose une catégorie ; (3) sinon `category = null` : produit à classifier (→ R2.1), ligne en `DATA_INCOMPLETE`, aucune anomalie.
- **Statuts** : table de conversion des statuts du fournisseur vers les statuts normalisés (TD21), par intégration, avec un statut par défaut explicite.
- **Champs** : correspondances déclaratives (chemin source → champ normalisé) dans les limites de ce que le connecteur expose. Aucun script ni code exécutable fourni par le client.
- **Validation avant activation** (→ R6.2) : sur les dernières commandes récupérées (départ : 100), taux de lignes avec catégorie résolue au moins égal à un seuil (départ : 90 %), tous les statuts rencontrés convertis, aucun champ obligatoire manquant.
- Toute modification de mapping s'applique aux nouvelles lignes et aux lignes `DATA_INCOMPLETE` de la journée de service non clôturée ; jamais aux événements clôturés (→ R2.2, R19.2). Elle est journalisée (→ R33.2).

**TD25 — Modèle de données.** Toutes les tables portent `tenant_id` ; horodatages en `timestamptz` UTC ; montants en `NUMERIC` (→ R19.3) ; isolation appliquée côté base (→ R22.1).

| Table | Contenu principal |
| --- | --- |
| `pos_providers` | `code`, nom, version du connecteur, `capabilities` (JSONB), statut. Données RADA, non propres à un client. |
| `pos_integrations` | `id`, `tenant_id`, `establishment_id`, `provider_code`, état (`DRAFT`…), URL, type d'authentification, mode de synchronisation, paramètres, `field_mapping`, `status_mapping` (JSONB), dates et auteur. Une intégration active par établissement. |
| `pos_credentials` | `integration_id`, secret chiffré, `key_version`, expiration, dernière rotation. Écriture seule, jamais lue par l'API (→ R35). |
| `pos_sync_state` | `integration_id`, curseur, point de reprise, `synced_through`, dernière réussite, dernière tentative, échecs consécutifs, santé. |
| `pos_sync_runs` | Une exécution : mode, début et fin, résultat, compteurs (reçus, créés, mis à jour, doublons, rejetés), code d'erreur. |
| `pos_raw_payloads` | Brut reçu (webhook ou polling), identifiant de livraison, empreinte, état de traitement ; conservation limitée (départ : 30 jours, P26). |
| `pos_orders` | Commande normalisée : identifiants externe et interne, statut, dates, devise, mode de prix, version courante. |
| `pos_order_lines` | Lignes normalisées : produit, catégorie, quantité, prix, statut, dates d'annulation et de remboursement. |
| `pos_order_events` | Journal en ajout seul : création, modification, annulation, suppression, remboursement, avec heure fournisseur et heure de réception. |
| `pos_product_mappings` | Correspondances produit et catégorie POS → RADA, validées ou en attente. |
| `pos_errors` | Erreurs, quarantaines et échecs définitifs, avec code, contexte et état de traitement. |

Contraintes : unicité de la clé d'idempotence (TD23) ; unicité (`order_id`, `external_line_id`) ; index sur (`tenant_id`, `establishment_id`, `created_at`) pour le rapprochement. Les changements d'intégration sont enregistrés dans le journal d'audit général (→ R33.2).

**TD26 — API du Hub.** Toutes les routes d'administration exigent le rôle SUPER\_ADMIN, vérifié côté serveur (→ R24.2, R35).

| Route | Rôle |
| --- | --- |
| `GET /api/v1/admin/pos/providers` | Fournisseurs et capacités. |
| `POST` · `GET` · `PATCH /api/v1/admin/pos/integrations[/{id}]` | Créer, lister, modifier une intégration. |
| `PUT /api/v1/admin/pos/integrations/{id}/credentials` | Définir ou renouveler les identifiants (écriture seule). |
| `POST …/{id}/test` | Lance la batterie de tests de R6.2 ; renvoie un rapport par test. |
| `POST …/{id}/activate` · `…/deactivate` | Activation (refusée si le test échoue) et désactivation. |
| `GET …/{id}/status` | État, santé, `synced_through`, dernière synchronisation réussie. |
| `GET …/{id}/sync-runs` · `…/errors` | Historique des synchronisations et des erreurs. |
| `POST …/{id}/sync` | Resynchronisation manuelle depuis une date. |
| `GET` · `PUT …/{id}/mappings` | Mapping produits, catégories, statuts, champs. |
| `POST …/{id}/preview` | Normalise un échantillon de commandes sans l'enregistrer. |
| `POST /api/pos/webhooks/{provider_code}/{integration_id}` | Réception des webhooks (sans jeton utilisateur ; signature propre à l'intégration). |

Format d'erreur commun : `{ "error": { "code", "message", "retryable" } }`. Codes de départ : `POS_AUTH_FAILED`, `POS_UNREACHABLE`, `POS_RATE_LIMITED`, `POS_SCHEMA_MISMATCH`, `POS_WEBHOOK_SIGNATURE_INVALID`, `POS_DUPLICATE`, `POS_MAPPING_MISSING`, `POS_CAPABILITY_MISSING`, `POS_INTEGRATION_NOT_ACTIVE`. Aucun secret n'apparaît dans les réponses ni les logs. Entre le Hub et le Matching Engine : la base de données est la source ; une notification interne (`pos_order_changed`, via Redis) ne sert qu'à déclencher le traitement (→ TD5).

**TD27 — Flux de données.**

1. **Webhook** : le fournisseur envoie → signature vérifiée → brut enregistré → réponse `2xx` → connecteur et normalisation en arrière-plan → idempotence → tables normalisées → notification au Matching Engine.
2. **Polling** : le Sync Orchestrator déclenche l'interrogation → lecture depuis le point de reprise moins le recouvrement → brut enregistré → normalisation → idempotence → tables → avancement du point de reprise et de `synced_through`.
3. **Panne POS et reprise** : échecs → retries puis circuit breaker (`UNAVAILABLE`) → `synced_through` n'avance plus → les remises restent en `PENDING_RECONCILIATION`, aucune anomalie → le POS revient → rattrapage depuis le dernier point validé → les ventes reçues rapprochent les remises en attente → anomalie seulement si, une fois les données à jour, aucune vente ne correspond après le délai de grâce.
4. **Nouveau client sur un fournisseur déjà supporté** : le SUPER\_ADMIN crée l'intégration, saisit URL et identifiants, configure les mappings, lance le test (R6.2), puis active. Aucun code n'est modifié (→ R27).

**TD28 — Ajouter un fournisseur POS.**

1. Étude des capacités réelles (API, authentification, webhooks, limites, données exposées) → fiche de capacités du fournisseur.
2. Développement du connecteur (contrat TD20) dans le code source RADA (→ TD11) ; enregistrement dans le Connector Registry.
3. Tests de contrat sur des réponses réelles enregistrées du fournisseur, et scénarios TD29 applicables à ses capacités.
4. Déploiement par une version Cloud (→ TD9), puis activation chez les clients par configuration seule.

Le cœur du Hub, le format normalisé et le Matching Engine ne changent pas. Seule une évolution du format normalisé crée une nouvelle `schema_version`, avec compatibilité conservée.

**TD29 — Tests POS.** Chaque scénario est joué sur les connecteurs concernés, en recette (→ TD9), puis sur le POS du pilote (→ TD18).

| Domaine | Scénarios |
| --- | --- |
| Commandes | Commande simple ; commande avec formule (expansion, → R3) ; plusieurs lignes ; quantité > 1 ; quantité non entière ; prix TTC et HT ; produit sans catégorie. |
| Cycle de vie | Ligne annulée avant remise ; annulation après remise (`VOID_AFTER_HANDOVER`) ; remboursement partiel et total après remise ; ligne supprimée ; commande modifiée ; vente enregistrée tardivement (→ R11). |
| Synchronisation | Webhook dupliqué ; webhooks dans le désordre ; webhook perdu rattrapé par l'interrogation ; resynchronisation manuelle sans doublon ni double alerte (→ R32). |
| Pannes | API POS indisponible plusieurs heures puis reprise (aucune anomalie, rapprochement au retour) ; token expiré et renouvelé ; renouvellement impossible ; `429` ; réponse au format modifié (quarantaine). |
| Combinaisons | Edge Box hors ligne avec POS disponible (→ R37) ; Edge disponible avec POS en panne ; les deux ; heure locale marocaine et changement d'heure du Ramadan (→ R34.2). |
| Capacités | Fournisseur sans remboursements : `REFUND_AFTER_HANDOVER` non détectable et signalé, sans fausse anomalie ; fournisseur sans statut de ligne. |
| Sécurité et isolation | Signature invalide rejetée ; deux clients sur le même fournisseur avec identifiants distincts ; panne d'un client sans effet sur l'autre (→ R22.2) ; secrets absents des logs. |

Critères d'acceptation : aucune anomalie créée pendant une panne POS ; aucun doublon de vente, de détection ou d'alerte ; aucune perte de commande après reprise ; résultat identique avec un connecteur ou un autre pour les mêmes données normalisées.

**TD30 — Complément API Cloud ↔ Edge : codes d'erreur, limites, sécurité, performances (→ TD12, TD17).** Valeurs de départ, à calibrer. Ce complément ne modifie ni les endpoints ni le contrat d'événements.

| Domaine | Précision |
| --- | --- |
| Format d'erreur | `{ "error": { "code", "message", "retryable", "retry_after_s" } }`. |
| Codes | `EDGE_AUTH_INVALID` (401), `EDGE_BOX_NOT_ACTIVE` (403), `EDGE_PAYLOAD_TOO_LARGE` (413), `EDGE_SCHEMA_INVALID` (422), `EDGE_CLOCK_SKEW` (400), `EDGE_RATE_LIMITED` (429), `EDGE_SERVER_BUSY` (503). Un lot partiellement valide est accepté : chaque événement reçoit `accepted`, `duplicate` ou `rejected` (→ TD17). |
| Limites d'envoi | 100 événements et 256 Ko par requête `POST /events` ; snapshot 2 Mo maximum ; 60 requêtes par minute et par Box. |
| Reprise côté Box | Backoff exponentiel avec gigue sur `429` et `503`, en respectant `retry_after_s` ; envoi des événements les plus anciens d'abord après une coupure (→ R37). |
| Sécurité | TLS 1.2 minimum ; identifiants propres à chaque Box, renouvelables (→ TD13) ; requêtes horodatées avec identifiant unique (rejet des rejeux, tolérance d'horloge : 5 min) ; le Cloud ignore tout `tenant_id` déclaré qui ne correspond pas à la Box (→ TD12). |
| Performances | Enregistrement d'abord, traitement ensuite : `POST /events` répond en moins de 500 ms (p95) pour 100 événements ; `POST /heartbeat` en moins de 200 ms (p95). Mesures suivies par TD8. |

**TD31 — Edge AI Box Network Connectivity (Ethernet RJ45).** Ethernet RJ45 est la méthode standard de raccordement réseau de toutes les Edge AI Box RADA Coffee en déploiement normal.

- Chaque Box doit être reliée par câble Ethernet RJ45 au routeur ou au switch réseau de l'établissement.
- L'attribution de l'adresse IP utilise DHCP par défaut. Une réservation DHCP associant l'adresse MAC de la Box à une adresse IP stable est recommandée pour faciliter l'administration et le diagnostic ; une IP statique peut être utilisée si elle est configurée et documentée par l'administrateur réseau du site.
- Le Wi-Fi n'est pas requis et ne fait pas partie du parcours standard de provisioning. Toute exception future doit être traitée comme une variante de déploiement documentée, et non comme une dépendance du MVP.
- La Box doit pouvoir établir des connexions sortantes HTTPS vers RADA Cloud pour l'appairage, la configuration, heartbeat, commandes, téléchargement des modèles et transmission des événements (→ TD12–TD14).
- Aucun port entrant depuis Internet ne doit être ouvert vers la Box. Les commandes Cloud → Edge empruntent le canal initié par la Box défini en TD12.

**TD32 — Camera-to-Edge Network Connectivity & Camera Provisioning.**

**Principe d'architecture :** l'administration des caméras est centralisée dans RADA Cloud, mais la connexion vidéo réelle est établie exclusivement par RADA Edge Runtime sur l'Edge AI Box de l'établissement.

**Conditions réseau :**

1. La caméra IP et la Box doivent être raccordées au réseau local de l'établissement, ou à des réseaux entre lesquels le routage autorise la communication.
2. Être dans le même sous-réseau IP est recommandé, mais pas obligatoire si le routage est correctement configuré.
3. La Box doit pouvoir joindre l'endpoint RTSP de la caméra sur le réseau local.
4. Le port RTSP requis (souvent TCP 554, selon la configuration de la caméra) doit être autorisé par le pare-feu local.
5. Si les caméras et la Box sont séparées par des VLAN ou sous-réseaux, les règles réseau doivent autoriser explicitement le trafic RTSP nécessaire.
6. La Box doit disposer d'un accès HTTPS sortant vers RADA Cloud. Les caméras n'ont pas besoin d'un accès Internet direct pour le fonctionnement normal.
7. Aucun port forwarding entrant depuis Internet n'est requis pour la Box ; les commandes passent par le mécanisme initié par la Box de TD12.

**Workflow de provisioning caméra :**

1. Le SUPER_ADMIN crée l'établissement et enregistre une Edge AI Box.
2. RADA Edge Runtime est installé ; la Box est raccordée en Ethernet, appairée et confirmée `ACTIVE`.
3. Le SUPER_ADMIN crée la caméra et sélectionne son établissement et sa Box.
4. Le SUPER_ADMIN saisit l'adresse IP, l'URL RTSP et les identifiants ; le Cloud stocke les secrets conformément à R35 et transmet la configuration à la Box.
5. Edge Runtime tente la connexion RTSP localement et renvoie le résultat du test.
6. Sur demande, Edge Runtime renvoie une image d'aperçu ponctuelle et transitoire ; aucun streaming continu n'est envoyé au Cloud.
7. Le SUPER_ADMIN configure les zones de détection dans l'interface Cloud.
8. Le Cloud publie une nouvelle version ; Edge Runtime la récupère et l'applique, puis confirme la version appliquée.
9. La caméra ne peut passer active qu'après test RTSP réussi et définition d'au moins une zone de détection.

Le Cloud ne se connecte jamais directement à la caméra. L'Edge AI Box est le seul composant autorisé à acquérir le flux et à exécuter l'inférence CV locale (→ R16.2, R36.1–R36.2).

## B.1 Chiffres

| Indicateur | Valeur |
| --- | --- |
| Règles initiales (V2) | 98 (R1–R100 ; R13 et R40 absents de l'original) + 3 blocs « Décisions de conception » (44 points) |
| Règles métier finales | 39 (R1–R39), dont 15 règles regroupées en sous-règles (R6.1, R6.2…) ; V3.4 : R2.1–R2.2, R16.1–R16.2, R28.3, R33.3, R36.3 ; V3.5 : R6.4–R6.5 |
| Décisions techniques | 32 (TD1–TD32), hors numérotation des règles ; TD12–TD18 ajoutées en V3.4 ; TD19–TD30 ajoutées en V3.5 ; TD31–TD32 ajoutées en V3.6 |
| Réduction | −60 % de règles ; aucune contrainte métier retirée |

Devenir des 98 règles initiales : 11 conservées (reformulées), 76 fusionnées dans une règle ou sous-règle, 11 déplacées vers les décisions techniques (R85, R86, R90, R91, R92, R93, R95, R97, R98, R99, R100), 0 supprimée sans équivalent. Éléments techniques partiellement déplacés : R70 (→ TD11), R91 (sauvegardes → R39), R96 (métriques → TD8).

## B.2 Correspondance V2 → version finale

| Final | Sources V2 | Intitulé |
| --- | --- | --- |
| R1 | R1, R11 | POS / CV Reconciliation |
| R2 | R5, R62 | Category Mapping |
| R3 | R6, R63 | Menu Composition & Expected Quantities |
| R4 | R11 | Official Vocabulary & Statuses |
| R5 | R4 | POS Sales Capture |
| R6 | R14, R36, R70, R71, R72, R74 | POS Integration (Connectors, Administration & Health) |
| R7 | R69 | POS Catalog Synchronization |
| R8 | R7, R8 | POS / CV Matching (Quantity & Time) |
| R9 | R9 | Unregistered Handover |
| R10 | R10 | POS Without Handover |
| R11 | R15, R19 | Late POS Registration & Automatic Resolution |
| R12 | R16, R17 | Cancellations & Refunds |
| R13 | R20, R45 | Service Window & End of Service |
| R14 | R2, R3 | Class Detection & Individual Counting |
| R15 | R12 | Confidence Threshold |
| R16 | R38 | Client CV Configuration & Camera Management |
| R17 | R39, R75, R77, R79 | CV Model Registry, Versioning & Assignment |
| R18 | R76, R78, R80, R81 | CV Model Import, Validation, Deployment & Rollback |
| R19 | R21, R22, R23, R24, R50, R67 | Financial Estimation & Integrity |
| R20 | R25 | Establishment Noise Baseline |
| R21 | R26, R27 | Reports & Historical Analytics |
| R22 | R28, R32, R47, R48, R82 | Multi-Tenant Isolation & Independence |
| R23 | R29, R35, R55, R56, R57 | Client Account, Provisioning & Establishments |
| R24 | R30, R33, R34 | Authentication, Roles & Permissions |
| R25 | R31 | SuperAdmin |
| R26 | R46 | Subscription Management |
| R27 | R52 | Configuration-Driven Behavior |
| R28 | R37, R58, R59, R64 | Menu Storage, Scope & Product Data |
| R29 | R60, R61 | Menu Import & Validation |
| R30 | R65, R66 | Menu Management Permissions |
| R31 | R67, R68 | Menu History & Product Deactivation |
| R32 | R41, R42 | Automatic Alerting |
| R33 | R43, R44 | Evidence, Traceability & Audit |
| R34 | R18, R49, R51 | Idempotency, Event Integrity & Timestamps |
| R35 | R30, R53, R73 | Security & Credential Protection |
| R36 | R84, R87, R88 | Cloud / Edge Split & Communication |
| R37 | R89 | Internet Interruption Management |
| R38 | R54, R83, R96 | Operational Monitoring |
| R39 | R91, R94 | Backup & Recovery |

## B.3 Contenus supprimés (sans valeur ajoutée)

- Parties 10, 12 et 14 « Décisions de conception » (14 + 15 + 15 points) : doublons exacts des règles.
- Marqueur « FIN DU DOCUMENT » placé avant les Parties 11–15.
- Renvois et phrases redondantes : R57, R59, R62, R67, R82, R83, R84.

## B.4 Contradictions et ambiguïtés détectées — traitement final

| # | Constat | Traitement V3.3 |
| --- | --- | --- |
| 1 | Structure V2 incohérente (« FIN DU DOCUMENT » en Partie 10 puis Parties 11–15 ; Partie 15 en anglais ; R13 et R40 absents) | Document unifié ; R13 et R40 : numéros inutilisés dans l'original (P13) |
| 2 | Menu « propre à chaque client » (R37) vs « par établissement » (R64) | Résolu : menu par établissement, copie possible (R28.1, P9) |
| 3 | POS configuré par client (R36, R71) vs par établissement (R35) | Résolu : par client, surchargeable par établissement (R6.1) |
| 4 | Délais : « fenêtre de recherche », « délai de grâce », « délai de service », « délai de rapprochement » ; « Service Window » = horaires | Résolu : définitions uniques en R8.2 (P2) |
| 5 | Où se fait le rapprochement (Cloud R84, Edge R87, « POS reconciliation events » R88) | Résolu : Cloud (R36.1, P1) |
| 6 | `UNREGISTERED_HANDOVER` automatique (R9) vs `POS_NOT_HANDED_OVER` « peut » être créé (R10) | Résolu : créé par défaut, sans valeur ni alerte (R10, P4) |
| 7 | Estimation financière définie uniquement pour les remises non enregistrées | Résolu : annulations et remboursements valorisés au prix de la ligne (R12, R19.1, P4) |
| 8 | R15 : `LATE_POS_REGISTRATION` ou `AUTO_RESOLVED`, sans borne de temps | Résolu : jusqu'à la clôture de la journée de service (R11, P2) |
| 9 | R20 et R45 renvoient à une « règle spécifique » et une « politique de résolution » non définies | Résolu : statut `UNRESOLVED` et option de clôture (R13, P3) |
| 10 | R22 : « idéalement », « envisagée » ; pas de repli sans historique | Résolu : moyenne des prix du menu ; MAD, TTC (R19.1, P5) |
| 11 | Permissions Manager / Staff non définies ; « établissements autorisés » | Résolu : MVP à deux rôles, MANAGER par établissement (R24.2, P8) |
| 12 | SuperAdmin « un compte » (R31) vs « selon ses autorisations » | Résolu : plusieurs comptes, accès aux preuves journalisé (R25, P8) |
| 13 | Alerte « sur son dashboard » vs alertes au propriétaire : canaux non définis | Résolu : dashboard au MVP, WhatsApp en phase 2 (R32, P7) |
| 14 | « Snapshot autorisé » : autorisation non définie | Résolu : R33.1 (P11) |
| 15 | R94 sans valeurs ; R89 sans limite de file | Résolu : R39 et R37 (P12) |
| 16 | R51 : événements invalides « rejetés ou placés en état d'incertitude » sans critère | Conservé (R34.1) ; `DATA_INCOMPLETE` sans alerte (P6) |
| 17 | R29 : informations « de l'établissement » (singulier) vs plusieurs établissements | Résolu (R23.1, R23.2) |

Contrôle de cohérence (V3.3) : aucune nouvelle règle n'a été créée pour combler les lacunes ; elles sont tranchées dans les règles existantes et tracées en Partie C.

## B.5 Ajouts V3.4 — contradictions et ambiguïtés des remarques

| # | Constat | Traitement V3.4 |
| --- | --- | --- |
| 1 | « 7 catégories fixes » vs création de nouvelles catégories par le SUPER\_ADMIN | Les 7 forment un socle système ; création de catégories supplémentaires par le SUPER\_ADMIN (R2.1, R28.3, P15) |
| 2 | V3.3 : « pas de reconnaissance exacte du produit » vs modèle qui identifie coffee, espresso, tea… | Le modèle détecte des classes ; le rapprochement reste par catégorie via le mapping (R2.2, R14) |
| 3 | Contrat d'événements avec « catégorie » vs catégorie attribuée par le Backend | Le contrat porte `cv_class` ; la catégorie est attribuée par le Cloud (TD17, P14) |
| 4 | Test RTSP et aperçu depuis l'interface vs RTSP lu seulement en local et pas de streaming vers le Cloud | Test et aperçu exécutés par la Box sur commande ; aperçu = image transitoire (R16.2, TD12, P16) |
| 5 | « Zones » : emplacement (comptoir, caisse, bar, cuisine) vs zones de détection | Deux notions distinctes (R16.2) |
| 6 | Fichiers `.pt` / `.engine` vs interdiction d'importer du code arbitraire (R18.1) | `.pt` traité en environnement isolé ; `.engine` lié au matériel (R18.1, TD15, P19) |
| 7 | R30 : le MANAGER gère les « catégories » vs gestion des catégories dans l'interface SUPER\_ADMIN | Le MANAGER affecte les produits ; création et mapping réservés au SUPER\_ADMIN (R30, P15) |
| 8 | Revue manuelle vs principe « sans confirmation obligatoire » | Revue facultative, distincte du statut (R33.3, R1, P17) |
| 9 | Heartbeat absent des règles : Box ou caméra hors ligne = risque de fausses `POS_NOT_HANDED_OVER` | Pas d'anomalie tant que la Box est hors ligne ou le flux perdu (R10, R37, R38, P18) |
| 10 | « Gestion du menu (Section 2) » : section de la spécification d'interface, pas de ce document | Interprété comme l'interface de gestion du menu (R28–R31) |

## B.6 Ajouts V3.5 — contradictions, ambiguïtés et traçabilité

| # | Constat | Traitement V3.5 |
| --- | --- | --- |
| 1 | Webhooks « lorsqu'ils sont fiables » vs impossibilité de distinguer un silence de webhook d'une panne | Un webhook n'est jamais la seule garantie ; la fraîcheur `synced_through` n'avance que par interrogation réussie (R6.5, TD22, P22, P23) |
| 2 | « Une panne POS ne doit jamais créer de fausse anomalie » : déjà posé par R6.3 | R6.3 inchangée ; le Hub la met en œuvre par `synced_through` et le statut `PENDING_RECONCILIATION` (TD22, TD23) |
| 3 | Catégorie « si disponible » dans le format normalisé vs R2.1 (catégorie obligatoire pour un rapprochement certain) | Catégorie nullable ; résolue par mapping (TD24) ; sinon ligne `DATA_INCOMPLETE`, sans anomalie (R2.1) |
| 4 | « Aucun développement pour un nouveau client » vs particularités de chaque POS client | Particularités absorbées par la configuration (champs, statuts, mapping) dans les limites du connecteur ; au-delà, évolution du connecteur (TD24, TD28) |
| 5 | « Ne pas supposer les mêmes API » vs besoin d'un format commun | Capacités déclarées par connecteur ; donnée absente = marquée indisponible ; anomalies R12 non détectables si le fournisseur n'expose pas annulations ou remboursements (R6.5, TD20, P24) |
| 6 | Fournisseur sans aucun accès en lecture (webhooks seuls) : fraîcheur invérifiable | Non éligible à la création automatique d'anomalies (TD22, P23) |
| 7 | Configuration « par client et par établissement » vs risque de duplication des secrets | Une intégration par établissement, secrets propres ; copie des paramètres non secrets autorisée, jamais des identifiants (TD25) |
| 8 | Quantités POS non entières (poids, portions) vs comptage CV par unités | Conservées en `NUMERIC` ; rapprochement par unités seulement si entières, sinon `DATA_INCOMPLETE` (TD21) |
| 9 | Conservation des données brutes du POS vs vie privée (→ P11) | Conservation limitée (départ : 30 jours) ; à valider avec la vérification CNDP (TD25, P26) |
| 10 | Hub dans le Cloud vs R36.1 (intégrations POS déjà côté Cloud) | Cohérent : aucune modification de R36 ; l'Edge ne communique jamais avec un POS (R6.4) |
| 11 | Point 8 de la liste d'améliorations (API Cloud ↔ Edge) hors périmètre du Hub | Traité à part en TD30, sans modifier TD12 ni TD17 (P27) |

**Traçabilité des règles protégées** — texte inchangé, mises en œuvre par le Hub :

| Règle | Mise en œuvre |
| --- | --- |
| R5 | Format normalisé : champs et statuts de ligne (TD21) |
| R6 | Complétée par R6.4 et R6.5 ; R6.1 à R6.3 inchangées |
| R7 | Mapping et préservation des associations validées (TD24) |
| R8 | Le Matching Engine lit uniquement le format normalisé (TD21, TD25) |
| R12 | Annulations et remboursements normalisés ; limites selon capacités (TD20, TD21) |
| R34 | Idempotence, doublons, UTC (TD21, TD23) |
| R35 | Credential Vault, écriture seule, aucun secret dans les logs (TD19, TD25, TD26) |
| R36 | Hub dans le Cloud ; Edge inchangé (R6.4) |
| R37 | Indépendance Edge / POS testée (TD29) |
| R38 | Santé, fraîcheur et erreurs de l'intégration supervisées (TD23) |

---

## B.7 Ajouts V3.6 — onboarding, établissements et réseau Edge

| # | Sujet | Traitement V3.6 |
| --- | --- | --- |
| 1 | Confusion entre création administrative du client et disponibilité réelle du système | Séparation de `ACCOUNT_ACTIVE` au niveau tenant et `OPERATIONAL` au niveau établissement ; prérequis détaillés dans R23.1 et R23.3. |
| 2 | Ordre impossible de test caméra avant appairage Edge | Ordre imposé : établissement → Box → Runtime → appairage/état `ACTIVE` → caméra → test RTSP local → zones → activation (R16.2, R36.3, TD32). |
| 3 | Moment de création du MANAGER non défini | Invitation possible pendant ou après la configuration initiale ; au moins un MANAGER actif associé est requis avant l'activation opérationnelle (R23.1, R24.2). |
| 4 | Connexion POS confondue avec menu et données prêtes | Validation distincte de la connexion, des permissions, de la synchronisation, des références, catégories et qualité des données ; menu manuel/importé autorisé si le catalogue POS n'est pas exposé, sans prétendre remplacer les commandes POS nécessaires au matching (R6, R29). |
| 5 | Classes CV détectées mais non reliées aux catégories commerciales | Contrôle des mappings nécessaires avant `OPERATIONAL` ; classes non mappées traitées `DATA_INCOMPLETE`, sans fausse anomalie financière (R2.2, R14, R17.2, R23.3). |
| 6 | Risque de mélanger ressources de plusieurs établissements d'un même tenant | Portée des ressources précisée par établissement ; activation et incidents indépendants (R22.2, R23.2). |
| 7 | Parcours SuperAdmin incomplet | Ajout du Client Onboarding Wizard, états de progression, sauvegarde/reprise, erreurs, checklist et journal de validation (R23.3). |
| 8 | Réseau Edge non standardisé | Ethernet RJ45 défini comme standard, DHCP par défaut et réservation recommandée ; Wi-Fi non requis (TD14, TD31). |
| 9 | Cloud susceptible d'être interprété comme client RTSP | Connexion RTSP exclusivement locale depuis Edge Runtime ; contraintes réseau et workflow détaillés (R16.2, TD16, TD32). |

**Décisions et statut.** Les règles V3.6 ci-dessus intègrent les exigences de fonctionnement et de provisioning demandées. P14–P27 restent proposés et à valider ; aucun de ces points n'est automatiquement promu au statut de décision validée. Les règles protégées et les principes POS Integration Hub, multi-tenant, Edge local et sécurité des secrets sont conservés.

---

# PARTIE C — JOURNAL DES DÉCISIONS

| ID | Décision retenue | Règles |
| --- | --- | --- |
| P1 | Rapprochement dans le Cloud ; l'Edge détecte seulement. Panne POS ou Internet : remises en `PENDING_RECONCILIATION`, rapprochement au retour, aucune anomalie créée pendant la panne. | R6.3, R36.1, R36.2, R37 |
| P2 | Délais définis par le SuperAdmin pour chaque catégorie et établissement, avec valeurs de départ préremplies. Définitions uniques de fenêtre de recherche, délai de grâce et délai de service. Résolution tardive jusqu'à la clôture de la journée de service. | R8.2, R10, R11 |
| P3 | Horaires définis par le SuperAdmin depuis l'interface. Statut `UNRESOLVED`. | R13 |
| P4 | `POS_NOT_HANDED_OVER` créé par défaut, sans valeur ni alerte. `VOID_` / `REFUND_AFTER_HANDOVER` valorisés au prix de la ligne ; alerte au-dessus d'un seuil (départ 50 DH, réglable par le SuperAdmin). | R10, R12, R19.1 |
| P5 | Devise MAD (DH), prix TTC par défaut, repli sans historique = moyenne des prix du menu. | R19.1 |
| P6 | Seuils choisis par le SuperAdmin (départ 0,70 / 0,40). `AMBIGUOUS`, `DATA_INCOMPLETE`, `PENDING_RECONCILIATION` sans alerte manager, alerte RADA si taux anormal (départ 20 %). Cycle de vie des statuts défini. Tolérance par défaut 0. | R4, R15, R20, R34.1 |
| P7 | Alertes dans le dashboard uniquement au MVP ; WhatsApp en phase 2 ; destinataires = managers ; critères configurés par le SuperAdmin. | R32 |
| P8 | MVP à deux rôles : SUPER\_ADMIN et MANAGER. Plusieurs SuperAdmin, accès aux preuves limité au support et journalisé, MFA obligatoire. | R24.2, R25 |
| P9 | Copie de menu entre établissements autorisée ; la copie est indépendante. | R28.1 |
| P10 | Impayé : 7 jours de grâce puis lecture seule, données conservées. Limites : établissements, caméras, comptes manager. | R26 |
| P11 | Snapshots uniquement sur anomalie, 30 jours ; historiques 12 à 24 mois ; vérification CNDP avant le pilote. | R33.1, R36.2 |
| P12 | Sauvegarde quotidienne (14 à 30 jours), test de restauration mensuel, perte max. 24 h, restauration < 4 h ; file Edge 72 h. | R37, R39 |
| P13 | R13 et R40 sont absents de la V2 elle-même : numéros inutilisés, aucun contenu perdu. | — |
| P14 | **Proposé — à valider.** Mapping CV → catégorie propre à chaque client, initialisé depuis un modèle par défaut RADA ; événements `DATA_INCOMPLETE` ré-évalués à l'ajout du mapping jusqu'à la clôture de la journée de service. Le contrat d'événements porte la classe CV, pas la catégorie. | R2.2, TD17 |
| P15 | **Proposé — à valider.** Les 7 catégories = socle système ; catégories supplémentaires créées par le SUPER\_ADMIN, portée = un client, activables une fois leurs délais renseignés ; désactivation refusée tant que des produits actifs ou classes CV y sont rattachés ; le MANAGER affecte seulement les produits. | R2.1, R8.2, R28.3, R30 |
| P16 | **Proposé — à valider.** Caméra activable après test RTSP réussi et au moins une zone de détection ; aperçu = image transitoire demandée via la Box, non conservée. | R16.2, TD12 |
| P17 | **Proposé — à valider.** Revue manager distincte du statut : ne change ni statut ni montant gelé ; anomalie contestée visible, comptée et signalée « contestée » ; décision modifiable, historique conservé. | R33.3 |
| P18 | **Proposé — à valider.** Heartbeat 60 s, Box hors ligne après 3 manqués (réglable) ; Box hors ligne ou flux caméra perdu : pas de `POS_NOT_HANDED_OVER`, lignes POS en attente ; alerte opérationnelle RADA uniquement. | R10, R37, R38 |
| P19 | **Proposé — à valider.** Import par fichier : `.pt` en environnement isolé, `.engine` lié au matériel et au runtime, checksum et taille maximale configurable. | R18.1, TD15 |
| P20 | **Proposé — à valider.** Le POS Integration Hub est un module du backend FastAPI (monolithe modulaire), exécuté par le Backend et le Background Worker ; connecteurs dans le code source RADA ; jamais sur l'Edge Box. | R6.4, TD11, TD19 |
| P21 | **Proposé — à valider.** Format normalisé `rada.pos.order/v1` unique ; prix en chaînes décimales ; catégorie nullable ; le Matching Engine ne lit que ce format. | R5, R8, TD21 |
| P22 | **Proposé — à valider.** Synchronisation : webhooks plus interrogation de contrôle ; valeurs de départ : polling 60 s (service) / 5 min (hors service), recouvrement 2 min, marge de latence 60 s, rattrapage 7 jours. | R6.5, TD22 |
| P23 | **Proposé — à valider.** Fraîcheur `synced_through` : une remise n'est évaluée que si les données POS la couvrent ; un fournisseur sans accès en lecture n'est pas éligible à la création automatique d'anomalies. | R6.3, R6.5, TD22 |
| P24 | **Proposé — à valider.** Capacités déclarées par connecteur ; annulations ou remboursements non exposés : anomalies R12 non détectables pour cette intégration, limite visible, aucune fausse anomalie. | R6.5, R12, TD20 |
| P25 | **Proposé — à valider.** Fiabilité : backoff de 5 s à 1 h, circuit breaker après 5 échecs, quarantaine des données invalides, intégration `AUTH_FAILED` si le renouvellement du token échoue ; indépendance par intégration. | R22.2, R34.1, TD23 |
| P26 | **Proposé — à valider.** Administration réservée au SUPER\_ADMIN ; identifiants en écriture seule ; activation après tests et taux de mapping d'au moins 90 % ; données brutes conservées 30 jours (à valider avec la vérification CNDP). | R6.2, R35, TD24–TD26 |
| P27 | **Proposé — à valider.** Compléments API Cloud ↔ Edge : codes d'erreur, limites d'envoi (100 événements, 256 Ko), anti-rejeu, objectifs de performance. | TD12, TD17, TD30 |

## Adaptations liées à la suppression d'OWNER et STAFF du MVP

Ces points découlent de la décision P8 et sont à relire :

- Les alertes, rapports et la gestion du menu, prévus pour l'OWNER en V3.2, reviennent au MANAGER.
- La création des comptes manager revient au SuperAdmin.
- La MFA obligatoire (prévue pour SuperAdmin et OWNER) s'applique au SuperAdmin et au MANAGER.
- L'activation des snapshots (prévue pour l'OWNER) revient au manager ou au SuperAdmin.
- La configuration des critères d'alerte revient au SuperAdmin.

## Actions restantes (hors règles métier)

- Définir les seuils de montée en capacité (TD8).
- Faire vérifier avec un juriste les obligations CNDP avant le pilote (P11).
- Calibrer sur le pilote : délais, seuils de confiance, tolérance, seuil d'alerte des annulations et remboursements, seuil de taux d'événements ambigus.
- Valider les points proposés P14 à P19 ; leur statut reste « proposé — à valider ».
- Calibrer sur le pilote : intervalle et seuil de heartbeat, validité du code d'appairage, stabilité DHCP et règles réseau locales RTSP.
- Valider les points proposés P20 à P27 (POS Integration Hub, TD19–TD30) ; leur statut reste « proposé — à valider ».
- Vérifier avec l'administrateur réseau de chaque site l'accès local Box → caméra RTSP, les règles VLAN/pare-feu et l'accès HTTPS sortant de la Box avant installation.
- Obtenir, pour chaque fournisseur POS visé (Caisse Manager, Odoo, Lightspeed…), la documentation API, un accès de test et la fiche de capacités avant de développer son connecteur (TD28).
- Calibrer sur le pilote : fréquences de polling, fenêtre de recouvrement, marge de latence, seuil de mapping, limites d'envoi Edge (TD22, TD24, TD30).
Je valide définitivement l'adoption d'une **architecture hybride Python + Rust** pour le développement de RADA Coffee.

Je souhaite que cette décision soit intégrée dans la documentation technique du projet et devienne la référence obligatoire pour tous les développements futurs.

## 1. Répartition officielle des technologies

### A. Cloud Backend — Python
Technologies :
- Python
- FastAPI
- PostgreSQL
- SQLAlchemy
- Pydantic

Responsabilités :
- Authentication & Authorization
- Multi-tenant Management
- Client Management
- POS Integration Hub
- Business Rules Engine
- Model Registry
- Edge Device Management
- Event Management
- Analytics & Statistics
- Notifications & Alerts
- Super Admin API

### B. Edge AI Runtime — Rust
Technologies :
- Rust
- Tokio
- GStreamer
- ONNX Runtime (via bindings Rust)
- SQLite
- SQLx
- Serde
- Reqwest

Responsabilités :
- Camera Manager (RTSP)
- Video Processing
- Frame Sampling & Preprocessing
- CV Inference Engine
- YOLOv8n ONNX Execution
- Detection Engine
- Category Recognition
- Product Counting Engine
- Event Generation
- Local Event Storage
- Offline Queue
- Cloud Synchronization
- Model Download & Version Management
- Device Health Monitoring

Le Edge Runtime doit fonctionner de manière autonome, même en cas de coupure Internet. Il doit garantir la persistance locale des événements et leur synchronisation sans doublons après le rétablissement de la connexion.

### C. Frontend — TypeScript
Technologies :
- Next.js
- TypeScript

Responsabilités :
- Super Admin Dashboard
- Client Dashboard
- Client Configuration Interfaces
- Camera Configuration
- Category Management
- Model Management
- Device Management
- Analytics & Reports

## 2. Séparation stricte des responsabilités

Une règle fondamentale doit être respectée :

**Rust gère les opérations Computer Vision et les événements issus des caméras. Python gère les opérations Cloud, les intégrations POS et toute la logique métier commerciale.**

Le Edge Runtime produit des observations structurées à partir du modèle CV. Le Cloud compare ensuite ces observations aux transactions POS et applique les règles métier.

Ne pas dupliquer le Business Rules Engine dans Rust.

Une modification des règles métier ne doit pas nécessiter une modification du Edge Runtime.

## 3. Communication Cloud / Edge

La communication initiale sera basée sur :
- REST API
- HTTPS / TLS
- JSON
- Event IDs uniques
- Contrats d'événements versionnés
- Synchronisation idempotente

Les événements devront inclure les identifiants du client, de l'appareil, de la caméra et du modèle CV utilisé.

## 4. Règles d'architecture

- Le modèle YOLOv8n personnalisé sera exporté en ONNX.
- Le Edge Runtime Rust exécutera directement le modèle ONNX.
- Aucun environnement Python ou PyTorch ne sera requis sur les Edge Boxes en production.
- Chaque client pourra disposer de son propre modèle CV et de ses propres catégories.
- Les modèles et leurs configurations de classes devront être versionnés ensemble.
- Le système devra prendre en charge le fonctionnement offline.
- Le Cloud conservera la responsabilité de la configuration centralisée des clients et de leurs appareils.

## 5. Travail demandé

Avant de modifier le code :

1. Examiner la documentation technique existante.
2. Identifier tous les passages qui décrivent une architecture différente.
3. Mettre à jour les documents concernés pour refléter cette décision.
4. Vérifier la cohérence avec les Business Rules V3.6 et les décisions déjà validées.
5. Identifier les éventuelles contradictions ou décisions techniques encore manquantes.
6. Proposer une architecture GitHub cohérente avec cette séparation.

**Important :** ne modifie aucune règle métier existante et n'invente aucune nouvelle fonctionnalité. Ne commence pas une migration ou une réécriture du code avant d'avoir présenté les modifications documentaires et les éventuelles décisions qui nécessitent ma validation.

Cette architecture devient la référence technique officielle de RADA Coffee.
# ARCHITECTURE DECISION — RADA COFFEE EDGE SHARED INFERENCE ENGINE

## Decision ID

`ADR-EDGE-002`

## Title

Shared ONNX Inference Engine for Multi-Camera Edge Processing

## Status

**APPROVED — ARCHITECTURAL DIRECTION**

## Decision

RADA Coffee officially adopts a **Shared Inference Engine architecture** for its Edge AI Runtime.

The Edge Runtime will use independent camera acquisition and processing pipelines while sharing a single ONNX Runtime inference engine and loaded model session across the connected cameras.

The initial target configuration is two RTSP cameras per Edge Box.

## Architectural Requirements

### 1. Independent Camera Pipelines

- Each camera must have its own RTSP acquisition and GStreamer pipeline.
- Camera disconnections and pipeline failures must be isolated.
- Each camera must maintain independent frame metadata and tracking state.

### 2. Shared Inference Engine

- A single YOLOv8n ONNX model session must initially serve all configured cameras.
- The model must be loaded once and reused.
- Inference requests must be managed by a centralized scheduler.
- The initial implementation must support bounded inference concurrency, starting with one in-flight inference request.
- Additional concurrency may only be introduced following reproducible benchmark results.

### 3. Scheduling and Resource Management

- The scheduler must prevent camera starvation.
- Round-robin scheduling is the initial proposed policy.
- Frame queues must be bounded.
- Stale frames may be discarded according to an explicit sampling and freshness policy.
- Dropped frames, queue saturation and inference timeouts must be observable.
- CPU, RAM and thermal resource consumption must be monitored.
- Resource saturation must trigger controlled degradation rather than uncontrolled queue growth.

### 4. Camera-Specific Tracking

- Tracking state must remain independent for each camera.
- The shared inference engine must not own business rules or cross-camera tracking state.
- Handover event generation must preserve camera identity and temporal provenance.

### 5. ONNX Runtime Configuration

- Intra-op and inter-op thread settings must be configurable.
- Thread counts must be benchmarked against the actual Edge hardware.
- Runtime worker spinning and inference concurrency must be evaluated.
- The implementation must avoid CPU oversubscription between Tokio, GStreamer, ONNX Runtime and other processing components.

### 6. Fault Tolerance

- A camera failure must not stop the other camera's acquisition pipeline.
- The shared inference engine must expose health and failure states.
- Inference timeouts and session failures must be handled explicitly.
- Recovery must not silently lose durable events.
- Event persistence and Cloud synchronization must remain independent of the inference lifecycle.

## Benchmark and Validation Requirements

Before production approval, a reproducible benchmark must compare:

1. Single-camera baseline.
2. Two-camera shared inference with one in-flight request.
3. Shared inference with alternative ONNX thread configurations.
4. Shared inference under sustained overload and recovery conditions.

Measurements must include:

- Inference FPS per camera.
- P50 and P95 inference latency.
- CPU utilization.
- RAM consumption.
- Temperature and thermal throttling.
- Frame drops and queue saturation.
- Camera fairness.
- Detection quality against annotated test scenarios.
- Recovery behavior and event durability.

The benchmark must use the intended Edge hardware or a clearly documented equivalent.

No production performance figures may be assumed before measurement.

## Architectural Boundaries

This decision does not change the previously approved technology responsibilities:

- **Rust Edge:** camera acquisition, video processing, inference, tracking, camera-derived event generation, local persistence and Cloud synchronization.
- **Python Cloud:** authentication, tenant management, POS integrations, business rules, reconciliation, analytics and centralized configuration.
- **TypeScript Frontend:** administrative and business interfaces.

The shared inference engine must not introduce a second Business Rules Engine on the Edge.

## Constraints

- No duplicate model session per camera in the initial target architecture.
- No unbounded frame queues.
- No uncontrolled inference concurrency.
- No silent frame or event loss.
- No assumption that the target mini-PC can sustain a particular FPS before benchmarking.
- No change to approved business rules or Cloud responsibilities.

## Implementation Authorization

This decision approves the architectural direction only.

It does NOT authorize:

- Immediate code migration or rewriting.
- Changes to existing Edge implementation.
- Changes to Cloud APIs or event contracts without review.
- Production deployment without benchmark validation.

Implementation must follow the approved technical specifications and repository review process.

## Final Decision

The Shared ONNX Inference Engine is adopted as the official target architecture for RADA Coffee Edge multi-camera inference.

All future Edge architecture documents and implementation proposals must remain consistent with this decision unless a formally reviewed Architecture Decision Record supersedes it.
