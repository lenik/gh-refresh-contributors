# VSIX / Node.js package build (pnpm package).

function build_nodejs_package() {
    local type="$1"
    if [ "$opt_docker" == 1 ]; then
        quit "Docker/build4 (-d/-s) is only supported for debian projects."
    fi
    case "$type" in
        vsix)
            _log1 "Building vsix package"
            run pnpm package
            ;;
        nodejs)
            _log1 "Building nodejs package"
            run pnpm package
            ;;
        *)
            quit "build_nodejs_package: unexpected type $type"
            ;;
    esac
}
