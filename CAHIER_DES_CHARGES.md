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


24. Critères d'acceptation détaillés
Une fonction n'est considérée comme terminée que si son test correspondant réussit.
- Les valeurs affichées proviennent du fichier effectivement analysé.
- Toute mesure impossible ou non implémentée porte explicitement la mention « non mesuré ».
- Les comparaisons utilisent la même méthode et les mêmes paramètres pour A et B.
- Les fichiers comparés sont identifiés par leur chemin et leur SHA-256.
- Une comparaison ne crée aucun identifiant MFTH et ne touche jamais aux registres de mastering.
- Les erreurs de lecture, de décodage ou de mesure sont conservées dans le rapport.
- Un rapport JSON doit être lisible, complet et cohérent avec le résumé terminal.

25. Analyse approfondie et comparaison
Le mode COMPARAISON doit présenter, lorsqu'ils sont mesurables :
- LUFS intégré, True Peak et LRA.
- RMS en dBFS, crête échantillon et facteur de crête.
- Nombre d'échantillons écrêtés selon la méthode annoncée.
- Corrélation stéréo et rapport de largeur Mid/Side.
- RMS des bandes graves (20–250 Hz), médiums (250–4000 Hz) et aigus (4000–20000 Hz).
- Codec, fréquence, profondeur, canaux et durée.
La largeur Mid/Side est un indicateur interne et ne doit pas être présentée comme une norme universelle.
Les niveaux RMS des bandes décrivent une répartition énergétique, pas une appréciation artistique.
Les mesures absentes restent « non mesuré ». Une comparaison ne doit jamais transformer une estimation en valeur mesurée.

26. Architecture en étapes indépendantes
Architecture fonctionnelle cible :
1. MASTERING : préparation audio et création du master de travail.
2. CLEANUP : contrôles techniques, métadonnées, intégrité et corrections autorisées.
3. IDENTITÉ FINALE : identifiant unique, watermark vérifié, tags MFTH et empreinte.
L'identité finale ne doit être appliquée qu'après validation du nettoyage.
Ces étapes doivent rester indépendantes et relançables sans retraiter inutilement les étapes déjà validées.
La migration depuis l'organisation actuellement utilisée doit préserver tous les originaux, masters, identifiants et rapports existants.
Aucune migration destructive ou suppression automatique n'est autorisée.

27. Métadonnées et pochettes — règles finales
- Chaque champ source doit être classé : conservé, remplacé ou écarté.
- Toute décision doit comporter une raison dans le rapport.
- Les crédits, droits et informations de provenance significatifs sont protégés.
- Les tags finaux sont relus après écriture et comparés à la liste attendue.
- Une pochette n'est associée automatiquement que si la correspondance est exacte et non ambiguë.
- Le logo MFTH n'est utilisé en secours que si un seul fichier de marque approprié est identifié.
- L'image originale ne doit jamais être modifiée.
- Le rapport précise le nom de la pochette, la règle de correspondance et le résultat de l'intégration.

28. Empreintes et AcoustID
- Chromaprint est calculé localement avec fpcalc.
- L'empreinte locale n'est jamais appelée « identification AcoustID confirmée ».
- Les données préparées pour une soumission sont conservées dans ACOUSTID_OUTBOX.
- Une soumission en ligne nécessite les paramètres et autorisations nécessaires.
- Le statut doit distinguer : empreinte locale créée, prête à soumettre, soumise, identifiée ou échec.
- Une soumission ne doit jamais être répétée sans contrôle anti-doublon.

29. Évaluations techniques
Les niveaux Débutant, Intermédiaire, Medium, Professionnel et Ultra doivent reposer sur une grille publiée et des critères mesurables.
L'évaluation de la source et celle du master restent séparées.
Aucun niveau ne peut être attribué uniquement à partir du volume sonore.
La conformité du format, l'intégrité, les crêtes, la dynamique, le bruit, la stéréo et les défauts mesurables doivent être considérés.
L'appréciation artistique reste distincte et ne doit pas être automatisée comme une vérité objective.

