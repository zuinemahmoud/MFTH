MFTH AUDIO ENGINE

Cahier des charges officiel

Projet : Music From The Heart
Fondateur et artiste : Mahmoud Zuine
Studio : MFTH Studio
Origine : Made in Morocco

---

1. Objectif du projet

Développer un système local et automatisé permettant de traiter, masteriser, identifier et organiser la collection musicale MFTH.

Le système doit être fiable, rapide, simple à utiliser et préserver l'intégrité des fichiers originaux.

2. Mastering audio

Chaque morceau traité doit produire un seul fichier final :

- Format : FLAC.
- Résolution : 24-bit.
- Fréquence : 48 kHz.
- Audio stéréo.
- Qualité de mastering élevée.
- Contrôle du niveau sonore et des crêtes.
- Vérification de l'intégrité du fichier final.

Aucun MP3 ni FLAC supplémentaire ne doit être généré automatiquement.

3. Protection des originaux

- Ne jamais supprimer les fichiers originaux.
- Ne jamais remplacer un original par un master.
- Conserver les sources en sécurité.
- Éviter les doublons inutiles.
- Ne jamais annoncer un traitement réussi sans vérification.

4. Identité MFTH

Chaque morceau doit recevoir les informations d'identification appropriées :

- Nom de l'artiste : Mahmoud Zuine.
- Label / Studio : MFTH Studio.
- Identité : Music From The Heart.
- Origine : Made in Morocco.
- Identifiant unique MFTH.

Format d'identifiant : "MFTH-0001", "MFTH-0002", etc.

Un identifiant déjà attribué ne doit jamais être réutilisé.

5. Watermark

Le système doit :

- Intégrer le watermark audio MFTH.
- Vérifier sa présence après traitement.
- Comparer le contenu extrait avec le contenu attendu.
- Refuser de déclarer la vérification réussie en cas d'erreur.

Les clés privées doivent rester protégées.

6. Empreintes audio et AcoustID

Le système doit :

- Générer une empreinte audio avec Chromaprint.
- Utiliser "fpcalc" lorsque disponible.
- Préparer les données nécessaires à AcoustID.
- Conserver les résultats localement.
- Éviter les soumissions en double.
- Distinguer une empreinte calculée d'une identification confirmée en ligne.

7. Gestion automatique des pochettes

Dossier central :

"/storage/emulated/0/MFTH/COVERS"

Fonctionnement attendu :

1. Rechercher une pochette correspondant au morceau ou à l'album.
2. Associer automatiquement la bonne image.
3. Intégrer la pochette dans les métadonnées du FLAC.
4. Si aucune pochette correspondante n'existe, utiliser le logo original MFTH comme solution de secours.
5. Ne jamais modifier les images originales.

8. Organisation des résultats

Les résultats doivent être visibles dans le dossier Android :

"/storage/emulated/0/MFTH"

Prévoir une organisation claire pour :

- Masters FLAC.
- Identifiants MFTH.
- Empreintes audio.
- Registres.
- Pochettes.
- Journaux de traitement.

Les rapports doivent rester discrets et utiles.

9. Sécurité et fiabilité

- Protéger les clés et identifiants privés.
- Ne jamais publier les secrets sur GitHub.
- Éviter les écritures partielles.
- Vérifier les fichiers avant de les enregistrer comme réussis.
- En cas d'échec, conserver un état d'erreur explicite.
- Ne jamais créer de faux statut SUCCESS.

10. Progression et utilisation

L'utilisateur doit pouvoir suivre le traitement en direct.

Le programme doit être simple, rapide et automatisé, sans interventions inutiles.

11. Priorité de développement

Ordre des priorités :

1. Protection des fichiers originaux.
2. Fiabilité du mastering.
3. Vérification du watermark.
4. Gestion des identifiants MFTH.
5. Empreintes et AcoustID.
6. Métadonnées et pochettes.
7. Registres et automatisation complète.

---

MFTH Studio — Made in Morocco

MUSIC FROM THE HEART

12. Rapports de traitement

Les rapports doivent indiquer :
- L'état réel du traitement.
- Le morceau en cours de traitement.
- L'état des vérifications audio.
- L'état des métadonnées et des pochettes.
- Les erreurs rencontrées et les consignes de récupération.

Les rapports doivent être enregistrés dans la zone visible des résultats et registres MFTH.

La sortie du terminal doit rester lisible. Éviter les rapports inutiles ou les duplications.

13. Fiabilité et accessibilité

- Implémentation légère, adaptée à Android et Termux.
- Aucune connexion réseau obligatoire pour le mastering local.
- Compatibilité avec les terminaux avec ou sans couleurs.
- Gestion sûre du redimensionnement du terminal, des interruptions et des erreurs.
- Aucune animation ne doit perturber les journaux ou corrompre les sorties.
- Les demandes interactives doivent présenter des valeurs par défaut claires.
- Prévoir un mode non interactif pour l'automatisation future.
- Ne jamais annoncer une réussite sans vérification de l'opération concernée.

14. Intégration de l'interface CLI

L'interface CLI doit afficher les états réels du moteur audio et des modules de contrôle qualité.

Elle doit expliquer clairement :
- Ce que MFTH Studio est en train de faire.
- Quel morceau est en cours de traitement.
- La signification de chaque étape.
- Si une opération a réellement réussi.
- Où se trouvent les résultats.

L'interface ne doit pas modifier le comportement du traitement audio ni la qualité du mastering.

Le code de l'interface doit être modulaire et séparé de la logique DSP et du mastering.

Tester l'interface indépendamment et effectuer des tests de non-régression sur le moteur stable existant.

15. Mesures et comparaison audio CLI
- Afficher les mesures réelles de la source et du master.
- Comparer codec, fréquence, profondeur, canaux et durée.
- Afficher LUFS intégré, True Peak et LRA mesurés sur le FLAC final.
- Toute correction automatique doit être suivie d'une nouvelle mesure.
- Le contrôle final porte sur le fichier réellement produit.

16. Interface et bilan
- Noms de fichiers en orange.
- Cadres, séparateurs, étapes expliquées et valeurs mesurées.
- Bilan total : validés, échecs et fichiers concernés.
- Code de sortie non nul en cas d'échec.
- Respect de NO_COLOR et --no-color.
- L'interface ne doit pas modifier le DSP.
