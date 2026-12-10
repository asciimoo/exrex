#!/usr/bin/env bash
set -euo pipefail

die() { echo "$*" >&2; exit 1; }
[[ $# == 1 ]] || die "Usage: $0 VERSION"
version=$1
tag="v$version"
cd "$(git rev-parse --show-toplevel)"
branch=$(git symbolic-ref --short HEAD) || die "Check out the branch to release."
base=$(git rev-parse HEAD)
git diff --quiet HEAD -- || die "Commit or stash tracked changes before releasing."
git check-ref-format "refs/tags/$tag" || die "Invalid release tag: $tag"
remote_tag=$(git ls-remote --refs origin "refs/tags/$tag")
if [[ -n $remote_tag ]] || git show-ref --verify --quiet "refs/tags/$tag"; then
    die "Release tag $tag already exists."
fi

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
if ! python3 -c 'import build, packaging.version' 2>/dev/null || ! command -v twine >/dev/null; then
    echo "Installing release tools in a temporary virtual environment..."
    python3 -m venv "$work/venv"
    export PATH="$work/venv/bin:$PATH"
    python3 -m pip install build twine
fi
mkdir "$work/src"
git archive "$base" | tar -x -C "$work/src"
(
    cd "$work/src"
    python3 - "$version" <<'PY'
import re
import sys
from pathlib import Path
from packaging.version import Version

version = Version(sys.argv[1])
if str(version) != sys.argv[1] or version.local:
    sys.exit("Use a canonical public PyPI version, e.g. 0.12.1.")
setup = Path("setup.py")
source = setup.read_text(encoding="utf-8")
current = re.search(r"^VERSION = '([^']+)'$", source, re.M)
if not current or version < Version(current[1]):
    sys.exit("Cannot update the version in setup.py to " + str(version))
setup.write_text(source[:current.start(1)] + str(version) + source[current.end(1):], encoding="utf-8")
PY
    python3 tests.py
    python3 -m unittest discover
    python3 -m build --outdir "$work/dist"
    twine check --strict "$work"/dist/*
)

[[ $(git symbolic-ref --short HEAD) == "$branch" && $(git rev-parse HEAD) == "$base" ]] &&
    git diff --quiet "$base" -- || die "The checkout changed during the build. Rerun the release."
cp "$work/src/setup.py" setup.py
if ! git diff --quiet -- setup.py; then
    git commit --only -m "Release exrex $version" -- setup.py
fi
commit=$(git rev-parse HEAD)
git push --dry-run --atomic origin "$commit:refs/heads/$branch" "$commit:refs/tags/$tag"
if ! twine upload "$work"/dist/*; then
    trap - EXIT
    die "Upload failed. Files for $commit are in $work/dist. Check which files PyPI accepted before retrying."
fi
git tag -a "$tag" "$commit" -m "Release exrex $version"
git push --atomic origin "$commit:refs/heads/$branch" "refs/tags/$tag" ||
    die "PyPI upload succeeded. Retry: git push --atomic origin $commit:refs/heads/$branch refs/tags/$tag"