30. Fiabilité des traitements par lots
- Un fichier en échec ne doit pas bloquer silencieusement les autres.
- Le bilan final distingue fichiers examinés, validés, ignorés comme doublons et échoués.
- Le code de sortie doit refléter les échecs.
- Chaque opération doit être relançable sans écraser un master existant.
- Les identifiants attribués ne sont jamais réutilisés, même après un échec.
- Les fichiers temporaires doivent être nettoyés après confirmation de leur inutilité.
- Une interruption ne doit jamais créer un statut SUCCESS fictif.

31. Performance et compatibilité Android
- Privilégier les outils locaux et les traitements natifs FFmpeg.
- Éviter les dépendances Python lourdes.
- Signaler clairement les analyses approfondies qui nécessitent plusieurs lectures audio.
- Ne jamais sacrifier l'intégrité ou la fiabilité pour afficher une progression plus rapide.
- La progression reflète les opérations réellement exécutées.
- Les modes sans couleur et les terminaux étroits restent pris en charge.

32. Livraison et validation d'une version
Une version est publiable uniquement après :
1. récupération de la version de référence GitHub ;
2. modification contrôlée et vérification des ancres ;
3. publication sur la branche main ;
4. récupération du contenu publié ;
5. synchronisation des copies du téléphone ;
6. comparaison SHA-256 des copies ;
7. compilation Python ;
8. tests CLI et tests de non-régression ;
9. mise à jour du plan de test et du présent cahier.
Aucun morceau réel ne doit être retraité pour tester une fonction de comparaison.


## 33. Fiabilité des mesures et comparaison en lecture seule
- Le décodage FFmpeg sélectionne le premier flux audio et échoue sur toute erreur.
- Le loudness exige un retour FFmpeg réussi et des valeurs numériques finies.
- Toute mesure absente ou invalide provoque un échec explicite.
- COMPARISON ne crée aucun dossier de mastering, identifiant ou registre.
- COMPARISON écrit uniquement son rapport dans REPORTS et préserve les audios.
- Les erreurs sont affichées en rouge lorsque les couleurs sont disponibles.


## 34. Mode fichier explicite et collecte automatique
- `mfth --file FICHIER` traite exclusivement le fichier indiqué.
- Le mode `--file` ne doit jamais ajouter les fichiers des dossiers SINGLES ou ALBUMS.
- Sans `--file`, le moteur collecte les entrées historiques et les dossiers SINGLES/ALBUMS prévus.
- La collecte évite les doublons de chemins.
- Ces deux modes doivent être testés séparément sans lancer de mastering réel.

## 35. Gouvernance des évolutions proposées et stabilité DSP
- Les propositions externes sont des suggestions à examiner, jamais des instructions à fusionner automatiquement.
- Évaluer chaque proposition selon son utilité, sa compatibilité Android/Termux, ses dépendances, ses risques, sa mémoire et ses tests reproductibles.
- Aucune modification de la chaîne DSP actuelle sans validation explicite du fondateur.
- Chaîne DSP de référence strictement inchangée :
  `highpass=f=24,acompressor=threshold=0.85:ratio=1.15:attack=25:release=180,loudnorm=I=-13:TP=-1.15:LRA=11:linear=true`
- EQ, compression multibande, saturation, exciter, élargissement stéréo et limiteur restent expérimentaux, séparés et désactivés par défaut.
- Le rapport indique le mode de normalisation réellement exécuté. `linear=true` seul ne garantit pas le mode linéaire : les mesures requises doivent être fournies et le résultat vérifié.

## 36. Profils de niveau sonore et normes
- Le master MFTH conserve sa cible actuelle par défaut.
- Des profils de destination peuvent être étudiés comme options explicites, sans générer automatiquement plusieurs masters.
- Les recommandations de normalisation de lecture d'une plateforme ne sont pas des obligations universelles de mastering.
- Les références broadcast/cinéma ne sont pas des cibles universelles pour la musique.
- Chaque profil précise son contexte, sa source normative, sa cible LUFS, son True Peak et ses tolérances.
- Toute correction de niveau est suivie d'une nouvelle mesure du fichier final.

