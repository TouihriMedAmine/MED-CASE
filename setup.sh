#!/usr/bin/env bash
# Prepare a blank Linux machine for MED CASE: Python 3.12, Node.js 24, Ollama, models, app.
set -Eeuo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

if [ "$(uname -s)" = "Darwin" ]; then
  printf 'Sur macOS, lancez : bash setup-mac.sh\n' >&2
  exit 1
fi

PY_MIN="3.12"
NODE_VERSION="24.22.0"
OLLAMA_MODEL="qwen3:4b"
OLLAMA_EMBED="nomic-embed-text"
PBS_TAG="20261013"
PBS_PY="3.12.15"
export DEBIAN_FRONTEND=noninteractive
export PATH="/usr/local/bin:${HOME}/.local/medcase-python/bin:${HOME}/.local/node/bin:${PATH}"

step() { printf '\n==> %s\n' "$*"; }
die() {
  trap - ERR
  printf '\nErreur : %s\n' "$*" >&2
  printf 'Relancez bash setup.sh : les outils deja presents sont conserves.\n' >&2
  exit 1
}
trap 'printf "\nInstallation interrompue. Relancez bash setup.sh : les outils deja presents sont conserves.\n" >&2' ERR

[ -f "$ROOT/backend/requirements.txt" ] || die "setup.sh doit rester a la racine du projet MED CASE."
[ -f "$ROOT/frontend/package-lock.json" ] || die "frontend/package-lock.json est absent."
[ -f "$ROOT/backend/.env.example" ] || die "backend/.env.example est absent."

run_root() {
  if [ "$(id -u)" -eq 0 ]; then
    "$@"
  else
    command -v sudo >/dev/null 2>&1 || die "Cette etape demande root, et sudo est absent."
    sudo "$@"
  fi
}

persist_path() {
  local dir="$1" file line
  line="export PATH=\"${dir}:\$PATH\""
  for file in "${HOME}/.profile" "${HOME}/.bashrc"; do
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
    "${HOME}/.local/medcase-python/bin/python3" \
    "$(command -v python3.12 2>/dev/null || true)" \
    "$(command -v python3 2>/dev/null || true)" \
    "$(command -v python 2>/dev/null || true)"
  do
    if python_ok "$candidate"; then
      PYTHON="$candidate"
      return 0
    fi
  done
  return 1
}

install_download_tools() {
  if command -v curl >/dev/null 2>&1 && command -v tar >/dev/null 2>&1 && command -v xz >/dev/null 2>&1; then
    return 0
  fi
  step "Outils de telechargement (curl, tar, xz)"
  if command -v apt-get >/dev/null 2>&1; then
    run_root apt-get update
    run_root apt-get install -y curl ca-certificates tar xz-utils
  elif command -v dnf >/dev/null 2>&1; then
    run_root dnf install -y curl ca-certificates tar xz
  elif command -v yum >/dev/null 2>&1; then
    run_root yum install -y curl ca-certificates tar xz
  elif command -v pacman >/dev/null 2>&1; then
    run_root pacman -Sy --noconfirm curl ca-certificates tar xz
  elif command -v zypper >/dev/null 2>&1; then
    run_root zypper --non-interactive install curl ca-certificates tar xz
  elif command -v apk >/dev/null 2>&1; then
    run_root apk add --no-cache curl ca-certificates tar xz
  else
    die "Installez curl, tar et xz, puis relancez le script."
  fi
}

try_distro_python() {
  step "Python ${PY_MIN} via le gestionnaire de paquets"
  if command -v apt-get >/dev/null 2>&1; then
    run_root apt-get update
    run_root apt-get install -y python3.12 python3.12-venv || true
    if ! command -v python3.12 >/dev/null 2>&1 && [ -r /etc/os-release ]; then
      # shellcheck disable=SC1091
      . /etc/os-release
      case "${ID:-} ${ID_LIKE:-}" in
        *ubuntu*)
          run_root apt-get install -y software-properties-common || true
          run_root add-apt-repository -y ppa:deadsnakes/ppa || true
          run_root apt-get update || true
          run_root apt-get install -y python3.12 python3.12-venv || true
          ;;
      esac
    fi
  elif command -v dnf >/dev/null 2>&1; then
    run_root dnf install -y python3.12 || true
  elif command -v yum >/dev/null 2>&1; then
    run_root yum install -y python3.12 || true
  elif command -v pacman >/dev/null 2>&1; then
    run_root pacman -Sy --noconfirm python python-pip || true
  elif command -v zypper >/dev/null 2>&1; then
    run_root zypper --non-interactive install python312 || run_root zypper --non-interactive install python3 || true
  elif command -v apk >/dev/null 2>&1; then
    run_root apk add --no-cache python3 py3-pip || true
  fi
}

