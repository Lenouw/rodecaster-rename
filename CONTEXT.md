# Contexte du projet

## Projet
RodeCaster Rename — Application macOS native qui renomme automatiquement les fichiers WAV du RodeCaster Pro 2 en prefixant le nom du dossier d'enregistrement. Exemple : `5171 - 10 Mar 2026/Track1-Mic 1.wav` → `5171-10-Mar-2026-Track1-Mic 1.wav`. Resout le probleme des fichiers identiques dans chaque dossier RodeCaster, rendant le relinking dans les DAW (Logic, Reaper) impossible.

## Stack technique
- Python 3.9 (system macOS via Xcode)
- pywebview — fenetre native macOS avec contenu HTML/CSS/JS
- Spotlight (mdfind) — resolution des chemins de dossiers depuis le nom seul (limitation du drag & drop webview)
- pyobjc (AppKit) — disponible mais non utilise finalement
- GitHub : https://github.com/Lenouw/rodecaster-rename

## Derniere mise a jour
2026-03-29 17:30

## Ce qu'on a fait
- [2026-03-29] v1.2.0 — Code review complet avec 8 corrections :
  1. Recursion limitee a max_depth=5 dans find_rodecaster_dirs()
  2. Exceptions specifiques dans rename_multiple (FileNotFoundError, FileExistsError, PermissionError) — fix TOCTOU
  3. Fonction log() vers stderr + logging dans les fonctions Spotlight
  4. parse_version() pour comparaison semantique des versions (tuple d'entiers)
  5. Info.plist synchronise a 1.2.0
  6. Regex plus stricte : [A-Za-z]{3} au lieu de \w{3} pour les mois
  7. CSS user-select:text sur .current-path, .result p, .disambig-option, .new-name, .original-name
  8. Api.set_window() remplace la variable globale window
  - Committe et pousse sur GitHub (commit 32be353)
  - App reconstruite dans /Applications


- [2026-03-29] v1.1.0 — Version complete et fonctionnelle :
  - App pywebview avec drag & drop depuis le Finder
  - Resolution intelligente via Spotlight : noms RodeCaster (5171 - 10 Mar 2026) trouves directement, noms generiques (AUDIO, etc.) filtres par contenu RodeCaster
  - Scan recursif : trouve les dossiers RodeCaster dans n'importe quelle arborescence
  - Support multi-dossiers : glisser plusieurs dossiers d'un coup
  - Disambiguation : si plusieurs dossiers portent le meme nom, choix propose
  - Garde-fous : pas d'ecrasement, meme dossier, fichier source existe, fichiers deja renommes ignores
  - Compatible Dropbox online-only (os.rename ne touche pas le contenu)
  - Bouton "Renommer d'autres dossiers" pour enchainer les sessions
  - Bouton "Verifier les mises a jour" via GitHub (compare VERSION locale vs remote)
  - Mise a jour automatique via git pull
  - Bundle .app macOS avec icone custom (micro rouge + R vert)
  - Installe dans /Applications
  - Script install.sh pour installation facile
  - Repo GitHub public : Lenouw/rodecaster-rename
- [2026-03-29] Initialisation du projet

## Ou on en est
L'application est **complete et fonctionnelle** (v1.2.0). Installee dans `/Applications/RodeCaster Rename.app`. Le repo GitHub est a jour (commit 32be353). Tous les bugs identifies en code review sont corriges. L'utilisateur a teste avec succes sur ses vrais dossiers RodeCaster, y compris des fichiers Dropbox online-only et des dossiers deja partiellement renommes.

## Architecture et decisions

### Pourquoi pywebview et pas une app web
Le navigateur web ne donne pas acces au filesystem (os.rename, mdfind). pywebview fournit une fenetre native avec acces complet au systeme. L'utilisateur a explicitement refuse l'approche web pure.

### Pourquoi Spotlight (mdfind) pour le drag & drop
Le webview (WKWebView sur macOS) ne fournit que le NOM du dossier lors d'un drop, pas le chemin complet (restriction securite). On a tente pyobjc pour intercepter le drop natif mais l'acces a la fenetre depuis un thread secondaire ne fonctionnait pas. Spotlight est instantane et fiable pour retrouver un dossier par son nom.

### Filtrage intelligent des resultats Spotlight
- Noms type RodeCaster (`NNNN - DD Mon YYYY`) : recherche Spotlight directe
- Noms generiques (`AUDIO`, nom de dossier parent) : recherche Spotlight + filtre sur les dossiers qui contiennent effectivement des sous-dossiers RodeCaster

### Scan recursif
`find_rodecaster_dirs()` parcourt l'arborescence pour trouver tous les dossiers dont le nom matche le pattern RodeCaster, peu importe la profondeur.

### Garde-fous critiques
1. Fichier source doit exister
2. Fichier destination ne doit PAS exister (pas d'ecrasement)
3. Source et destination dans le MEME dossier (jamais de deplacement)
4. Fichiers deja renommes (commencant par le prefixe) sont ignores
5. Seuls les .wav et .xml sont traites

### Structure du projet
```
app.py              — Code complet (Python + HTML/CSS/JS embarque)
VERSION             — Numero de version (1.1.0)
requirements.txt    — pywebview
install.sh          — Script d'installation (clone + pip install)
create_icon.py      — Generateur d'icone (Pillow → .icns)
icon.png / icon.icns — Icone de l'app
RodeCaster Rename.app/ — Bundle macOS (lanceur shell → app.py)
```

### Le .app est un lanceur
Le bundle `.app` contient un script shell qui lance `python3 app.py` depuis le dossier du projet. Le chemin est en dur dans `RodeCaster Rename.app/Contents/MacOS/run`.

## Ce qu'il reste a faire
- [x] Creer l'app de renommage avec drag & drop
- [x] Support multi-dossiers
- [x] Garde-fous contre corruption/ecrasement
- [x] Ignorer les fichiers deja renommes
- [x] Scan recursif des arborescences
- [x] Bundle .app macOS avec icone
- [x] Repo GitHub public
- [x] Auto-update via GitHub
- [ ] Ameliorer l'icone (design plus pro si besoin)
- [ ] Signer l'app pour eviter le blocage Gatekeeper (necessite un Apple Developer Account)

## Problemes connus
- Le .app a un chemin en dur vers le dossier du projet dans `Contents/MacOS/run`. Si le projet est deplace, il faut mettre a jour ce chemin.
- Gatekeeper bloque l'app non signee : il faut faire `xattr -rd com.apple.quarantine` apres chaque reinstallation.
- Le nom "AUDIO" retourne 52+ resultats dans Spotlight car c'est un nom tres commun dans la Dropbox. Le filtre par contenu RodeCaster reduit mais ne resout pas totalement si l'utilisateur a beaucoup de dossiers AUDIO avec du contenu RodeCaster.

## Notes pour la prochaine session
- Fichier cle : `app.py` — contient TOUT (backend Python + frontend HTML/CSS/JS embarque dans un raw string)
- Le bundle .app dans `/Applications` doit etre recopie apres chaque modification de `app.py`
- Pour tester : `pkill -f app.py; open "/Applications/RodeCaster Rename.app"`
- Le repo GitHub est `Lenouw/rodecaster-rename`
