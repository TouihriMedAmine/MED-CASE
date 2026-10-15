#!/usr/bin/env bash
# Prepare a blank Mac for MED CASE: Python 3.12, Node.js 24, Ollama, models, app.
set -Eeuo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

if [ "$(uname -s)" != "Darwin" ]; then
  printf 'Ce script est reserve a macOS. Sous Linux : bash setup.sh. Sous Windows : setup.bat\n' >&2
  exit 1
fi

PY_VERSION="3.12.10"
NODE_VERSION="24.22.0"
OLLAMA_MODEL="qwen3:4b"
OLLAMA_EMBED="nomic-embed-text"
PBS_TAG="20261013"
PBS_PY="3.12.15"
PY_FRAMEWORK="/Library/Frameworks/Python.framework/Versions/3.12/bin"
export PATH="/usr/local/bin:/opt/homebrew/bin:${PY_FRAMEWORK}:${HOME}/.local/bin:${HOME}/.local/medcase-python/bin:${HOME}/.local/node/bin:${PATH}"

step() { printf '\n==> %s\n' "$*"; }
die() {
  trap - ERR
  printf '\nErreur : %s\n' "$*" >&2
  printf 'Relancez bash setup-mac.sh : les outils deja presents sont conserves.\n' >&2
  exit 1
}
trap 'printf "\nInstallation interrompue. Relancez bash setup-mac.sh : les outils deja presents sont conserves.\n" >&2' ERR

[ -f "$ROOT/backend/requirements.txt" ] || die "setup-mac.sh doit rester a la racine du projet MED CASE."
[ -f "$ROOT/frontend/package-lock.json" ] || die "frontend/package-lock.json est absent."
[ -f "$ROOT/backend/.env.example" ] || die "backend/.env.example est absent."

persist_path() {
  local dir="$1" file line
  line="export PATH=\"${dir}:\$PATH\""
  for file in "${HOME}/.zprofile" "${HOME}/.zshrc" "${HOME}/.bash_profile"; do
    touch "$file"
    if ! grep -F "$dir" "$file" >/dev/null 2>&1; then
      printf '\n%s\n' "$line" >> "$file"
    fi
  done
}

python_ok() {
  [ -n "${1:-}" ] || return 1
  [ -x "$1" ] || return 1
  "$1" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 12) else 1)' >/dev/null 2>&1
}

find_python() {
  local candidate
  PYTHON=""
  for candidate in \
    "${PY_FRAMEWORK}/python3" \
    "${HOME}/.local/medcase-python/bin/python3" \
    "$(command -v python3.12 2>/dev/null || true)" \
    "$(command -v python3 2>/dev/null || true)"
  do
    if python_ok "$candidate"; then
      PYTHON="$candidate"
      return 0
    fi
  done
  return 1
}

install_python_pkg() {
  local pkg
  pkg="$(mktemp -t medcase-python).pkg"
  step "Telechargement de Python ${PY_VERSION}"
  curl -fL --retry 3 --retry-delay 2 -o "$pkg" \
    "https://www.python.org/ftp/python/${PY_VERSION}/python-${PY_VERSION}-macos11.pkg" \
    || return 1
  step "Installation de Python (mot de passe administrateur possible)"
  if sudo installer -pkg "$pkg" -target /; then
    rm -f "$pkg"
    export PATH="${PY_FRAMEWORK}:${PATH}"
    return 0
  fi
  rm -f "$pkg"
  return 1
}

install_python_standalone() {
  local arch url tmp dest
  case "$(uname -m)" in
    arm64) arch="aarch64" ;;
    x86_64) arch="x86_64" ;;
    *) die "Architecture non prise en charge pour Python : $(uname -m)" ;;
  esac
  url="https://github.com/astral-sh/python-build-standalone/releases/download/${PBS_TAG}/cpython-${PBS_PY}+${PBS_TAG}-${arch}-apple-darwin-install_only.tar.gz"
  step "Python ${PBS_PY} dans le dossier personnel"
  tmp="$(mktemp -t medcase-python-tar)"
  dest="${HOME}/.local/medcase-python"
  curl -fL --retry 3 --retry-delay 2 -o "$tmp" "$url"
  rm -rf "$dest"
  mkdir -p "$dest"
  tar -xzf "$tmp" -C "$dest" --strip-components=1
  rm -f "$tmp"
  persist_path "${dest}/bin"
  export PATH="${dest}/bin:${PATH}"
}

