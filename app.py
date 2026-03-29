import json
import os
import subprocess
import urllib.request
import webview

REPO = "Lenouw/rodecaster-rename"
VERSION_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "VERSION")


def get_local_version():
    try:
        with open(VERSION_FILE) as f:
            return f.read().strip()
    except Exception:
        return "0.0.0"


def sanitize_folder_name(folder_name):
    """Transforme '5171 - 10 Mar 2026' en '5171-10-Mar-2026'."""
    return folder_name.replace(" - ", "-").replace(" ", "-")


def scan_folder(root_path):
    """Scanne un dossier et retourne la liste des renommages prevus."""
    results = []

    if not os.path.isdir(root_path):
        return {"error": "Le chemin n'est pas un dossier valide : " + root_path}

    entries = sorted(os.listdir(root_path))
    subdirs = [e for e in entries if os.path.isdir(os.path.join(root_path, e)) and not e.startswith(".")]
    has_wav = any(f.lower().endswith(".wav") for f in entries if os.path.isfile(os.path.join(root_path, f)))

    if has_wav and not subdirs:
        folder_name = os.path.basename(root_path)
        prefix = sanitize_folder_name(folder_name)
        for filename in sorted(entries):
            filepath = os.path.join(root_path, filename)
            if not os.path.isfile(filepath):
                continue
            ext = os.path.splitext(filename)[1].lower()
            if ext not in (".wav", ".xml"):
                continue
            new_name = prefix + "-" + filename
            results.append({
                "folder": folder_name,
                "original": filename,
                "new_name": new_name,
                "original_path": filepath,
                "subfolder_path": root_path,
            })
    else:
        for entry in subdirs:
            subfolder_path = os.path.join(root_path, entry)
            prefix = sanitize_folder_name(entry)
            files = sorted(os.listdir(subfolder_path))
            for filename in files:
                filepath = os.path.join(subfolder_path, filename)
                if not os.path.isfile(filepath):
                    continue
                ext = os.path.splitext(filename)[1].lower()
                if ext not in (".wav", ".xml"):
                    continue
                new_name = prefix + "-" + filename
                results.append({
                    "folder": entry,
                    "original": filename,
                    "new_name": new_name,
                    "original_path": filepath,
                    "subfolder_path": subfolder_path,
                })

    return {"files": results, "total": len(results)}


def find_folder_path(name):
    """Utilise Spotlight (mdfind) pour retrouver le chemin complet d'un dossier par son nom."""
    try:
        result = subprocess.run(
            ["mdfind", "-name", name],
            capture_output=True, text=True, timeout=5
        )
        paths = [
            p for p in result.stdout.strip().split("\n")
            if p and os.path.isdir(p) and os.path.basename(p) == name
        ]
        return paths
    except Exception:
        return []


