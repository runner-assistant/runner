# Runner — documentation

Tous les réglages de la fenêtre `runner_reglages.py`, page par page. Entre parenthèses : la clé correspondante dans `config.json`. Dans la fenêtre, cette documentation est aussi la page **Aide**, et le lien « Aide » de chaque section y mène directement.

**Sommaire :** [Déroulement](#déroulement) · [La fenêtre](#la-fenêtre) · [Apps](#apps) · [LED](#led) · [Voix](#voix) · [Infos](#infos--météo-emploi-du-temps-et-mails) · [Musique](#musique) · [Détection](#détection) · [Système](#système) · [Journal](#journal) · [Fichiers](#fichiers-et-données)

---

## Déroulement

1. **Écoute.** Runner écoute le micro et prépare à l'avance sa phrase (refaite chaque minute). Il active le point d'accès Wi-Fi si c'est demandé.
2. **Déclenchement :** un double clap, ou le raccourci clavier (Ctrl + Alt + R par défaut).
3. **Préparation, quelques secondes au plus** (« Attente max ») : la phrase et l'adresse des LED. Si la phrase n'est pas prête, c'est la phrase de secours qui est dite. Si les LED ne répondent pas, le reste part sans elles, et elles suivent dès qu'elles répondent.
4. **Top départ :** musique, LED et apps en même temps. Les webmails s'ouvrent dans le navigateur si c'est demandé (un onglet déjà ouvert n'est pas ajouté une deuxième fois).
5. **Voix :** après « Délai après la musique ». La musique baisse pendant qu'elle parle.
6. **Placement** des fenêtres, puis **récap** à l'écran (cours du jour, mails) s'il est activé.
7. **Fin :** Runner reste actif, sans fenêtre, jusqu'à la fin de la musique, puis n'attend plus que le raccourci clavier (voir « Après un lancement »).

**Arrêter la musique :** touche Lecture/Pause ou Stop du clavier, **Ctrl + Alt + M**, le bouton **Stop** de la fenêtre, ou `python runner.py --stop`. Les LED restent allumées.

**Sans déclenchement :** au bout de « Arrêt de l'écoute sans clap » (10 min), le micro est fermé. Le raccourci clavier, lui, reste actif.

**Après un lancement :** le micro n'est plus écouté, mais le raccourci clavier reste actif toute la session pour relancer Runner (sans rien consommer en attendant). À la sortie de veille, un nouveau Runner reprend l'écoute des claps et prend le relais. Si le micro ne renvoie plus aucun son pendant 10 s (débranché), l'écoute s'arrête avec une alerte dans le journal.

---

## La fenêtre

| Élément | Rôle |
|---|---|
| **Enregistrer** (ou **Ctrl + S**) | Écrit les réglages dans `config.json`. Applique aussi le lancement au démarrage, la sortie de veille et les mots de passe mail, et démarre Runner en arrière-plan s'il doit tourner et ne tourne pas encore. |
| **Tester tout** | Lance Runner comme à l'allumage du PC (écoute, double clap, tout le reste), avec **les réglages affichés, même non enregistrés**. Il tourne sans fenêtre : son déroulement s'affiche dans la page Journal. |
| **Boutons ▶ des pages** | Testent une seule partie : apps, LED, rythme, voix, musique, emploi du temps, mails… |
| **Stop** | N'apparaît que pendant un test ou une musique lancée par Runner. Coupe tout. Il n'éteint les LED que si le test les utilisait. |
| **Ligne d'état** | En bas à gauche : ce qui est en cours et le résultat. |
| **Aide** | Cette documentation, avec une recherche. Le lien « Aide › » à côté du titre de chaque section y mène directement. |
| **Version** | En bas du menu de gauche (nouveautés dans `CHANGELOG.md`). |

En fermant la fenêtre avec des réglages non enregistrés, Runner propose de les enregistrer (Oui), de les abandonner (Non) ou de rester (Annuler).

Les réglages sans effet dans le mode choisi sont **grisés** (par exemple le motif des LED en mode rythme).

---

## Apps

Une ligne par app : **App** (liste des apps trouvées sur le PC, ou « Autre… » pour n'importe quel `.exe`), **Arguments / onglets**, **Écran** (`principal` ou `secondaire`), **Position** (menu façon Windows 11 : les emplacements déjà pris sont grisés).

- **Navigateurs :** la case « onglets » ouvre une liste d'adresses, une par ligne (`https://` est ajouté tout seul). Elles s'ouvrent dans une seule nouvelle fenêtre.
- **App déjà ouverte :** elle n'est pas relancée, sa fenêtre est replacée.
- **Navigateur déjà ouvert :** pas de nouvelle fenêtre ; seuls les onglets absents sont ajoutés (reconnus à leur titre).
- **Positions** (`zone`) : `plein`, `gauche_moitie`, `droite_moitie`, `gauche_2tiers`, `droite_1tiers`, `gauche_1tiers`, `droite_2tiers`, `centre_1tiers`.
- Dans `config.json`, `exe` accepte les variables Windows (`%LOCALAPPDATA%`), les jokers (`*`) et plusieurs chemins séparés par `|` : le premier trouvé est utilisé.

---

## LED

LED Govee pilotées en réseau local : active **« LAN Control »** dans l'app Govee Home, et mets les LED et le PC sur le même réseau (le point d'accès du PC, page Système, convient).

| Réglage | Rôle |
|---|---|
| **Allumer les LED** (`leds.active`) | Active la partie LED. |
| **Motif de démarrage** (`leds.motif`) | `fixe`, `arc-en-ciel`, `pulsation`, `clignotement` ou `fondu`. |
| **Couleur finale** (`leds.couleur`) | Couleur de fin, et couleur des flashs en mode rythme monochrome. |
| **Luminosité** (`leds.luminosite`) | 1 à 100 % ; maximum des flashs en mode rythme. |
| **Durée du motif** (`leds.duree`) | 0 à 10 s ; 0 = couleur finale tout de suite. |
| **Adresse IP** (`leds.ip`) | « Rechercher » la trouve. Runner la met à jour tout seul si elle change. |

**Fiabilité.** L'état final est vérifié auprès des LED (jusqu'à 3 essais). Juste après l'allumage du PC, Runner réessaie de les joindre pendant 60 s. Si elles s'allument mais que le journal indique « sans réponse », c'est le pare-feu qui bloque leurs réponses : autorise Python sur les réseaux privés.

### Mode rythme

| Réglage | Rôle |
|---|---|
| **Suivre le rythme de la musique** (`leds.rythme.actif`) | Remplace le motif : les LED s'allument sur le premier coup de la musique, puis clignotent sur ses coups. |
| **Couleurs** (`leds.rythme.mode`) | `mono` (couleur finale) ou `couleurs` (la teinte change au fil des coups). |
| **Sensibilité** (`leds.rythme.sensibilite`) | Plus haut = plus de coups suivis. |
| **Avance des LED** (`leds.rythme.avance_ms`) | Compense le retard des LED. À augmenter si elles réagissent après le son. |
| **Éteindre les LED pendant les silences** (`leds.rythme.eteindre_silences`) | Sinon, luminosité minimum. Éteindre ne les abîme pas. |

**En bref.** Le morceau est analysé une seule fois, en quelques secondes (« préchargement »), et le résultat est gardé dans `cache_rythme`. Une pastille à côté de la musique indique l'état : « ● préchargé », « ◌ en cours » ou « ○ à faire ». Le préchargement se fait tout seul, et un lancement attend qu'il soit terminé. Pendant la musique, Runner suit un programme prêt d'avance, calé sur ce qu'on entend, avec au plus 6 commandes par seconde :
- **un flash au maximum sur chaque coup marqué, puis une retombée au minimum** ;
- **les séries rapides** (moins de 0,33 s entre deux coups) sont rendues fort / faible / fort ;
- **les silences et les arrêts du riff** éteignent les LED, qui se rallument juste avant le coup suivant.

L'intensité passe par la luminosité : les Govee ignorent une couleur « assombrie ».

---

## Voix

| Réglage | Rôle |
|---|---|
| **Runner parle au démarrage** (`voix.active`) | Active la voix. |
| **Voix** (`voix.voix`) | Voix neuronales Microsoft. ▶ fait écouter la phrase actuelle. |
| **Phrase principale** (`voix.parties`) | 6 parties, dites dans l'ordre. Chacune peut être cochée ou non, et son texte modifié. |
| **Phrase de secours** (`voix.secours`) | Dite si la phrase principale n'est pas prête à temps. |
| **Délai après la musique** (`voix.delai`) | Temps entre le début de la musique et la voix. |

La voix neuronale a besoin d'Internet. Sans Internet, la phrase de secours est dite par la voix intégrée de Windows. La ville de la météo se règle dans la page Infos.

### Phrase principale

| Partie | Texte par défaut | Variables |
|---|---|---|
| Accueil | `Bonjour.` | — |
| Heure | `Il est {heure}.` | `{heure}` (« 14 heures 5 », « midi ») |
| Météo | `Il fait {temperature} degrés à {ville}, avec {ciel}.` | `{temperature}`, `{ciel}`, `{ville}` |
| Cours | `Votre prochain cours, {cours}, commence à {heure_cours}{salle}.` | `{cours}`, `{heure_cours}`, `{salle}` (« , en Amphi B ») |
| Mails | `Vous avez {nb_mails} nouveaux mails, dont le dernier de {expediteur}.` | `{nb_mails}` (« 3 », « plus de 50 »), `{expediteur}`, `{objet}` (du dernier nouveau mail) |
| Fin | `Votre espace de travail est prêt.` | — |

**La partie Cours a trois phrases**, réglables avec le bouton « Autres cas… » : celle de la ligne quand un cours est encore à venir aujourd'hui, une quand il n'y a **pas cours** de la journée (`Vous n'avez pas cours aujourd'hui.`) et une quand les cours sont **finis** (`Vous n'avez plus cours aujourd'hui.`). Une phrase vide : rien n'est dit.

**La partie Mails a trois phrases**, réglables avec le bouton « Autres cas… » : une quand il y a **plusieurs** nouveaux mails (celle de la ligne), une pour **un seul** (`Vous avez un nouveau mail, de {expediteur}.`) et une pour **aucun** (`Aucun nouveau mail.` ; vide = rien n'est dit).

**Une partie est sautée** si elle est décochée ou vide, ou si son information manque : pas de météo, emploi du temps illisible, mails non configurés. L'aperçu sous les parties montre la phrase complète (avec des exemples si besoin).

---

## Infos : météo, emploi du temps et mails

### Météo

| Réglage | Rôle |
|---|---|
| **Ville** (`voix.ville`) | Ville de la partie « Météo » de la phrase (page Voix). Ses coordonnées sont cherchées pendant que tu tapes : à côté du champ, **✓** suivi du lieu retenu (utile pour les homonymes), **ville introuvable**, ou **pas de connexion** (Runner la cherchera lui-même au lancement, avec un nouvel essai toutes les 2 min). Vide : pas de météo. |

La météo vient d'Open-Meteo (gratuit, sans compte) et demande Internet. Elle est gardée 15 min.

### Emploi du temps

| Réglage | Rôle |
|---|---|
| **Annoncer le prochain cours** (`infos.agenda.actif`) | Active la partie « Cours » de la phrase et du récap. |
| **Calendrier (.ics)** (`infos.agenda.lien`) | Lien d'export de ton emploi du temps (`https://` ou `webcal://`), conseillé car il reste à jour tout seul ; ou un fichier `.ics` téléchargé (bouton **Choisir un fichier…**), à remplacer quand l'emploi du temps change. Le fichier peut être n'importe où sur le PC. |

**Trouver le lien dans ADE :** ouvre ton emploi du temps, clique sur le bouton d'export (icône calendrier, « Export agenda » ou « Exporter »), choisis une période assez longue (le semestre), puis copie le lien proposé.

Un calendrier en ligne est relu au plus toutes les 30 min ; sans connexion, la dernière version téléchargée sert. Un fichier sur le PC est relu à chaque fois.

### Mails

| Réglage | Rôle |
|---|---|
| **Annoncer les nouveaux mails** (`infos.mails.actif`) | Active la partie « Mails » de la phrase et du récap. |
| **Comptes** (`infos.mails.comptes`) | Une ligne par boîte : nom, adresse, serveur IMAP, mot de passe et adresse du webmail. **Mot de passe :** tape-le puis **Entrée** (ou **Connecter**) : Runner essaie la connexion tout de suite et affiche le résultat sous la ligne et en bas de la fenêtre : « ✓ connecté · 3 nouveaux », ou ce qui ne va pas (case vide, adresse sans @, serveur introuvable ou qui ne répond pas, adresse ou mot de passe refusé…). Seul un mot de passe qui marche est gardé ; la case laisse alors la place à un bouton « Déconnecter », qui l'efface. Deux comptes ne peuvent pas avoir la même adresse (ils partageraient le même mot de passe) : c'est signalé au bout de la ligne, et l'enregistrement est refusé tant que le doublon reste. **« + Gmail »** remplit le serveur et le webmail de Gmail (voir plus bas pour le mot de passe) ; **« + Autre boîte mail »** pour toute autre messagerie. |
| **Ouvrir les webmails dans le navigateur au lancement** (`infos.ouvrir_webmail`) | Ajoute l'onglet de chaque webmail dans le premier navigateur de la page Apps. |
| **Afficher le récap à l'écran au lancement** (`infos.recap`) | Petite fenêtre en haut à droite : cours restants de la journée, et pour chaque boîte le nombre de nouveaux mails (et, en petit, le total des non lus), les 5 derniers nouveaux (expéditeur et objet), et un bouton pour ouvrir le webmail. |

- **Nouveaux mails :** les mails non lus de la boîte de réception arrivés **depuis le dernier lancement de Runner** (au plus 7 jours ; les dernières 24 h au tout premier lancement). Le total des non lus, souvent des milliers, n'est pas annoncé. Au-delà de 50, Runner dit « plus de 50 nouveaux mails ».
- **Lecture seule :** rien n'est marqué comme lu. Les boîtes sont relues au plus toutes les 5 min.
- **Sécurité :** les mots de passe sont gardés par Windows, dans le Gestionnaire d'identification (chiffrés, liés à ta session Windows). Ils ne sont **jamais** écrits dans `config.json`. Ils apparaissent dans *Panneau de configuration › Gestionnaire d'identification › Informations d'identification Windows* sous le nom `Runner:…`. Supprimer un compte avec ✕ efface aussi son mot de passe.

#### Gmail : mot de passe d'application

Google n'accepte pas le mot de passe de ton compte dans une autre app : il faut un **mot de passe d'application**, une clé de 16 lettres réservée à Runner.
1. Active la **validation en deux étapes** de ton compte Google, si ce n'est pas déjà fait (*Compte Google › Sécurité*).
2. Dans Runner : page Infos › **+ Gmail**, puis tape ton adresse Gmail.
3. Clique sur **Créer ›** à côté de la case du mot de passe : la page Google des mots de passe d'application s'ouvre. Donne-lui un nom (« Runner ») et copie la clé affichée.
4. Colle-la dans la case (les espaces sont retirés tout seuls), puis appuie sur **Entrée** : « ✓ connecté » s'affiche au bout de la ligne.

Tu peux supprimer ce mot de passe d'application à tout moment depuis la même page Google : Runner ne pourra plus lire la boîte. Les adresses Gmail fournies par une **école ou une entreprise** (Google Workspace) refusent les mots de passe d'application : pour elles, garde seulement l'ouverture du webmail.

#### Autres boîtes (école, Outlook, fournisseur d'accès…) : IMAP

Il faut l'adresse du **serveur IMAP** de la messagerie. Elle est indiquée dans l'aide de ta messagerie, à la rubrique « configurer un client mail », « Thunderbird » ou « IMAP ». Tape le mot de passe puis Entrée : il est gardé dans Windows dès que la connexion marche, et la case est remplacée par le bouton « Déconnecter ». (Un mot de passe tapé sans Entrée est essayé au clic sur « Enregistrer ».) Certaines écoles bloquent IMAP (souvent avec Microsoft 365) : dans ce cas, garde seulement l'ouverture du webmail.

---

## Musique

| Réglage | Rôle |
|---|---|
| **Musique** (`musique.fichier`) | Fichiers du dossier du projet et de `musiques`, ou « Parcourir… ». Formats : mp3, wav, wma, m4a. Si le fichier a été supprimé ou déplacé hors de ces dossiers, « ⚠ Fichier introuvable » s'affiche à côté. |
| **Volume** (`musique.volume_pct`) | Volume de la musique. |
| **Pendant la voix** (`musique.pendant_voix_pct`) | Volume pendant que Runner parle (100 % = pas de baisse). |
| **Sortie audio** (`sortie_audio`) | « Auto » = la sortie Windows du moment. |
| **Jouer la musique jusqu'à la fin** (`musique.jusqu_a_la_fin`) | Sinon, arrêt après la durée choisie. |
| **Sinon, arrêter après** (`musique.duree_max_s`) | 10 à 600 s. |
| **Fondu de fin** (`musique.fondu_fin_s`) | Baisse progressive avant l'arrêt (0 = coupure nette). |

---

## Détection

| Réglage | Rôle |
|---|---|
| **Micro** (`micro`) | Micro utilisé (« par défaut » = celui de Windows). |
| **Brillance min** (`detection.brillance_min`) | Part du son dans les aigus : un clap est brillant, la voix non. |
| **Attaque min** (`detection.attaque_min`) | Montée brutale du son par rapport aux 50 ms d'avant. |
| **Décroissance max** (`detection.decroissance_max`) | Son restant 60 à 110 ms après le pic : un clap retombe très vite. |
| **Au-dessus du bruit de fond** (`detection.fond_min`) | Combien de fois le pic dépasse le bruit ambiant. |
| **Volume minimum** (`detection.seuil_min`) | Volume minimal d'un clap. |
| **Écart max entre 2 claps** (`detection.ecart_max`) | Temps maximal entre les deux claps (minimum fixé à 0,12 s). |

### Calibrer et tester

**Calibrer automatiquement (recommandé).** Une fenêtre guide en deux étapes : tu fais 5 doubles claps (le vrai geste qui lance Runner : le second clap d'un double sonne souvent différemment), puis tu parles normalement pendant 8 s. Runner part des **valeurs par défaut** et ne les change que si c'est nécessaire, en gardant toujours une large marge : un réglage que tes claps ne passent pas est assoupli (moitié du clap le moins marqué) ; si des sons de ta voix passent, il resserre un réglage à la fois, celui qui écarte le plus ta voix, sans jamais s'approcher à moins de la moitié de tes claps. Les claps du calibrage, tapés au même endroit, se ressemblent plus que les vrais : cette marge évite de rater un clap tapé plus loin ou de biais. Le bilan indique combien de doubles claps sont reconnus sur 5 (et de claps sur 10 : un clap oublié ou trop faible compte comme raté) et combien de sons de ta voix seraient pris pour un clap. « Appliquer » remplit les réglages : pense ensuite à enregistrer. Pendant le calibrage, le Runner en arrière-plan est en pause.

**Valeurs par défaut** remet les six réglages d'origine. **Mode réglage** ouvre une fenêtre de test : chaque son fort entendu s'affiche avec ses mesures, en vert ce qui passe et en rouge ce qui fait refuser le son, et les doubles claps sont signalés. **Rien n'est lancé.** Les curseurs de la page s'appliquent en direct pendant le test : pratique pour voir l'effet d'un réglage. Le Runner en arrière-plan est en pause pendant ce temps. Le calibrage et le mode réglage utilisent tous deux le micro : un seul des deux peut être ouvert à la fois.

Si le micro n'entend pas les claps, désactive la **réduction de bruit** de son pilote : elle les efface souvent.

---

## Système

| Réglage | Rôle |
|---|---|
| **Lancer Runner à l'ouverture de session Windows** (`systeme.demarrage_session`) | Raccourci dans le dossier Démarrage de Windows. |
| **Lancer Runner à la sortie de veille** (`systeme.reveil`) | Tâche planifiée `Runner\Reveil`. |
| **Activer le point d'accès Wi-Fi du PC au lancement de Runner** (`systeme.point_acces`) | Partage la connexion du PC pour les LED. Rien n'est touché s'il est déjà actif. |
| **Attente max avant lancement** (`systeme.attente_max`) | Temps maximal d'attente de la voix et des LED. |
| **Arrêt de l'écoute sans clap** (`systeme.ecoute_max_min`) | Fermeture du micro sans double clap (0 = jamais). |
| **Raccourci clavier** (`systeme.raccourci`) | Déclenche Runner comme un double clap : Ctrl + Alt + R, Ctrl + Alt + Espace, Ctrl + Maj + R, Win + Alt + R, Ctrl + Alt + F12, ou aucun. Il reste actif après la fermeture du micro et après un lancement (pour relancer Runner), sans rien consommer. Il ne marche que si Runner tourne : coche « Lancer Runner à l'ouverture de session » (Runner démarre alors aussi tout de suite, à l'enregistrement). Pendant un test (« Tester tout », calibrage, mode réglage), le Runner en arrière-plan prête son raccourci au test, puis le reprend. |

**Conseil :** dans *Paramètres › Point d'accès sans fil mobile*, désactive l'économie d'énergie, sinon Windows coupe le point d'accès quand rien n'y est connecté.

Les raccourcis (Bureau et démarrage) sont vérifiés et réparés à chaque démarrage. Ils passent par `pyw.exe`, qui suit les mises à jour de Python.

### Désinstaller

Bouton **Désinstaller Runner…** (section Désinstallation), ou double-clic sur `desinstaller.bat` dans le dossier de Runner. Rien n'est supprimé avant ta confirmation. Sont retirés :
- Runner s'il tourne ;
- tous les mots de passe `Runner:…` du Gestionnaire d'identification ;
- la tâche planifiée `Runner\Reveil` (et son dossier « Runner » dans le Planificateur de tâches), les raccourcis du Bureau et du Démarrage ;
- les fichiers temporaires `runner_*` ;
- les fichiers de Runner (réglages, journal, analyses des musiques…) puis son dossier ;
- sur demande : tes musiques (dossier `musiques`, gardé par défaut), les bibliothèques Python et Python lui-même, **seulement s'ils ont été installés par `installer.bat`** (noté dans `installation.json`) : un Python que tu avais déjà n'est jamais touché.

Seuls les fichiers de Runner sont supprimés : si le dossier contient autre chose, ces fichiers sont laissés en place et listés. Pour Gmail en mot de passe d'application, la page Google des mots de passe d'application s'ouvre : supprime celui de Runner (Runner ne peut pas le faire lui-même).

---

## Journal

Tout est noté dans `runner.log` : déclenchements, apps, LED, alertes (en jaune) et erreurs (en rouge). Chaque ligne indique qui écrit : `[écoute]`, `[test]`, `[réglages]`, `[récap]`… La page propose un filtre « Alertes et erreurs seulement », et les boutons « Effacer » et « Ouvrir le fichier ». Au-delà de 1 Mo, le journal est archivé dans `runner.ancien.log`.

---

## Fichiers et données

**`config.json`** est créé au premier enregistrement. Toute clé absente prend sa valeur par défaut.

- **Enregistrement sûr :** fichier temporaire puis remplacement en une seule opération ; la version précédente est gardée dans `config.json.bak`.
- **Fichier abîmé :** Runner reprend la copie de secours, ou les valeurs par défaut, et met le fichier abîmé de côté dans `config.illisible.json`.
- **Valeur invalide :** seule cette valeur est remplacée par sa valeur par défaut. C'est signalé dans le journal.
- **Contenu personnel :** ville, adresse des LED, lien de l'emploi du temps, adresses mail. **Ne le partage pas tel quel.** Les mots de passe n'y sont jamais.

**Valeurs de départ** (avant tout réglage) : micro par défaut de Windows, pas de musique, pas de ville (la météo est sautée), LED et point d'accès Wi-Fi désactivés, et une seule appli : le navigateur (Chrome s'il est installé, sinon Edge) en plein écran sur l'écran principal.

**`installation.json`** : ce que `installer.bat` a lui-même installé (Python, bibliothèques), pour que la désinstallation ne retire que cela.

**`cache_rythme\`** : analyses des musiques. Les analyses périmées sont supprimées toutes seules, et le dossier peut être supprimé sans risque.

**Dossier temporaire de Windows (`%TEMP%`)** : fichiers `runner_*` (phrase préparée, signal d'arrêt, emploi du temps et récap en cache, pause pendant un test…). Tous peuvent être supprimés sans risque.

**Commandes (dans le dossier du projet) :** `python runner.py` (écoute, avec console), `--debug` (affiche aussi l'analyse de chaque son fort), `--stop` (arrête la musique), `--wifi` (active le point d'accès), `--version` (affiche la version).
