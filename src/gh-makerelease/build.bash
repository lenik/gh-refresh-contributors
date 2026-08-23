# Orchestrate project build (debian / vsix / nodejs) and optional RPM.

function build_project() {
    local type="$1"
    local projectdir="$2"

    case "$type" in
        debian)
            _log1 "Building debian package"
            build_debian_package "$projectdir"
            ;;
        vsix|nodejs)
            build_nodejs_package "$type"
            ;;
        *)
            quit "Unknown project type: $type"
            ;;
    esac
}

# Build or reuse artifacts into the building context.
function step_build() {
    local need_build=1
    if [ "$opt_upload" == 1 ] && have_build_artifacts \
            "$ctx_project_type" "$ctx_projectdir" "$ctx_version" "$ctx_pkgname" "$ctx_builddir"; then
        _log1 "Reusing existing build artifacts (--upload)"
        need_build=0
    fi

    if [ "$need_build" == 1 ]; then
        if ! build_project "$ctx_project_type" "$ctx_projectdir"; then
            quit "Build failed."
        fi
        if ! build_dist_rpm "$ctx_projectdir"; then
            quit "RPM/dist build failed."
        fi
    fi
}
