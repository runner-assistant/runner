# Historique des versions

Le numéro de version suit la forme `majeure.mineure.correctif` : un correctif ne change que des
défauts, une version mineure ajoute des fonctions, une version majeure change le fonctionnement.
La version installée est affichée en bas du menu de la fenêtre de réglages.

## 1.1.0

**Corrections**
- Les petites fenêtres de choix (position d'une appli, onglets, couleur, autres cas des phrases) s'ouvrent devant la fenêtre de réglages, et ne l'empêchent plus de se fermer avec la croix. Un clic à côté les ferme.
- Une phrase contenant une accolade seule (« { » ou « } ») ne fait plus planter la préparation de la phrase ; seules les variables prévues (`{heure}`, `{ville}`…) sont remplacées.
- La voix de secours de Windows marche avec les apostrophes typographiques (« c’est »), qui cassaient la commande qui la fabrique.
- « Tester tout » peut utiliser le raccourci clavier même quand Runner tourne en arrière-plan : celui-ci le lui prête pendant le test.
- Les fenêtres de calibrage et de mode réglage s'ouvrent devant la fenêtre de réglages et ne la bloquent plus ; une seule des deux à la fois (elles utilisent le micro).
- Une musique supprimée ou déplacée est signalée (« ⚠ Fichier introuvable ») au lieu de remplir le journal toutes les secondes.

**Fenêtre de réglages**
- Fermer avec des réglages non enregistrés propose de les enregistrer ; **Ctrl + S** enregistre.
- Deux comptes mail avec la même adresse sont signalés, et l'enregistrement est refusé tant que le doublon reste.

**Mails**
- Mot de passe validé par **Entrée** ou **Connecter** : Runner essaie la connexion tout de suite et affiche le résultat sous la ligne et en bas de la fenêtre (« ✓ connecté · 3 nouveaux », ou ce qui ne va pas, en clair : case vide, serveur introuvable, mot de passe refusé…). Seul un mot de passe qui marche est gardé ; plus besoin d'enregistrer puis de tester.
- La connexion « Se connecter avec Google » est retirée pour l'instant (trop complexe à préparer) : Gmail passe par un mot de passe d'application. Un compte Gmail connecté par Google devient un compte Gmail en IMAP : il suffit d'y coller un mot de passe d'application.

## 1.0.0 — première version publique

**Lancement**
- Double clap ou raccourci clavier (Ctrl + Alt + R par défaut, actif toute la session).
- Écoute au démarrage de la session et à la sortie de veille ; micro fermé après 10 min sans clap.

**Au lancement**
- Musique, avec baisse du volume pendant la voix, fondu et arrêt au choix.
- LED Govee (réseau local) : motifs de démarrage, ou suivi du rythme de la musique (analyse préparée à l'avance).
- Voix : phrase en parties (accueil, heure, météo, prochain cours, nouveaux mails, fin), voix neuronales Microsoft, phrase de secours hors connexion.
- Applis ouvertes et placées sur l'écran choisi ; onglets et webmails ajoutés sans doublon.
- Récap à l'écran : cours du jour et nouveaux mails.

**Infos**
- Météo (Open-Meteo), emploi du temps (lien ou fichier .ics), mails en IMAP (Gmail avec un mot de passe d'application) ou par connexion Google en lecture seule.
- Mots de passe gardés par Windows (Gestionnaire d'identification), jamais dans un fichier.

**Fenêtre de réglages**
- Tous les réglages sans toucher au code, avec des tests partie par partie.
- Calibrage automatique de la détection (5 doubles claps et un peu de parole) et mode réglage pour voir ce que le micro entend.
- Aide intégrée (la documentation), journal, thème sombre.

**Installation**
- `installer.bat` : installe ce qui manque (Python, bibliothèques), crée le raccourci, et sert de réparation.
- `desinstaller.bat` : retire Runner sans laisser de trace.