class Api:
    def scan(self, path):
        path = path.strip()
        if not path:
            return {"error": "Aucun chemin fourni"}
        return scan_folder(path)

    def rename(self, path):
        path = path.strip()
        if not path:
            return {"error": "Aucun chemin fourni"}

        scan = scan_folder(path)
        if "error" in scan:
            return scan

        renamed = []
        errors = []

        for item in scan["files"]:
            src = item["original_path"]
            dest = os.path.join(item["subfolder_path"], item["new_name"])

            # GARDE-FOU 1 : le fichier source doit exister
            if not os.path.exists(src):
                errors.append({"file": item["original"], "error": "Fichier source introuvable"})
                continue

            # GARDE-FOU 2 : le fichier destination ne doit PAS exister (pas d'ecrasement)
            if os.path.exists(dest):
                errors.append({"file": item["original"], "error": "Un fichier nomme " + item["new_name"] + " existe deja"})
                continue

            # GARDE-FOU 3 : source et destination doivent etre dans le MEME dossier
            if os.path.dirname(src) != os.path.dirname(dest):
                errors.append({"file": item["original"], "error": "Renommage refuse : dossiers differents"})
                continue

            try:
                os.rename(src, dest)
                renamed.append({
                    "original": item["original"],
                    "new_name": item["new_name"],
                    "folder": item["folder"],
                })
            except Exception as e:
                errors.append({"file": item["original"], "error": str(e)})

        return {"renamed": len(renamed), "errors": errors, "files": renamed}

    def resolve_path(self, name):
        """Retrouve le chemin complet d'un dossier a partir de son nom via Spotlight."""
        name = name.strip()
        if not name:
            return {"error": "Aucun nom fourni"}

        # Si c'est deja un chemin absolu valide, le retourner
        if os.path.isabs(name) and os.path.isdir(name):
            return {"path": name}

        paths = find_folder_path(name)
        if len(paths) == 0:
            return {"error": "Dossier introuvable : " + name}
        elif len(paths) == 1:
            return {"path": paths[0]}
        else:
            # Plusieurs resultats, les retourner pour que l'utilisateur choisisse
            return {"paths": paths}

    def browse(self):
        result = window.create_file_dialog(
            webview.FOLDER_DIALOG,
            directory=os.path.expanduser("~"),
        )
        if result and len(result) > 0:
            return {"path": result[0]}
        return {"error": "Aucun dossier selectionne"}

    def get_version(self):
        return {"version": get_local_version()}

    def check_update(self):
        """Verifie si une nouvelle version est disponible sur GitHub."""
        local = get_local_version()
        try:
            url = "https://raw.githubusercontent.com/" + REPO + "/main/VERSION"
            req = urllib.request.Request(url, headers={"User-Agent": "RodeCasterRename"})
            with urllib.request.urlopen(req, timeout=5) as resp:
                remote = resp.read().decode().strip()

            if remote != local:
                return {
                    "update_available": True,
                    "local_version": local,
                    "remote_version": remote,
                }
            return {
                "update_available": False,
                "local_version": local,
            }
        except Exception as e:
            return {"error": "Impossible de verifier : " + str(e)}

    def do_update(self):
        """Met a jour l'app via git pull."""
        app_dir = os.path.dirname(os.path.abspath(__file__))
        try:
            result = subprocess.run(
                ["git", "pull", "origin", "main"],
                cwd=app_dir,
                capture_output=True, text=True, timeout=15
            )
            if result.returncode == 0:
                return {
                    "success": True,
                    "message": "Mise a jour terminee. Redemarrez l'application.",
                    "output": result.stdout.strip(),
                }
            return {"error": "Erreur git pull : " + result.stderr.strip()}
        except Exception as e:
            return {"error": "Erreur : " + str(e)}


