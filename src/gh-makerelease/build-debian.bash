# Local or dockerized Debian package build.

function build_debian_package() {
    local projectdir="$1"
    if [ "$opt_docker" == 1 ]; then
        if [ -n "$opt_docker_server" ]; then
            build4_debian_remote "$projectdir"
        else
            build4_debian "$projectdir"
        fi
    else
        if command -v debuild &>/dev/null; then
            run debuild           "${dpkg_buildopts[@]}"
        else
            run dpkg-buildpackage "${dpkg_buildopts[@]}"
        fi
    fi
}
