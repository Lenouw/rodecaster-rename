# RodeCaster Rename

Renomme automatiquement les fichiers WAV du RodeCaster Pro 2 en prefixant le nom du dossier d'enregistrement.

**Avant :** `5171 - 10 Mar 2026/Track1-Mic 1.wav`
**Apres :** `5171-10-Mar-2026-Track1-Mic 1.wav`

## Installation (macOS)

```bash
git clone https://github.com/Lenouw/rodecaster-rename.git
cd rodecaster-rename
pip3 install pywebview
```

Ou en une commande :

```bash
curl -sSL https://raw.githubusercontent.com/Lenouw/rodecaster-rename/main/install.sh | bash
```

## Utilisation

```bash
python3 app.py
```

1. Glisse un dossier RodeCaster depuis le Finder dans la fenetre
2. Verifie l'apercu des renommages
3. Clique "Renommer les fichiers"

## Mise a jour

Cliquer sur "Verifier les mises a jour" en bas de l'application, ou manuellement :

```bash
cd rodecaster-rename
git pull
```

## Fonctionnalites

- Drag & drop natif depuis le Finder
- Detection automatique du chemin via Spotlight
- Preview avant renommage
- Compatible fichiers Dropbox (online-only)
- Garde-fous : pas d'ecrasement, pas de deplacement entre dossiers
