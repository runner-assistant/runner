# Runner — Politique de confidentialité

*Dernière mise à jour : 29 novembre 2026*

Runner est un logiciel libre qui s'exécute **uniquement sur ton ordinateur** (Windows). Il n'a ni serveur, ni compte utilisateur, ni statistiques d'utilisation. Son auteur ne reçoit aucune de tes données.

## Données

| Donnée | Où elle va |
|---|---|
| Phrase d'accueil (heure, météo, cours, mails) | Service de synthèse vocale Microsoft (Edge TTS), pour être convertie en voix |
| Ville choisie | Open-Meteo, pour la météo |
| Lien de ton emploi du temps | Le serveur de ton établissement, pour le télécharger (un fichier `.ics` sur le PC reste sur ton ordinateur) |
| Commandes des LED Govee | Uniquement les LED, sur ton réseau local |
| Boîtes mail en IMAP (dont Gmail avec un mot de passe d'application) | Uniquement leur propre serveur ; le mot de passe est gardé par Windows. Runner y lit seulement le nombre de non lus, et l'expéditeur et l'objet des plus récents, sans rien modifier ni marquer comme lu |
| Réglages (`config.json`) et journal (`runner.log`) | Restent sur ton ordinateur |

**Tout effacer :** la désinstallation (`desinstaller.bat`, ou page Système de la fenêtre) supprime réglages, journal, mots de passe, et tous les fichiers de Runner.

## Contact

Pour toute question : runner.assistant@gmail.com.