HTML = r"""
<!DOCTYPE html>
<html lang="fr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>RodeCaster Rename</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }

        body {
            font-family: -apple-system, BlinkMacSystemFont, 'SF Pro Text', sans-serif;
            background: #1a1a2e;
            color: #e0e0e0;
            min-height: 100vh;
            display: flex;
            flex-direction: column;
            align-items: center;
            padding: 32px 20px;
            -webkit-user-select: none;
            user-select: none;
        }

        h1 { font-size: 24px; font-weight: 700; color: #fff; margin-bottom: 4px; }
        .subtitle { color: #888; font-size: 13px; margin-bottom: 28px; }
        .container { width: 100%; max-width: 720px; }

        .drop-zone {
            border: 2px dashed #444;
            border-radius: 16px;
            padding: 56px 32px;
            text-align: center;
            cursor: default;
            transition: all 0.2s;
            background: #16213e;
            margin-bottom: 20px;
        }

        .drop-zone.drag-over {
            border-color: #e94560;
            background: #1a1a3e;
            transform: scale(1.01);
        }

        .drop-zone .icon { font-size: 48px; margin-bottom: 16px; }
        .drop-zone p { font-size: 15px; color: #aaa; }
        .drop-zone .hint { font-size: 11px; color: #555; margin-top: 8px; }
        .drop-zone.has-path { border-color: #4ecca3; background: #0a2e1f; }

        .current-path {
            font-size: 12px;
            color: #4ecca3;
            font-family: 'SF Mono', monospace;
            margin-top: 8px;
            word-break: break-all;
        }

        .btn {
            padding: 10px 20px;
            border: none;
            border-radius: 8px;
            font-size: 13px;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.15s;
        }

        .btn-primary { background: #e94560; color: #fff; }
        .btn-primary:hover { background: #c73e54; }
        .btn-primary:disabled { background: #444; cursor: not-allowed; color: #777; }

        .preview { display: none; margin-bottom: 20px; }
        .preview h2 { font-size: 16px; font-weight: 600; margin-bottom: 8px; color: #fff; }
        .preview .count { font-size: 12px; color: #888; margin-bottom: 10px; }

        .preview-scroll {
            max-height: 320px;
            overflow-y: auto;
            border-radius: 8px;
            border: 1px solid #333;
        }

        .preview-scroll::-webkit-scrollbar { width: 6px; }
        .preview-scroll::-webkit-scrollbar-track { background: #16213e; }
        .preview-scroll::-webkit-scrollbar-thumb { background: #444; border-radius: 3px; }

        .preview-table { width: 100%; border-collapse: collapse; font-size: 12px; }

        .preview-table th {
            text-align: left;
            padding: 8px 10px;
            background: #0f3460;
            color: #aaa;
            font-weight: 500;
            font-size: 11px;
        }

        .preview-table td { padding: 6px 10px; border-bottom: 1px solid #1a1a3e; }
        .preview-table tr:hover td { background: #16213e; }
        .original-name { color: #888; }
        .new-name { color: #4ecca3; font-family: 'SF Mono', monospace; }
        .arrow { color: #555; }

        .folder-header td {
            background: #0f3460 !important;
            font-weight: 600;
            color: #e94560;
            font-size: 11px;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }

        .actions { display: none; text-align: center; margin-bottom: 20px; }

        .result {
            display: none;
            padding: 16px;
            border-radius: 10px;
            margin-bottom: 20px;
        }

        .result.success { background: #0a3d2e; border: 1px solid #4ecca3; }
        .result.error { background: #3d0a0a; border: 1px solid #e94560; }
        .result h3 { font-size: 14px; margin-bottom: 6px; }
        .result p { font-size: 13px; color: #aaa; }

        .loading { display: none; text-align: center; padding: 16px; color: #888; font-size: 13px; }

        .loading .spinner {
            display: inline-block;
            width: 16px; height: 16px;
            border: 2px solid #333;
            border-top-color: #e94560;
            border-radius: 50%;
            animation: spin 0.8s linear infinite;
            margin-right: 8px;
            vertical-align: middle;
        }

        @keyframes spin { to { transform: rotate(360deg); } }

        /* Disambiguation dialog */
        .disambig {
            display: none;
            padding: 16px;
            border-radius: 10px;
            background: #16213e;
            border: 1px solid #333;
            margin-bottom: 20px;
        }

        .disambig h3 { font-size: 14px; margin-bottom: 10px; color: #fff; }

        .disambig-option {
            display: block;
            width: 100%;
            padding: 10px 14px;
            margin-bottom: 6px;
            background: #0f3460;
            border: 1px solid #333;
            border-radius: 8px;
            color: #4ecca3;
            font-family: 'SF Mono', monospace;
            font-size: 11px;
            text-align: left;
            cursor: pointer;
            transition: all 0.15s;
        }

        .disambig-option:hover { border-color: #e94560; background: #1a1a3e; }

        .footer {
            margin-top: auto;
            padding-top: 20px;
            text-align: center;
            font-size: 11px;
            color: #444;
        }

        .footer button {
            background: none;
            border: none;
            color: #555;
            font-size: 11px;
            cursor: pointer;
            text-decoration: underline;
            transition: color 0.15s;
        }

        .footer button:hover { color: #e94560; }

        .update-msg {
            display: none;
            margin-top: 8px;
            font-size: 12px;
            padding: 8px 12px;
            border-radius: 6px;
        }

        .update-msg.available { color: #4ecca3; background: #0a2e1f; border: 1px solid #4ecca3; }
        .update-msg.uptodate { color: #888; }
        .update-msg.error { color: #e94560; }
    </style>
</head>
<body>
    <h1>RodeCaster Rename</h1>
    <p class="subtitle">Glisse tes dossiers RodeCaster ici pour renommer les fichiers</p>

    <div class="container">
        <div class="drop-zone" id="dropZone">
            <div class="icon" id="dropIcon">&#x1F4C2;</div>
            <p id="dropText">Glisse un dossier ici depuis le Finder</p>
            <p class="hint" id="dropHint">ou double-clique pour parcourir</p>
            <p class="current-path" id="currentPath" style="display:none;"></p>
        </div>

        <div class="disambig" id="disambig">
            <h3>Plusieurs dossiers trouves, lequel ?</h3>
            <div id="disambigOptions"></div>
        </div>

        <div class="loading" id="loading">
            <span class="spinner"></span> Recherche en cours...
        </div>

        <div class="preview" id="preview">
            <h2>Apercu des renommages</h2>
            <p class="count" id="previewCount"></p>
            <div class="preview-scroll">
                <table class="preview-table">
                    <thead>
                        <tr>
                            <th>Fichier actuel</th>
                            <th></th>
                            <th>Nouveau nom</th>
                        </tr>
                    </thead>
                    <tbody id="previewBody"></tbody>
                </table>
            </div>
        </div>

        <div class="actions" id="actions">
            <button class="btn btn-primary" id="renameBtn" onclick="executeRename()" style="width:100%; padding:12px; font-size:14px;">
                Renommer les fichiers
            </button>
        </div>

        <div class="result" id="result">
            <h3 id="resultTitle"></h3>
            <p id="resultMessage"></p>
        </div>
    </div>

    <div class="footer">
        <span id="versionLabel"></span>
        &nbsp;|&nbsp;
        <button onclick="checkUpdate()">Verifier les mises a jour</button>
        <div class="update-msg" id="updateMsg"></div>
    </div>

    <script>
        var currentPath = '';
        var scannedFiles = [];
        var dropZone = document.getElementById('dropZone');

        // Permettre le drag over sur toute la page
        document.addEventListener('dragover', function(e) {
            e.preventDefault();
            e.stopPropagation();
        });

        document.addEventListener('drop', function(e) {
            e.preventDefault();
            e.stopPropagation();
        });

        // Drop zone events
        dropZone.addEventListener('dragenter', function(e) {
            e.preventDefault();
            dropZone.classList.add('drag-over');
        });

        dropZone.addEventListener('dragover', function(e) {
            e.preventDefault();
            e.dataTransfer.dropEffect = 'copy';
            dropZone.classList.add('drag-over');
        });

        dropZone.addEventListener('dragleave', function(e) {
            e.preventDefault();
            dropZone.classList.remove('drag-over');
        });

        dropZone.addEventListener('drop', function(e) {
            e.preventDefault();
            e.stopPropagation();
            dropZone.classList.remove('drag-over');

            // Essayer toutes les methodes pour recuperer le chemin
            var name = null;

            // 1. Fichiers (on obtient au moins le nom)
            if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
                var f = e.dataTransfer.files[0];
                if (f.path && f.path.length > 0) {
                    // Chemin complet disponible (rare dans WebKit)
                    handleFullPath(f.path);
                    return;
                }
                name = f.name;
            }

            // 2. Texte (parfois le chemin complet)
            if (!name) {
                var text = e.dataTransfer.getData('text/plain');
                if (text && text.trim().length > 0) {
                    name = text.trim();
                }
            }

            // 3. URI list
            if (!name) {
                var uri = e.dataTransfer.getData('text/uri-list');
                if (uri) {
                    try {
                        var decoded = decodeURIComponent(uri.replace('file://', '').trim());
                        name = decoded;
                    } catch(ex) {}
                }
            }

            if (name) {
                resolveName(name);
            }
        });

        // Double-clic = selecteur natif
        dropZone.addEventListener('dblclick', function() {
            window.pywebview.api.browse().then(function(result) {
                if (result && result.path) {
                    handleFullPath(result.path);
                }
            });
        });

        function resolveName(name) {
            // Afficher le loading
            document.getElementById('loading').style.display = 'block';
            document.getElementById('disambig').style.display = 'none';
            document.getElementById('preview').style.display = 'none';
            document.getElementById('actions').style.display = 'none';
            document.getElementById('result').style.display = 'none';

            // Demander a Python de retrouver le chemin complet via Spotlight
            window.pywebview.api.resolve_path(name).then(function(result) {
                document.getElementById('loading').style.display = 'none';

                if (result.error) {
                    showResult('error', 'Erreur', result.error);
                    return;
                }

                if (result.path) {
                    // Un seul resultat : on y va
                    handleFullPath(result.path);
                    return;
                }

                if (result.paths) {
                    // Plusieurs resultats : proposer le choix
                    showDisambig(result.paths);
                }
            }).catch(function() {
                document.getElementById('loading').style.display = 'none';
                showResult('error', 'Erreur', 'Erreur lors de la recherche');
            });
        }

        function showDisambig(paths) {
            var container = document.getElementById('disambigOptions');
            while (container.firstChild) container.removeChild(container.firstChild);

            paths.forEach(function(p) {
                var btn = document.createElement('button');
                btn.className = 'disambig-option';
                btn.textContent = p;
                btn.addEventListener('click', function() {
                    document.getElementById('disambig').style.display = 'none';
                    handleFullPath(p);
                });
                container.appendChild(btn);
            });

            document.getElementById('disambig').style.display = 'block';
        }

        function handleFullPath(path) {
            currentPath = path;
            dropZone.classList.add('has-path');
            document.getElementById('dropIcon').textContent = '\u2705';
            document.getElementById('dropText').textContent = 'Dossier selectionne';
            document.getElementById('dropHint').textContent = 'Glisse un autre dossier pour changer';
            var pathEl = document.getElementById('currentPath');
            pathEl.textContent = path;
            pathEl.style.display = 'block';
            scanFolder();
        }

        function createTextCell(text, className) {
            var td = document.createElement('td');
            td.textContent = text;
            if (className) td.className = className;
            return td;
        }

        function scanFolder() {
            if (!currentPath) return;
            document.getElementById('loading').style.display = 'block';
            document.getElementById('preview').style.display = 'none';
            document.getElementById('actions').style.display = 'none';
            document.getElementById('result').style.display = 'none';

            window.pywebview.api.scan(currentPath).then(function(data) {
                document.getElementById('loading').style.display = 'none';
                if (data.error) {
                    showResult('error', 'Erreur', data.error);
                    return;
                }
                scannedFiles = data.files;
                renderPreview(data);
            }).catch(function() {
                document.getElementById('loading').style.display = 'none';
                showResult('error', 'Erreur', 'Erreur lors du scan');
            });
        }

        function renderPreview(data) {
            var tbody = document.getElementById('previewBody');
            while (tbody.firstChild) tbody.removeChild(tbody.firstChild);
            var currentFolder = '';

            data.files.forEach(function(file) {
                if (file.folder !== currentFolder) {
                    currentFolder = file.folder;
                    var headerRow = document.createElement('tr');
                    headerRow.className = 'folder-header';
                    var headerCell = document.createElement('td');
                    headerCell.setAttribute('colspan', '3');
                    headerCell.textContent = '\uD83D\uDCC1 ' + file.folder;
                    headerRow.appendChild(headerCell);
                    tbody.appendChild(headerRow);
                }
                var row = document.createElement('tr');
                row.appendChild(createTextCell(file.original, 'original-name'));
                row.appendChild(createTextCell('\u2192', 'arrow'));
                row.appendChild(createTextCell(file.new_name, 'new-name'));
                tbody.appendChild(row);
            });

            document.getElementById('previewCount').textContent = data.total + ' fichiers trouves';
            document.getElementById('preview').style.display = 'block';
            document.getElementById('actions').style.display = 'block';
        }

        function executeRename() {
            if (!currentPath || scannedFiles.length === 0) return;
            var btn = document.getElementById('renameBtn');
            btn.disabled = true;
            btn.textContent = 'En cours...';

            window.pywebview.api.rename(currentPath).then(function(data) {
                if (data.error) {
                    showResult('error', 'Erreur', data.error);
                } else {
                    var msg = data.renamed + ' fichiers renommes avec succes.';
                    if (data.errors && data.errors.length > 0) {
                        msg += ' (' + data.errors.length + ' erreurs)';
                    }
                    showResult('success', 'Termine !', msg);
                    document.getElementById('preview').style.display = 'none';
                    document.getElementById('actions').style.display = 'none';
                }
                btn.disabled = false;
                btn.textContent = 'Renommer les fichiers';
            }).catch(function() {
                showResult('error', 'Erreur', 'Erreur lors du renommage');
                btn.disabled = false;
                btn.textContent = 'Renommer les fichiers';
            });
        }

        function showResult(type, title, message) {
            var el = document.getElementById('result');
            el.className = 'result ' + type;
            el.style.display = 'block';
            document.getElementById('resultTitle').textContent = title;
            document.getElementById('resultMessage').textContent = message;
        }

        // Version et mises a jour
        window.addEventListener('pywebviewready', function() {
            window.pywebview.api.get_version().then(function(data) {
                document.getElementById('versionLabel').textContent = 'v' + data.version;
            });
        });

        function checkUpdate() {
            var msg = document.getElementById('updateMsg');
            msg.style.display = 'block';
            msg.className = 'update-msg';
            msg.textContent = 'Verification...';

            window.pywebview.api.check_update().then(function(data) {
                if (data.error) {
                    msg.className = 'update-msg error';
                    msg.textContent = data.error;
                    return;
                }

                if (data.update_available) {
                    msg.className = 'update-msg available';
                    msg.textContent = 'Nouvelle version ' + data.remote_version + ' disponible !';

                    var updateBtn = document.createElement('button');
                    updateBtn.textContent = ' Installer la mise a jour';
                    updateBtn.style.cssText = 'background:#4ecca3;color:#000;border:none;padding:4px 10px;border-radius:4px;margin-left:8px;cursor:pointer;font-size:11px;font-weight:600;';
                    updateBtn.addEventListener('click', function() {
                        doUpdate();
                    });
                    msg.appendChild(updateBtn);
                } else {
                    msg.className = 'update-msg uptodate';
                    msg.textContent = 'Vous etes a jour (v' + data.local_version + ')';
                }
            }).catch(function() {
                msg.className = 'update-msg error';
                msg.textContent = 'Erreur de connexion';
            });
        }

        function doUpdate() {
            var msg = document.getElementById('updateMsg');
            msg.className = 'update-msg';
            msg.textContent = 'Mise a jour en cours...';

            window.pywebview.api.do_update().then(function(data) {
                if (data.error) {
                    msg.className = 'update-msg error';
                    msg.textContent = data.error;
                } else {
                    msg.className = 'update-msg available';
                    msg.textContent = data.message;
                }
            }).catch(function() {
                msg.className = 'update-msg error';
                msg.textContent = 'Erreur lors de la mise a jour';
            });
        }
    </script>
</body>
</html>
"""

if __name__ == "__main__":
    api = Api()
    window = webview.create_window(
        "RodeCaster Rename",
        html=HTML,
        js_api=api,
        width=780,
        height=700,
        resizable=True,
    )
    webview.start(debug=False)
