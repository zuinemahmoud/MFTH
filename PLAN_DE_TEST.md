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
