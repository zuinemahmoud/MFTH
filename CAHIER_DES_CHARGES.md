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

17. Nettoyage et normalisation des métadonnées source
- Lire et inventorier les tags de chaque source avant mastering.
- Conserver dans le rapport les champs source, leurs valeurs et les décisions : conservé, remplacé ou retiré, avec justification.
- Écarter du master les tags promotionnels, commentaires hors sujet, informations logicielles inutiles et mentions de générateurs IA explicitement présentes dans les métadonnées lorsqu'elles sont inappropriées.
- Ne jamais modifier les métadonnées ni les octets des originaux.
- Ne pas supprimer aveuglément les crédits, droits ou informations de provenance significatifs.
- Les tags ne permettent pas de déterminer fiablement si l'audio a été créé par IA. Ne jamais prétendre détecter l'origine IA à partir des seules métadonnées.
- Relire et vérifier les tags du FLAC final.
Identité MFTH attendue :
ARTIST=Mahmoud Zuine ; ALBUMARTIST=MFTH Studio ; LABEL/PUBLISHER=MFTH Studio ; COPYRIGHT=MFTH Studio ; COMMENT=MUSIC FROM THE HEART | Made in Morocco ; MFTH_ID unique ; TITLE, ALBUM, TRACKNUMBER et GENRE cohérents.
- Préférer les métadonnées fiables aux suppositions tirées du nom de fichier. Signaler toute ambiguïté.

18. Analyse technique avant/après
Mesurer la source et le master avec des méthodes comparables :
- LUFS intégré, True Peak, LRA, RMS, facteur de crête.
- Corrélation et largeur stéréo.
- Clipping et échantillons dépassant les seuils.
- Équilibre spectral et répartition fréquentielle.
- Distorsion uniquement si une méthode fiable est disponible.
- Codec, fréquence, profondeur, canaux et durée.
Toute mesure absente doit être indiquée « non mesuré ». Toute estimation doit être identifiée comme telle. Ne jamais inventer de résultat.

19. Évaluation de la qualité
Produire deux évaluations distinctes : qualité technique de la source et conformité technique du master.
Échelle : Débutant, Intermédiaire, Medium, Professionnel, Ultra.
- Définir chaque niveau par des critères mesurables.
- Séparer conformité technique, qualité du signal et appréciation artistique.
- Ne jamais attribuer un niveau sur la seule base des LUFS.
- Fournir un diagnostic par morceau : points forts, défauts, risques et améliorations possibles.
- Expliquer ce qui a changé, été préservé ou dégradé. Un gain de volume seul n'est pas une amélioration.

20. Traçabilité et rapports
Enregistrer les rapports complets dans :
/storage/emulated/0/MFTH/SORTIE/REPORTS
Tracer les informations réellement disponibles :
- Mesures et métadonnées de la source.
- Tags conservés, remplacés ou retirés et raisons.
- Chaîne DSP et paramètres réellement utilisés.
- Mesures avant/après.
- Chaque correction de gain, mesure et décision.
- Insertion et vérification du watermark.
- Tags écrits puis relus.
- Pochette sélectionnée, règle de correspondance et intégration vérifiée.
- Propriétés et intégrité du FLAC.
- Empreinte Chromaprint, durée, longueur et emplacement.
- Diagnostic, évaluations, erreurs et statut final.
Le terminal reste clair et concis ; le rapport conserve les détails. Aucune progression ni vérification fictive.

21. Mode COMPARAISON de masters
Ajouter un mode autonome, par exemple --compare FILE_A FILE_B.
- Comparaison strictement en lecture seule : ne modifier, déplacer, renommer ou supprimer aucun fichier.
- Ne lancer aucun mastering, ne créer aucun MFTH_ID et ne toucher ni aux masters ni aux registres SUCCESS/FAILED.
- Mesurer les deux fichiers avec les mêmes méthodes et comparer les critères disponibles.
- Expliquer les différences, avantages, défauts et limites.
- Conclure sur la conformité technique, sans prétendre décider de la préférence artistique.
- Signaler les formats ou durées incompatibles.
- Rapport de comparaison séparé dans REPORTS, sans modification des masters.

22. Stabilité et architecture
- Conserver la chaîne DSP actuelle tant qu'une modification sonore n'a pas été explicitement approuvée.
- Séparer analyse, métadonnées, DSP, watermark, contrôle qualité, empreintes, rapports et interface CLI.
- L'interface et les diagnostics ne doivent jamais modifier le son.
- Préserver les fonctions existantes et effectuer des tests de non-régression.
- Faire évoluer MFTH_AUDIO_ENGINE.py : pas de nouvelles branches V11/V12.
- Ne jamais écraser les originaux ni les anciens masters.
- Détecter les sources déjà traitées avant toute nouvelle exécution et prévenir les doublons.
- Ne jamais réutiliser un identifiant MFTH.
- Aucun SUCCESS avant la vérification de tous les contrôles obligatoires.

23. Règle permanente de documentation et synchronisation
GitHub est la source de vérité :
Dépôt zuinemahmoud/MFTH ; branche main ; fichier CAHIER_DES_CHARGES.md.
- Ajouter régulièrement toute décision, exigence, correction, contrainte ou fonctionnalité validée dans les conversations MFTH, sans attendre que l'utilisateur le redemande.
- Ne supprimer ni déformer les exigences précédentes.
- Publier sur GitHub puis synchroniser la même version sur le téléphone dans le même cycle de travail.
- Vérifier le contenu distant et son SHA, puis vérifier l'identité des copies locales par SHA-256.
- Si l'accès direct au téléphone est impossible, fournir une commande Termux unique et claire. Ne jamais prétendre que la synchronisation est faite sans vérification.
- Mettre à jour le cahier des charges au fil des décisions, pas seulement en fin de session.

---