ensure_python() {
  if find_python; then
    step "Python deja present : ${PYTHON}"
    return 0
  fi
  install_python_pkg || install_python_standalone
  find_python || die "Python 3.12 est introuvable apres installation."
  step "Python installe : ${PYTHON}"
}

node_ok() {
  command -v node >/dev/null 2>&1 || return 1
  node -e 'const major = Number(process.versions.node.split(".")[0]); process.exit(major >= 20 ? 0 : 1)' >/dev/null 2>&1
}

install_node_pkg() {
  local pkg
  pkg="$(mktemp -t medcase-node).pkg"
  step "Telechargement de Node.js ${NODE_VERSION}"
  curl -fL --retry 3 --retry-delay 2 -o "$pkg" \
    "https://nodejs.org/dist/v${NODE_VERSION}/node-v${NODE_VERSION}.pkg" \
    || return 1
  step "Installation de Node.js (mot de passe administrateur possible)"
  if sudo installer -pkg "$pkg" -target /; then
    rm -f "$pkg"
    hash -r || true
    return 0
  fi
  rm -f "$pkg"
  return 1
}

install_node_tarball() {
  local arch archive dest
  case "$(uname -m)" in
    arm64) arch="arm64" ;;
    x86_64) arch="x64" ;;
    *) die "Architecture non prise en charge pour Node.js : $(uname -m)" ;;
  esac
  archive="$(mktemp -t medcase-node-tar)"
  dest="${HOME}/.local/node"
  step "Node.js ${NODE_VERSION} dans le dossier personnel"
  curl -fL --retry 3 --retry-delay 2 -o "$archive" \
    "https://nodejs.org/dist/v${NODE_VERSION}/node-v${NODE_VERSION}-darwin-${arch}.tar.gz"
  rm -rf "$dest"
  mkdir -p "$dest"
  tar -xzf "$archive" -C "$dest" --strip-components=1
  rm -f "$archive"
  persist_path "${dest}/bin"
  export PATH="${dest}/bin:${PATH}"
  hash -r || true
}

ensure_node() {
  if node_ok; then
    step "Node.js deja present : $(command -v node) ($(node -v))"
    return 0
  fi
  install_node_pkg || install_node_tarball
  node_ok || die "Node.js ${NODE_VERSION} est introuvable apres installation."
  step "Node.js installe : $(command -v node) ($(node -v))"
}

find_ollama_app() {
  if [ -d /Applications/Ollama.app ]; then
    OLLAMA_APP="/Applications/Ollama.app"
    return 0
  fi
  if [ -d "${HOME}/Applications/Ollama.app" ]; then
    OLLAMA_APP="${HOME}/Applications/Ollama.app"
    return 0
  fi
  return 1
}

find_ollama_bin() {
  OLLAMA_BIN=""
  if command -v ollama >/dev/null 2>&1; then
    OLLAMA_BIN="$(command -v ollama)"
    return 0
  fi
  if [ -n "${OLLAMA_APP:-}" ] && [ -x "${OLLAMA_APP}/Contents/Resources/ollama" ]; then
    OLLAMA_BIN="${OLLAMA_APP}/Contents/Resources/ollama"
    return 0
  fi
  return 1
}

