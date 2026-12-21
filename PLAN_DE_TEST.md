# MFTH — Plan de test

Avant de valider une version :

- Vérifier que le fichier source existe.
- Vérifier que l'original est préservé.
- Vérifier le FLAC final.
- Vérifier le format 24-bit / 48 kHz.
- Vérifier le son et la stéréo.
- Vérifier le watermark.
- Vérifier les métadonnées.
- Vérifier l'identifiant MFTH.
- Vérifier l'empreinte audio.
- Vérifier la pochette.
- Confirmer que le registre indique le véritable résultat.

## Vérifications complémentaires

- Vérifier que les entrées SINGLES à la racine sont détectées.
- Vérifier que les albums et leurs pistes sont détectés.
- Vérifier qu'une erreur précoce ne masque pas l'erreur d'origine.
- Vérifier qu'un échec de traitement n'est jamais annoncé comme réussi.
- Vérifier que les fichiers originaux et les anciens masters restent intacts.

## Tests CLI et contrôle audio
- Vérifier l'affichage orange et le mode sans couleur.
- Vérifier les valeurs source et master.
- Vérifier la comparaison des caractéristiques audio.
- Vérifier LUFS, True Peak et LRA sur le FLAC final.
- Vérifier toute correction suivie d'une nouvelle mesure.
- Vérifier que les échecs restent FAILED.
- Vérifier le bilan global et le code de sortie.
- Vérifier qu'aucun original ni master existant n'est remplacé.


## Tests de sécurité, métadonnées et comparaison
- Vérifier la détection d'une source déjà traitée par chemin ou empreinte SHA-256 avant attribution d'un identifiant.
- Vérifier qu'un doublon ne crée aucun nouveau master, fingerprint ou SUCCESS.
- Vérifier que les tags source sont lus sans modifier l'original.
- Vérifier que le FLAC final contient les tags MFTH attendus, notamment LABEL, PUBLISHER et COMMENT.
- Vérifier que le rapport conserve les tags source et documente les champs non repris.
- Vérifier que --compare accepte deux fichiers existants et mesure les deux avec les mêmes méthodes.
- Vérifier que --compare ne crée aucun identifiant et ne modifie aucun fichier audio ni registre.
- Vérifier les fichiers manquants, identiques et illisibles.
- Ne jamais présenter une mesure non implémentée comme une mesure réelle.


## Tests approfondis de comparaison
- Comparer deux FLAC lisibles et vérifier les empreintes SHA-256.
- Vérifier RMS, crête échantillon et facteur de crête.
- Vérifier le nombre d'échantillons écrêtés ou le statut « non mesuré ».
- Vérifier la corrélation stéréo et le rapport Mid/Side.
- Vérifier les trois bandes spectrales et leur statut de mesure.
- Vérifier que les mêmes méthodes sont appliquées à A et B.
- Vérifier les fichiers mono, les formats différents et les durées différentes.
- Vérifier que la comparaison fonctionne sans clé de watermark ni fpcalc.
- Vérifier qu'aucun master, identifiant ou registre SUCCESS/FAILED n'est modifié.
- Vérifier que le rapport JSON contient les deux SHA-256 et toutes les mesures disponibles.

## Tests d'acceptation et de non-régression
- Vérifier les tags finaux un par un après relecture du FLAC.
- Vérifier l'audit des tags source et la justification de chaque décision.
- Vérifier qu'une pochette ambiguë n'est pas choisie arbitrairement.
- Vérifier le statut exact des empreintes locales et des soumissions AcoustID.
- Vérifier les lots avec succès, doublons et échecs mélangés.
- Vérifier que les anciens masters ne sont jamais écrasés.
- Vérifier la compilation, --help, --check et --no-color.


## Tests de robustesse des mesures et de l'interface
- Contrôle FFmpeg sur un audio illisible.
- Loudness : retour FFmpeg en erreur, champs absents, NaN et valeurs infinies.
- COMPARISON : aucun changement des masters, identifiants ou registres.
- COMPARISON : création du rapport uniquement dans REPORTS.
- Affichage rouge des erreurs et respect de NO_COLOR.
- Compilation Python, --help et --no-color.
- Chaîne DSP strictement inchangée.


