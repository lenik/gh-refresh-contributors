# Debian package build via build4 (local Docker or remote SSH).

function prepare_build4_image() {
    local src="$1"
    local name tag dst
    if [[ "$src" == *:* ]]; then
        name="${src%:*}"
        tag="${src##*:}"
    else
        name="$src"
        tag=latest
    fi
    dst="${name}:${tag}-build4"

    _log1 "Preparing build4 image $dst from $src"
    docker pull "$src" >&2 || true
    # Interactive ENTRYPOINT ["/bin/bash","-i"] breaks build4's sh -c / argv form.
    if ! printf 'FROM %s\nENTRYPOINT []\n' "$src" | docker build -t "$dst" - >&2; then
        quit "Could not prepare build4 image from $src"
    fi
    printf '%s\n' "$dst"
}

# build4 mounts cwd at -w; cd to package parent and run from /workspace/<name>
# so debuild can write sibling .deb/.dsc next to the package dir.
function build4_debian() {
    local projectdir="$1"
    local parent name opts_q target build_cmd
    parent=$(dirname "$projectdir")
    name=$(basename "$projectdir")
    printf -v opts_q '%q ' "${dpkg_buildopts[@]}"

    command -v build4 &>/dev/null || quit "build4 not found (required for -d/--docker)."
    command -v docker &>/dev/null || quit "docker not found (required for -d/--docker)."

    target=$(prepare_build4_image "$opt_base_image")
    _log1 "build4 target=$target (from $opt_base_image) package=$name"

    build_cmd=$(cat <<EOF
bash -lc $(printf %q "set -euo pipefail
cd $(printf %q "$name")
if ! command -v debuild >/dev/null 2>&1 && ! command -v dpkg-buildpackage >/dev/null 2>&1; then
  export DEBIAN_FRONTEND=noninteractive
  apt-get update -qq
  apt-get install -y -qq --no-install-recommends build-essential debhelper devscripts dpkg-dev fakeroot
fi
if command -v mk-build-deps >/dev/null 2>&1 && [ -f debian/control ]; then
  mk-build-deps -i -r -t 'apt-get -y --no-install-recommends' || true
fi
if command -v debuild >/dev/null 2>&1; then
  debuild ${opts_q}
else
  dpkg-buildpackage ${opts_q}
fi")
EOF
)

    (
        cd "$parent" || exit 1
        run build4 -t "$target" -w /workspace -- "$build_cmd"
    )
}

function build4_debian_remote() {
    local projectdir="$1"
    local server="$opt_docker_server"
    local parent name remote_root remote_parent remote_pkg opts_q
    parent=$(dirname "$projectdir")
    name=$(basename "$projectdir")
    printf -v opts_q '%q ' "${dpkg_buildopts[@]}"

    _log1 "build4 remote ssh=$server base-image=$opt_base_image"
    command -v rsync &>/dev/null || quit "rsync not found (required for -s/--docker-server)."

    remote_root=$(ssh -o BatchMode=yes "$server" 'mktemp -d /tmp/gh-makerelease-XXXXXX') \
        || quit "Could not create remote temp dir on $server."
    remote_parent="$remote_root/work"
    remote_pkg="$remote_parent/$name"

    _log1 "Remote workdir: $server:$remote_pkg"
    ssh -o BatchMode=yes "$server" "mkdir -p $(printf %q "$remote_pkg")"
    run rsync -a --delete \
        --exclude '.git/modules/' \
        "$projectdir"/ "$server:$remote_pkg"/

    local build_inner build_cmd remote_script
    build_inner=$(cat <<INNER
set -euo pipefail
cd $(printf %q "$name")
if ! command -v debuild >/dev/null 2>&1 && ! command -v dpkg-buildpackage >/dev/null 2>&1; then
  export DEBIAN_FRONTEND=noninteractive
  apt-get update -qq
  apt-get install -y -qq --no-install-recommends build-essential debhelper devscripts dpkg-dev fakeroot
fi
if command -v mk-build-deps >/dev/null 2>&1 && [ -f debian/control ]; then
  mk-build-deps -i -r -t 'apt-get -y --no-install-recommends' || true
fi
if command -v debuild >/dev/null 2>&1; then
  debuild ${opts_q}
else
  dpkg-buildpackage ${opts_q}
fi
INNER
)
    build_cmd="bash -lc $(printf %q "$build_inner")"

    remote_script=$(cat <<EOF
set -euo pipefail
command -v build4 >/dev/null || { echo "build4 not found on ${server}" >&2; exit 1; }
command -v docker >/dev/null || { echo "docker not found on ${server}" >&2; exit 1; }
docker pull $(printf %q "$opt_base_image") || true
src=$(printf %q "$opt_base_image")
if [[ "\$src" == *:* ]]; then
  dst="\${src%:*}:\${src##*:}-build4"
else
  dst="\${src}:latest-build4"
fi
printf 'FROM %s\\nENTRYPOINT []\\n' "\$src" | docker build -t "\$dst" -
cd $(printf %q "$remote_parent")
build4 -t "\$dst" -w /workspace -- $(printf %q "$build_cmd")
EOF
)
    if ! ssh -o BatchMode=yes "$server" "bash -s" <<<"$remote_script"; then
        ssh -o BatchMode=yes "$server" "rm -rf $(printf %q "$remote_root")" >/dev/null 2>&1 || true
        quit "Remote build4 failed on $server."
    fi

    run rsync -a \
        --include="${name}_*.deb" \
        --include="${name}-*_*.deb" \
        --include="${name}_*.dsc" \
        --include="${name}_*.changes" \
        --include="${name}_*.buildinfo" \
        --include="${name}_*.tar.*" \
        --include="${name}_*.orig.tar.*" \
        --include="${name}_*.debian.tar.*" \
        --exclude='*' \
        "$server:$remote_parent"/ "$parent"/

    ssh -o BatchMode=yes "$server" "rm -rf $(printf %q "$remote_root")" >/dev/null 2>&1 || true
}
