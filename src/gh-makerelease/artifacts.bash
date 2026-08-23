# Locate version-scoped build outputs for install / upload / release.

function find_attachments() {
    local type="$1"
    local projectdir="$2"
    local version="$3"
    local pkg="$4"

    case "$type" in
        vsix)
            local f
            for f in "$projectdir"/${pkg}-${version}.vsix; do
                [ -f "$f" ] && echo "$f"
            done
            ;;
        nodejs)
            local f
            for f in "$projectdir"/${pkg}-${version}-dist.zip; do
                [ -f "$f" ] && echo "$f"
            done
            ;;
    esac
}

# Find .deb files for all Package: names in debian/control (incl. -dbgsym).
function find_deb_files() {
    local project_dir="$1"
    local output_dir="$2"
    local version="$3"
    local pkg
    while IFS= read -r pkg; do
        if [ -n "$pkg" ]; then
            for f in "$output_dir"/${pkg}_${version}_*.deb; do
                [ -f "$f" ] && echo "$f"
            done
            for f in "$output_dir"/${pkg}-dbgsym_${version}_*.deb; do
                [ -f "$f" ] && echo "$f"
            done
        fi
    done < <(awk -F': ' '/^Package:/ {print $2}' "$project_dir/debian/control")
}

function find_artifacts_dir() {
    local dir="$1"
    while [ -n "$dir" ]; do
        if [ -d "$dir/artifacts" ]; then
            echo "$dir/artifacts"
            return 0
        fi
        local parent_dir="${dir%/*}"
        if [ "$dir" == "${parent_dir}" ]; then
            break
        fi
        dir="$parent_dir"
    done
    return 1
}

function find_changes_file() {
    local project_dir="$1"
    local output_dir="$2"
    local version="$3"
    local pkg
    while IFS= read -r pkg; do
        if [ -n "$pkg" ]; then
            for f in "$output_dir"/${pkg}_${version}_*.changes; do
                [ -f "$f" ] && echo "$f"
            done
        fi
    done < <(awk -F': ' '/^Source:/ {print $2}' "$project_dir/debian/control")
}

function find_rpm_artifacts() {
    local projectdir="$1"
    local pkg="$2"
    local version="$3"
    local topdir="$projectdir/rpmbuild"
    local f
    [ -d "$topdir" ] || return 0
    for f in "$topdir"/RPMS/*/"${pkg}-${version}"-*.rpm \
             "$topdir"/SRPMS/"${pkg}-${version}"-*.rpm; do
        [ -f "$f" ] && echo "$f"
    done
}

function find_dist_tarball() {
    local projectdir="$1"
    local pkg="$2"
    local version="$3"
    local f
    for f in "$projectdir"/rpmbuild/SOURCES/"${pkg}-${version}".tar.xz \
             "$projectdir"/rpmbuild/SOURCES/"${pkg}-${version}".tar.gz \
             "$projectdir"/rpmbuild/SOURCES/"${pkg}_${version}".orig.tar.xz \
             "$projectdir"/rpmbuild/SOURCES/"${pkg}_${version}".orig.tar.gz; do
        if [ -f "$f" ]; then
            echo "$f"
            return 0
        fi
    done
    return 1
}

function find_dsc_files() {
    local project_dir="$1"
    local output_dir="$2"
    local version="$3"
    local pkg f
    while IFS= read -r pkg; do
        if [ -n "$pkg" ]; then
            for f in "$output_dir"/${pkg}_${version}.dsc \
                     "$output_dir"/${pkg}_${version}.tar.xz \
                     "$output_dir"/${pkg}_${version}.tar.gz \
                     "$output_dir"/${pkg}_${version}.orig.tar.xz \
                     "$output_dir"/${pkg}_${version}.orig.tar.gz \
                     "$output_dir"/${pkg}_${version}.debian.tar.xz \
                     "$output_dir"/${pkg}_${version}.debian.tar.gz; do
                [ -f "$f" ] && echo "$f"
            done
        fi
    done < <(awk -F': ' '/^Source:/ {print $2}' "$project_dir/debian/control")
}

# True if version-scoped build outputs already exist (for --upload reuse).
function have_build_artifacts() {
    local type="$1"
    local projectdir="$2"
    local version="$3"
    local pkg="$4"
    local builddir="$5"
    local f

    case "$type" in
        debian)
            f=$(find_deb_files "$projectdir" "$builddir" "$version" | head -n1)
            [ -n "$f" ] || return 1
            ;;
        vsix|nodejs)
            f=$(find_attachments "$type" "$projectdir" "$version" "$pkg" | head -n1)
            [ -n "$f" ] || return 1
            ;;
        *)
            return 1
            ;;
    esac

    if has_rpm_makefile "$projectdir"; then
        f=$(find_rpm_artifacts "$projectdir" "$pkg" "$version" | head -n1)
        [ -n "$f" ] || return 1
    fi
    return 0
}

# Collect release attachments into ctx_attachments / ctx_deb_files / ctx_tarball.
function step_collect_artifacts() {
    local att
    ctx_reset_artifacts

    if [ "$ctx_project_type" == "debian" ]; then
        while IFS= read -r att; do
            [ -n "$att" ] && ctx_deb_files+=( "$att" )
        done < <(find_deb_files "$ctx_projectdir" "$ctx_builddir" "$ctx_version")
        ctx_attachments+=( "${ctx_deb_files[@]}" )
        while IFS= read -r att; do
            [ -n "$att" ] && ctx_attachments+=( "$att" )
        done < <(find_dsc_files "$ctx_projectdir" "$ctx_builddir" "$ctx_version")
    fi

    while IFS= read -r att; do
        [ -n "$att" ] && ctx_attachments+=( "$att" )
    done < <(find_attachments "$ctx_project_type" "$ctx_projectdir" "$ctx_version" "$ctx_pkgname")

    while IFS= read -r att; do
        [ -n "$att" ] && ctx_attachments+=( "$att" )
    done < <(find_rpm_artifacts "$ctx_projectdir" "$ctx_pkgname" "$ctx_version")

    if ctx_tarball=$(find_dist_tarball "$ctx_projectdir" "$ctx_pkgname" "$ctx_version"); then
        _log1 "Using dist tarball $ctx_tarball"
    else
        _log1 "Creating source tarball preserving original sources"
        ctx_tarball="${ctx_pkgname}-${ctx_version}.tar.gz"
        run git archive --format=tar.gz --prefix="${ctx_pkgname}-${ctx_version}/" -o "$ctx_tarball" HEAD
    fi

    [ ${#ctx_attachments[@]} -gt 0 ] || [ -n "$ctx_tarball" ] || quit "No build artifacts produced."
    _log1 "Attachments: $ctx_tarball ${ctx_attachments[*]}"
}