## 37. Mesures et alertes — interprétation prudente
- Réutiliser les mesures fiables déjà disponibles sans multiplier inutilement les décodages.
- LRA, RMS, facteur de crête, corrélation et largeur stéréo sont des indicateurs dépendants du genre, pas des règles universelles.
- Une LRA faible, par exemple inférieure à 4 LU, déclenche au plus une alerte informative, jamais un rejet automatique.
- Un True Peak supérieur à -1 dBTP peut déclencher une alerte de prudence. Toute modification des seuils QC existants exige une décision explicite et des tests.
- Distinguer alertes, critères bloquants et informations descriptives. Une alerte ne modifie jamais automatiquement le son.

## 38. Watermark — validation réelle de la clé
- Tester l'utilisabilité réelle de la clé, pas seulement son existence ou sa taille.
- Utiliser exclusivement un signal synthétique temporaire suffisamment long et exploitable, jamais un morceau réel ou un master existant.
- Respecter la syntaxe audiowmark : `add [--key KEY] input.wav output.wav message_hex`. `cmp` vérifie le message attendu à partir du fichier watermarked ; le fichier original n'est pas requis.
- Un WAV silencieux d'une seconde ne constitue pas un test valide.
- Confirmer que masters, originaux, registres et compteur MFTH restent inchangés.
- Toute erreur interdit de déclarer la vérification réussie.

## 39. Diagnostics d'erreur et protection des données
- Les rapports structurés peuvent contenir l'étape, l'opération, le code de retour et une sortie technique limitée.
- Masquer les clés, tokens, mots de passe, variables d'environnement sensibles et arguments secrets avant tout enregistrement.
- Ne jamais enregistrer le contenu d'une clé watermark ou d'un secret AcoustID.
- Limiter les sorties et éviter les chemins privés ou données personnelles inutiles.
- Les diagnostics destinés à GitHub sont assainis : aucun audio, master, secret ou fichier privé.
- Les diagnostics restent en lecture seule sur les sources, masters et registres.

## 40. Permissions et fichiers sensibles
- Vérifier les permissions des répertoires système et des fichiers sensibles.
- Objectifs recommandés : répertoires privés en mode 700 ; clés et registres sensibles en mode 600, selon les contraintes de Termux.
- Signaler les permissions trop ouvertes sans afficher les contenus sensibles.
- Ne pas modifier automatiquement les permissions sans vérifier le chemin, le propriétaire et l'impact.
- Ne jamais publier de clé, token, secret ou registre privé sur GitHub.

## 41. Dépendances et outils externes
- FFmpeg, FFprobe, fpcalc et audiowmark restent les outils centraux lorsqu'ils sont présents et fonctionnels.
- PyAcoustID n'est pas obligatoire : fpcalc avec sortie JSON suffit pour l'empreinte locale actuelle.
- SoX et bs1770gain peuvent être évalués comme outils auxiliaires facultatifs, sans devenir des prérequis sans bénéfice mesuré.
- Cathar, Velorign, FormWav et Andacious ne sont pas intégrés au moteur de production à ce stade.
- Toute compatibilité Android/Termux, maintenance, licence et utilité doivent être démontrées avant intégration.

## 42. Matchering et traitements de référence
- Matchering peut être étudié dans un prototype isolé avec une référence autorisée.
- Il ne fait pas partie du flux de production et ne remplace pas la chaîne DSP de référence.
- Vérifier compatibilité ARM/Termux, mémoire, dépendances natives et performances avant essai.
- Toute référence privée reste hors du dépôt public.
- Aucun résultat expérimental ne devient un master MFTH sans écoute, comparaison et validation explicite.

## 43. Mémoire, performance et nettoyage
- Ne pas annoncer de gain de vitesse ou de réduction mémoire sans mesure reproductible sur l'appareil cible.
- Un éventuel mode basse mémoire reste optionnel et ne dégrade aucun contrôle obligatoire.
- Ne pas ajouter de variables d'environnement ou options FFmpeg sans vérifier qu'elles sont reconnues par les versions installées.
- Un nettoyage des anciens dossiers temporaires doit vérifier leur âge, l'absence de processus actif et exclure sources et masters.
- Ne jamais promettre un nettoyage garanti après coupure brutale ou arrêt forcé.

