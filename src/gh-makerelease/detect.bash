# Project type / version / package name detection.

function detect_project_type() {
    local projectdir="$1"

    if [ -f "$projectdir/debian/control" ]; then
        echo "debian"
        return 0
    fi

    if [ -f "$projectdir/package.json" ]; then
        local package_script
        package_script=$(jq -r '.scripts.package // ""' "$projectdir/package.json" 2>/dev/null)
        if [[ "$package_script" == *"vsce package"* ]]; then
            echo "vsix"
            return 0
        fi
    fi

    if [ -f "$projectdir/package.json" ]; then
        echo "nodejs"
        return 0
    fi

    return 1
}

function get_version() {
    local type="$1"
    local projectdir="$2"

    case "$type" in
        debian)
            local changelog="$projectdir/debian/changelog"
            [ -f "$changelog" ] || quit "debian/changelog not found."
            awk -F'[()]' '{print $2; exit}' "$changelog"
            ;;
        vsix|nodejs)
            local pkg_json="$projectdir/package.json"
            [ -f "$pkg_json" ] || quit "package.json not found."
            jq -r '.version // empty' "$pkg_json"
            ;;
    esac
}

function get_package_name() {
    local type="$1"
    local projectdir="$2"

    case "$type" in
        debian)
            local control="$projectdir/debian/control"
            local pkg
            if [ -f "$control" ]; then
                pkg=$(awk -F': ' '/^Source:/ {print $2; exit}' "$control")
            fi
            if [ -z "$pkg" ]; then
                basename "$projectdir"
            else
                echo "$pkg"
            fi
            ;;
        vsix|nodejs)
            jq -r '.name // empty' "$projectdir/package.json"
            ;;
    esac
}

function make_build_dir() {
    local type="$1"
    local projectdir="$2"
    case "$type" in
        debian)
            echo "${projectdir%/*}"
            ;;
        *)
            echo "${projectdir}"
            ;;
    esac
}

function has_rpm_makefile() {
    [ -f "$1/rpm/Makefile" ]
}

# Fill ctx_project_type, ctx_version, ctx_pkgname, ctx_tag, ctx_builddir.
function step_detect() {
    ctx_project_type=$(detect_project_type "$ctx_projectdir")
    [ -n "$ctx_project_type" ] || quit "Could not detect project type (debian/vsix/nodejs)."

    ctx_version=$(get_version "$ctx_project_type" "$ctx_projectdir")
    [ -n "$ctx_version" ] || quit "Could not determine version."

    ctx_pkgname=$(get_package_name "$ctx_project_type" "$ctx_projectdir")
    [ -n "$ctx_pkgname" ] || ctx_pkgname=$(basename "$ctx_projectdir")

    ctx_tag="v${ctx_version}"

    if ! ctx_builddir=$(make_build_dir "$ctx_project_type" "$ctx_projectdir"); then
        quit "Could not determine build directory."
    fi

    _log1 "Project type: $ctx_project_type"
    _log1 "Version: $ctx_version  Package: $ctx_pkgname  Tag: $ctx_tag"
    _log1 "Build directory: $ctx_builddir"
}
