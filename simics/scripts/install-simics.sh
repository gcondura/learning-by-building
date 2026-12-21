#!/usr/bin/env bash
# © 2026 Cristian Condurache
#
# Download and install the public Intel Simics simulator release on a Linux host.
#
# The script asks Intel's download service which files belong to a release,
# downloads the package manager and the package bundle, verifies their SHA384
# checksums, installs the bundle, and confirms that Simics Base was installed.
# With --setup-project it also runs project-setup for this Simics project.
#
# Downloading or installing Simics means accepting Intel's license agreement:
#   https://www.intel.com/content/dam/develop/external/us/en/documents/isim-tools-license-agreement.pdf
# The script refuses to run without --accept-license.

set -euo pipefail

PRODUCT_ID="256660e5-a404-4390-b436-f64324d94959"
API="https://lemcenter.intel.com/api/lemservice/getNewIRC2DownloadRecordByProductId?id=${PRODUCT_ID}"
LICENSE_URL="https://www.intel.com/content/dam/develop/external/us/en/documents/isim-tools-license-agreement.pdf"
TESTED_RELEASE="2026.42"

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname -- "$SCRIPT_DIR")"

release="$TESTED_RELEASE"
install_dir="${SIMICS_INSTALL_DIR:-/opt/simics}"
download_dir="${SIMICS_DOWNLOAD_DIR:-${XDG_CACHE_HOME:-$HOME/.cache}/simics-downloads}"
accept_license=no
setup_project=no
list_only=no

usage() {
    cat <<EOF
Usage: $(basename "$0") --accept-license [options]

Download, verify, and install the public Intel Simics simulator.

Options:
  --accept-license      Confirm that you have read and accept Intel's license:
                        $LICENSE_URL
  --release VERSION     Release to install, such as $TESTED_RELEASE, or "latest"
                        (default: $TESTED_RELEASE, the release this project was tested with)
  --install-dir DIR     Installation directory (default: $install_dir; env SIMICS_INSTALL_DIR)
  --download-dir DIR    Download cache (default: $download_dir; env SIMICS_DOWNLOAD_DIR)
  --setup-project       Also run project-setup for $PROJECT_DIR
  --list                List the available releases and exit
  -h, --help            Show this help

Example:
  $(basename "$0") --accept-license --install-dir "\$HOME/simics" --setup-project
EOF
}

die() { echo "error: $*" >&2; exit 1; }
note() { echo "==> $*"; }

while [ $# -gt 0 ]; do
    case "$1" in
        --accept-license) accept_license=yes ;;
        --release) release="${2:?--release needs a value}"; shift ;;
        --install-dir) install_dir="${2:?--install-dir needs a value}"; shift ;;
        --download-dir) download_dir="${2:?--download-dir needs a value}"; shift ;;
        --setup-project) setup_project=yes ;;
        --list) list_only=yes ;;
        -h|--help) usage; exit 0 ;;
        *) usage >&2; die "unknown option: $1" ;;
    esac
    shift
done