install_ollama() {
  local zip dest
  zip="$(mktemp -t medcase-ollama).zip"
  dest="$(mktemp -d -t medcase-ollama)"
  step "Telechargement d'Ollama"
  curl -fL --retry 3 --retry-delay 2 -o "$zip" "https://ollama.com/download/Ollama-darwin.zip"
  ditto -xk "$zip" "$dest"
  rm -f "$zip"
  [ -d "${dest}/Ollama.app" ] || die "L'archive Ollama ne contient pas Ollama.app."
  if sudo mkdir -p /Applications && sudo rm -rf /Applications/Ollama.app && sudo ditto "${dest}/Ollama.app" /Applications/Ollama.app; then
    OLLAMA_APP="/Applications/Ollama.app"
  else
    mkdir -p "${HOME}/Applications"
    rm -rf "${HOME}/Applications/Ollama.app"
    ditto "${dest}/Ollama.app" "${HOME}/Applications/Ollama.app"
    OLLAMA_APP="${HOME}/Applications/Ollama.app"
  fi
  rm -rf "$dest"
  find_ollama_bin || die "Le programme ollama est introuvable dans l'application."
  mkdir -p "${HOME}/.local/bin"
  ln -sfn "$OLLAMA_BIN" "${HOME}/.local/bin/ollama"
  persist_path "${HOME}/.local/bin"
  export PATH="${HOME}/.local/bin:${PATH}"
}

wait_ollama() {
  local i
  i=0
  while [ "$i" -lt 30 ]; do
    if curl -fsS "http://127.0.0.1:11434/api/tags" >/dev/null 2>&1; then
      return 0
    fi
    i=$((i + 1))
    sleep 2
  done
  return 1
}

ensure_ollama() {
  find_ollama_app || true
  if ! find_ollama_bin; then
    install_ollama
  else
    step "Ollama deja present : ${OLLAMA_BIN}"
  fi
  if ! curl -fsS "http://127.0.0.1:11434/api/tags" >/dev/null 2>&1; then
    if [ -n "${OLLAMA_APP:-}" ]; then
      step "Ouverture d'Ollama"
      open "$OLLAMA_APP" || true
    fi
  fi
  if ! wait_ollama; then
    step "Demarrage d'Ollama en arriere-plan"
    nohup "$OLLAMA_BIN" serve >"${HOME}/medcase-ollama.log" 2>&1 &
    wait_ollama || die "Ollama ne repond pas sur http://127.0.0.1:11434."
  fi
}

pull_models() {
  step "Telechargement du modele ${OLLAMA_MODEL}"
  "$OLLAMA_BIN" pull "$OLLAMA_MODEL"
  step "Telechargement du modele ${OLLAMA_EMBED}"
  "$OLLAMA_BIN" pull "$OLLAMA_EMBED"
}

setup_project() {
  if ! "$PYTHON" -c "import venv, ensurepip" >/dev/null 2>&1; then
    die "Le module venv est absent pour ${PYTHON}."
  fi
  if [ ! -x "$ROOT/backend/.venv/bin/python" ]; then
    step "Creation de l'environnement Python"
    "$PYTHON" -m venv "$ROOT/backend/.venv"
  fi
  step "Paquets Python"
  "$ROOT/backend/.venv/bin/python" -m pip install --upgrade pip
  "$ROOT/backend/.venv/bin/python" -m pip install -r "$ROOT/backend/requirements.txt"
  if [ ! -f "$ROOT/backend/.env" ]; then
    cp "$ROOT/backend/.env.example" "$ROOT/backend/.env"
  fi
  step "Migrations et comptes de demonstration"
  "$ROOT/backend/.venv/bin/python" "$ROOT/backend/manage.py" migrate --noinput
  "$ROOT/backend/.venv/bin/python" "$ROOT/backend/manage.py" seed
  step "Paquets npm"
  npm ci --prefix "$ROOT/frontend"
}

printf "\nMED CASE - preparation d'un Mac\n"
printf 'Python %s, Node.js %s, Ollama, modeles %s et %s.\n' "$PY_VERSION" "$NODE_VERSION" "$OLLAMA_MODEL" "$OLLAMA_EMBED"
printf 'Les modeles occupent plusieurs gigaoctets.\n'

ensure_python
ensure_node
ensure_ollama
setup_project
pull_models

printf '\nInstallation terminee.\n\n'
printf 'Backend :\n'
printf '  backend/.venv/bin/python backend/manage.py runserver\n'
printf 'Frontend, dans un second terminal :\n'
printf '  npm run dev --prefix frontend\n'
printf 'Application : http://localhost:5173\n'
printf 'Verification IA :\n'
printf '  backend/.venv/bin/python backend/manage.py check_ai\n'