install_standalone_python() {
  local arch libc url tmp dest
  case "$(uname -m)" in
    x86_64) arch="x86_64" ;;
    aarch64|arm64) arch="aarch64" ;;
    *) die "Architecture non prise en charge pour Python : $(uname -m)" ;;
  esac
  libc="gnu"
  if [ -f /etc/alpine-release ]; then
    libc="musl"
  fi
  url="https://github.com/astral-sh/python-build-standalone/releases/download/${PBS_TAG}/cpython-${PBS_PY}+${PBS_TAG}-${arch}-unknown-linux-${libc}-install_only.tar.gz"
  step "Python ${PBS_PY} autonome"
  install_download_tools
  tmp="$(mktemp)"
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
  try_distro_python || true
  if ! find_python; then
    install_standalone_python
    find_python || die "Python ${PY_MIN} est introuvable apres installation."
  fi
  step "Python installe : ${PYTHON}"
}

ensure_venv_module() {
  if "$PYTHON" -c "import venv, ensurepip" >/dev/null 2>&1; then
    return 0
  fi
  local minor
  minor="$("$PYTHON" -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')"
  step "Module venv pour Python ${minor}"
  if command -v apt-get >/dev/null 2>&1; then
    run_root apt-get install -y "python${minor}-venv" || run_root apt-get install -y python3-venv
  elif command -v dnf >/dev/null 2>&1; then
    run_root dnf install -y "python${minor}" || true
  elif command -v apk >/dev/null 2>&1; then
    run_root apk add --no-cache py3-virtualenv || true
  fi
  "$PYTHON" -c "import venv, ensurepip" >/dev/null 2>&1 || die "Le module venv est absent pour ${PYTHON}."
}

node_ok() {
  command -v node >/dev/null 2>&1 || return 1
  node -e 'const major = Number(process.versions.node.split(".")[0]); process.exit(major >= 20 ? 0 : 1)' >/dev/null 2>&1
}

install_node() {
  local arch archive dest
  case "$(uname -m)" in
    x86_64) arch="x64" ;;
    aarch64|arm64) arch="arm64" ;;
    *) die "Architecture non prise en charge pour Node.js : $(uname -m)" ;;
  esac
  install_download_tools
  archive="$(mktemp)"
  curl -fL --retry 3 --retry-delay 2 -o "$archive" \
    "https://nodejs.org/dist/v${NODE_VERSION}/node-v${NODE_VERSION}-linux-${arch}.tar.xz"
  if [ "$(id -u)" -eq 0 ] || command -v sudo >/dev/null 2>&1; then
    dest="/usr/local"
    run_root tar -xJf "$archive" -C "$dest" --strip-components=1
  else
    dest="${HOME}/.local/node"
    mkdir -p "$dest"
    tar -xJf "$archive" -C "$dest" --strip-components=1
    persist_path "${dest}/bin"
    export PATH="${dest}/bin:${PATH}"
  fi
  rm -f "$archive"
  hash -r || true
}

ensure_node() {
  if node_ok; then
    step "Node.js deja present : $(command -v node) ($(node -v))"
    return 0
  fi
  step "Installation de Node.js ${NODE_VERSION}"
  install_node
  node_ok || die "Node.js ${NODE_VERSION} est introuvable apres installation."
  step "Node.js installe : $(command -v node) ($(node -v))"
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
  if ! command -v ollama >/dev/null 2>&1; then
    if [ -x /usr/local/bin/ollama ]; then
      export PATH="/usr/local/bin:${PATH}"
    elif [ -x /usr/bin/ollama ]; then
      export PATH="/usr/bin:${PATH}"
    fi
  fi
  if command -v ollama >/dev/null 2>&1; then
    step "Ollama deja present : $(command -v ollama)"
  else
    step "Installation d'Ollama"
    install_download_tools
    curl -fsSL https://ollama.com/install.sh | sh
    hash -r || true
    command -v ollama >/dev/null 2>&1 || die "Ollama est introuvable apres installation."
  fi
  if ! curl -fsS "http://127.0.0.1:11434/api/tags" >/dev/null 2>&1; then
    if command -v systemctl >/dev/null 2>&1; then
      run_root systemctl enable --now ollama || true
    fi
  fi
  if ! wait_ollama; then
    step "Demarrage d'Ollama en arriere-plan"
    nohup ollama serve >"${HOME}/medcase-ollama.log" 2>&1 &
    wait_ollama || die "Ollama ne repond pas sur http://127.0.0.1:11434."
  fi
}

pull_models() {
  step "Telechargement du modele ${OLLAMA_MODEL}"
  ollama pull "$OLLAMA_MODEL"
  step "Telechargement du modele ${OLLAMA_EMBED}"
  ollama pull "$OLLAMA_EMBED"
}

setup_project() {
  ensure_venv_module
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

printf "\nMED CASE - preparation d'une machine Linux\n"
printf 'Python %s, Node.js %s, Ollama, modeles %s et %s.\n' "$PY_MIN" "$NODE_VERSION" "$OLLAMA_MODEL" "$OLLAMA_EMBED"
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