## Tests pratiques validés — 20 décembre 2026
- Comparaison réelle en lecture seule de deux masters : validée.
- Refus des fichiers identiques, manquants et illisibles : validé.
- Rapport JSON et empreintes SHA-256 : validés.
- Protection des masters, registres et compteur : validée.
- Mesures LUFS, True Peak et LRA sur fichier temporaire : validées.
- Rejet d'un fichier audio corrompu : validé.
- Watermark MFTH inséré puis vérifié sur fichier temporaire : validé.
- FLAC 24 bits / 48 kHz / stéréo : validé.
- Métadonnées MFTH écrites puis relues : validées.
- Aucun mastering réel exécuté pendant ces tests.
- Nettoyage des fichiers temporaires : confirmé.


## Test de non-régression — collecte des fichiers
- `--file` ne retourne que le fichier explicitement demandé, même si SINGLES et ALBUMS contiennent d'autres fichiers.
- Sans `--file`, les entrées historiques et les dossiers SINGLES/ALBUMS sont détectés.
- Aucun chemin ne doit apparaître deux fois dans la collecte.
- Tests réalisés avec des fichiers fictifs ; aucun mastering réel.

## Tests à ajouter — décisions techniques validées
- Vérifier que la chaîne DSP de référence est strictement inchangée.
- Vérifier que les nouvelles chaînes expérimentales restent désactivées par défaut.
- Vérifier que le mode de normalisation réellement exécuté est rapporté correctement.
- Vérifier les alertes LRA et True Peak sans rejet automatique non autorisé.
- Tester la clé watermark avec un signal synthétique exploitable et la syntaxe audiowmark correcte.
- Vérifier qu'aucun secret ou token n'apparaît dans les rapports d'erreur.
- Vérifier les permissions des répertoires privés et fichiers sensibles sans afficher leur contenu.
- Vérifier que les outils auxiliaires restent facultatifs.
- Vérifier les diagnostics sur fichiers temporaires uniquement.
- Vérifier que les SHA-256 des masters, registres et identifiants protégés restent inchangés.
- Vérifier que les tests n'exécutent aucun mastering sur des morceaux réels.
- Ne pas tester ni modifier automatiquement la politique COPYRIGHT tant que le fondateur ne l'a pas confirmée.

## Tests — diagnostic audio source v1
- Diagnostic effectué avant attribution d'ID et avant traitement DSP.
- Rapport contenant loudness source, analyse du signal et diagnostic versionné.
- Écrêtage : avertissement mesuré, sans réparation automatique.
- Corrélation négative : avertissement de contrôle mono, sans correction.
- Facteur de crête et LRA faibles : observations informatives seulement.
- Bandes spectrales : données descriptives, sans verdict tonal automatique.
- Mesures absentes : statut inconnu, aucune valeur fabriquée.
- processing_decision vaut NO_AUTOMATIC_PROCESSING.
- Chaîne DSP inchangée et sources audio intactes.
- Tests uniquement sur données ou fichiers synthétiques temporaires.


## Batterie automatisée — diagnostic V1
- Tests unitaires du clipping, de la corrélation, du facteur de crête, du LRA et du True Peak.
- Vérification des valeurs absentes, NaN et infinies.
- Vérification du statut NO_AUTOMATIC_PROCESSING.
- Vérification de l'ordre diagnostic avant attribution d'ID.
- Vérification stricte de la chaîne DSP de référence.
- Génération temporaire d'un signal stéréo à plusieurs bandes.
- Vérification des mesures RMS, crête et bandes spectrales.
- Génération temporaire d'un signal stéréo en opposition de phase.
- Vérification de la corrélation négative.
- Vérification SHA-256 du signal synthétique avant et après analyse.
- Aucun master réel ni registre utilisateur utilisé.


## Politique de conservation des métadonnées MFTH
- Générer un WAV et un FLAC temporaires.
- Ajouter des tags étrangers et une extension MFTH personnalisée.
- Vérifier la conservation de l'extension MFTH personnalisée.
- Vérifier la suppression des tags étrangers.
- Vérifier que MFTH_ID est remplacé par le nouvel ID fourni.
- Vérifier que le SHA-256 de la source originale ne change pas.


## Tests d'assainissement des erreurs
- Vérifier le masquage des Bearer tokens et tokens GitHub.
- Vérifier le masquage des mots de passe et clés API.
- Vérifier le masquage des chemins privés et de la clé watermark.
- Vérifier que le contexte technique utile reste lisible.
- Vérifier que les erreurs affichées et inscrites dans FAILED passent par l'assainissement.