check_host() {
    local missing=()
    for tool in curl tar sha384sum python3 make gcc; do
        command -v "$tool" >/dev/null 2>&1 || missing+=("$tool")
    done
    [ ${#missing[@]} -eq 0 ] || die "missing host tools: ${missing[*]}
Install them on Ubuntu or Debian with:
  sudo apt install build-essential cmake curl python3 python3-venv"
    python3 -c 'import sys; sys.exit(sys.version_info < (3, 10))' \
        || die "Python 3.10 or later is required; found $(python3 --version 2>&1)"
    python3 -c 'import venv, ensurepip' 2>/dev/null \
        || die "the Python venv module is missing; install it with: sudo apt install python3-venv"
}

# Print "name<TAB>sha384<TAB>url" for the Linux files of one release, or the
# release list with --list. Reads the download service's JSON on stdin.
parse_release() {
    python3 -I -c '
import json, sys
mode, wanted = sys.argv[1], sys.argv[2]
data = json.load(sys.stdin)["downloads"]["downloads"]
files = [f for build in data["productVersionsBuilds"] for f in build["files"]
         if f.get("status") == "Published"]
releases = sorted({f["buildVersion"] for f in files},
                  key=lambda v: [int(x) for x in v.split(".")], reverse=True)
if mode == "list":
    print("\n".join(releases))
    sys.exit(0)
if wanted == "latest":
    wanted = releases[0]
chosen = [f for f in files if f["buildVersion"] == wanted and "linux64" in f["name"]]
names = sorted(f["name"] for f in chosen)
available = ", ".join(releases)
if len(chosen) != 2 or not any(n.endswith(".tar.gz") for n in names) or not any(n.endswith(".ispm") for n in names):
    sys.exit(f"error: release {wanted} has no Linux package manager and bundle; available: {available}")
for f in sorted(chosen, key=lambda f: f["name"].endswith(".ispm")):
    print(f["name"], f["checkSumSha384"], f["url"], sep="\t")
' "$1" "$2"
}

fetch_release_info() {
    curl -fsS --retry 3 -H 'Accept: application/json' "$API" \
        || die "could not reach Intel's download service at lemcenter.intel.com"
}

download_verified() {
    local name="$1" sha="$2" url="$3" target="$download_dir/$1"
    if [ -f "$target" ] && echo "$sha  $target" | sha384sum --check --status; then
        note "Using cached $name (checksum verified)"
        return
    fi
    note "Downloading $name"
    curl -fL --retry 3 --progress-bar -o "$target.part" "$url" \
        || die "download failed: $url"
    echo "$sha  $target.part" | sha384sum --check --status \
        || { rm -f "$target.part"; die "SHA384 mismatch for $name; the file was deleted"; }
    mv "$target.part" "$target"
    note "Verified SHA384 of $name"
}

# The Simics Base version inside a bundle, from the bundle's manifest.
bundle_base_version() {
    local manifest
    manifest="$(tar -tf "$1" | grep -m1 '\.smf$')" || die "no manifest found in $1"
    tar -xOf "$1" "$manifest" | python3 -I -c '
import re, sys
match = re.search(r"^\s*1000:\s*\n\s*version:\s*(\S+)", sys.stdin.read(), re.M)
sys.exit("no Simics Base (package 1000) in the bundle manifest") if not match else print(match.group(1))
'
}

main() {
    check_host

    if [ "$list_only" = yes ]; then
        local json
        json="$(fetch_release_info)"
        parse_release list - <<<"$json"
        return
    fi

    [ "$accept_license" = yes ] || die "read Intel's license agreement and rerun with --accept-license:
  $LICENSE_URL"

    mkdir -p "$download_dir"
    if ! mkdir -p "$install_dir" 2>/dev/null || [ ! -w "$install_dir" ]; then
        die "cannot write to $install_dir; choose another --install-dir or run:
  sudo mkdir -p '$install_dir' && sudo chown \"\$USER\" '$install_dir'"
    fi

    note "Looking up release $release"
    local json info ispm_line bundle_line
    json="$(fetch_release_info)"
    info="$(parse_release files "$release" <<<"$json")" || exit 1
    ispm_line="$(sed -n 1p <<<"$info")"
    bundle_line="$(sed -n 2p <<<"$info")"

    local ispm_name ispm_sha ispm_url bundle_name bundle_sha bundle_url
    IFS=$'\t' read -r ispm_name ispm_sha ispm_url <<<"$ispm_line"
    IFS=$'\t' read -r bundle_name bundle_sha bundle_url <<<"$bundle_line"

    download_verified "$ispm_name" "$ispm_sha" "$ispm_url"
    download_verified "$bundle_name" "$bundle_sha" "$bundle_url"

    local ispm_dir="$download_dir/${ispm_name%-linux64.tar.gz}"
    rm -rf "$ispm_dir"
    tar -xzf "$download_dir/$ispm_name" -C "$download_dir"
    [ -x "$ispm_dir/ispm" ] || die "package manager not found at $ispm_dir/ispm"

    local base_version base_dir
    base_version="$(bundle_base_version "$download_dir/$bundle_name")"
    base_dir="$install_dir/simics-$base_version"

    note "Installing $bundle_name into $install_dir"
    # --non-interactive skips unsigned packages and then exits non-zero, even
    # when everything else installed. Success is judged by Simics Base below.
    set +e
    "$ispm_dir/ispm" packages --install-bundle "$download_dir/$bundle_name" \
        --install-dir "$install_dir" --non-interactive 2>&1 \
        | grep -v -E '^\[=*' | grep -E -i 'fail|error|abort|unsigned' | sed 's/^/    /'
    set -e

    [ -x "$base_dir/bin/project-setup" ] \
        || die "Simics Base $base_version was not installed at $base_dir; see the package manager output above"
    note "Simics Base $base_version is installed at $base_dir"
    echo "    Any package reported above as unsigned was skipped; this project needs only Simics Base."

    if [ "$setup_project" = yes ]; then
        note "Setting up the Simics project in $PROJECT_DIR"
        if [ ! -d "$PROJECT_DIR/.project-properties" ]; then
            "$base_dir/bin/project-setup" --ignore-existing-files --project "$PROJECT_DIR"
        elif [ ! -f "$PROJECT_DIR/.venv/bin/activate" ]; then
            # project-setup creates .venv only for a new project; on an
            # existing one it needs --force to recreate a missing .venv.
            "$base_dir/bin/project-setup" --force --project "$PROJECT_DIR"
        else
            "$base_dir/bin/project-setup" --project "$PROJECT_DIR"
        fi
        [ -f "$PROJECT_DIR/.venv/bin/activate" ] \
            || die "project-setup did not create $PROJECT_DIR/.venv; install python3-venv and rerun"
        cat <<EOF

Next steps:
  cd '$PROJECT_DIR'
  source .venv/bin/activate
  make
  ./bin/test-runner
EOF
    else
        cat <<EOF

Next step: set up the Simics project:
  cd '$PROJECT_DIR'
  '$base_dir/bin/project-setup' --ignore-existing-files --project "\$PWD"
EOF
    fi
}

main