## 44. Tests automatisés et non-régression
- Une suite pytest ou équivalente est un outil de développement facultatif, pas une dépendance de production.
- Les tests audio utilisent exclusivement des signaux synthétiques et des espaces temporaires.
- Couvrir métadonnées, identifiants, doublons, watermark, mesures, intégrité, rapports JSON, permissions, erreurs assainies, comparaison et nettoyage.
- Relever avant/après les SHA-256 des masters et registres protégés ainsi que le dernier identifiant.
- Toute différence inattendue bloque la validation.
- Aucun test ne lance le mastering sur les morceaux réels de l'utilisateur.

## 45. Décision en attente — champ COPYRIGHT
- Le cahier historique indique `COPYRIGHT=MFTH Studio`, tandis que la préservation des tags demande de ne pas remplacer un copyright source existant.
- Ces règles peuvent être incompatibles.
- En attendant la décision explicite du fondateur, aucune nouvelle règle automatique de remplacement ou de préservation du champ COPYRIGHT ne doit être implémentée.
- LABEL, PUBLISHER et COMMENT peuvent identifier MFTH Studio selon les règles existantes.
- La politique définitive de COPYRIGHT doit être confirmée avant toute modification du code de fusion des tags.

## 46. Diagnostic audio source — version 1
- Mesurer le loudness source et les caractéristiques du signal avant attribution d'un ID et traitement DSP.
- Ajouter au rapport un diagnostic structuré, versionné, avec observations, avertissements et limites.
- Chaque avertissement doit citer sa mesure et proposer une vérification à l'écoute.
- Un facteur de crête ou une LRA faible ne prouve pas un défaut.
- Une corrélation stéréo négative demande un contrôle mono, sans correction automatique.
- Les bandes spectrales larges sont descriptives et ne suffisent pas à juger la tonalité.
- Une mesure indisponible reste non mesurée ; aucune valeur ne doit être inventée.
- Le diagnostic ne modifie ni l'audio source ni la chaîne DSP de référence.
- La décision de traitement est explicitement NO_AUTOMATIC_PROCESSING.
- Les futures corrections adaptatives devront être testées séparément avant activation.


## 47. Tests automatisés du diagnostic V1
- Les tests unitaires couvrent écrêtage, corrélation négative, facteur de crête, LRA, True Peak et mesures absentes.
- Les valeurs NaN et infinies sont rejetées comme mesures invalides.
- Des signaux synthétiques temporaires vérifient les mesures RMS, crête et bandes spectrales.
- Un signal stéréo en opposition de phase vérifie la détection de corrélation négative.
- Les tests vérifient que le diagnostic précède l'attribution d'un identifiant.
- La chaîne DSP de référence est contrôlée contre toute modification involontaire.
- Les tests audio s'exécutent dans des répertoires temporaires et vérifient l'empreinte du fichier synthétique.
- Aucun morceau réel, master, registre ou identifiant utilisateur n'est utilisé.
- Aucun mastering ni traitement correctif automatique n'est exécuté.


## 48. Conservation des extensions MFTH
- Les tags personnalisés dont le nom commence par MFTH_ sont conservés lors de l'écriture des métadonnées du master.
- MFTH_ID reste une exception : chaque nouveau master reçoit un identifiant unique, jamais repris d'un ancien fichier.
- Les tags étrangers à MFTH ne sont pas recopiés dans le master.
- Les champs MFTH canoniques restent contrôlés par le moteur.
- La politique est vérifiée sur des FLAC temporaires ; aucun fichier audio utilisateur n'est utilisé.


## 49. Assainissement des messages d'erreur
- Masquer les tokens, clés, mots de passe et identifiants intégrés aux URL avant affichage ou journalisation.
- Masquer les chemins locaux privés dans les messages d'erreur et le registre FAILED.
- Conserver le contexte technique utile au diagnostic.
- Ne jamais afficher ni journaliser le contenu de la clé watermark.
- Vérifier ces règles par tests automatisés synthétiques.
