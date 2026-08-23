# Publish VSIX to Visual Studio Marketplace and Open VSX.

function publish_vsix_marketplaces() {
    local projectdir="$1"
    local pkgname="$2"
    local version="$3"
    local vsix_rel="${pkgname}-${version}.vsix"
    local vsix="${projectdir}/${vsix_rel}"
    local vs_id="${HOME}/.identity/azure-devops.id"
    local ovsx_id="${HOME}/.identity/open-vsx.id"

    [ -f "$vsix" ] || quit "VSIX not found: $vsix"

    local vs_pat ovsx_pat
    vs_pat=$(read_identity_token "$vs_id") || true
    ovsx_pat=$(read_identity_token "$ovsx_id") || true

    if [ -z "$vs_pat" ]; then
        _log1 "  Skip Visual Studio Marketplace (no token in $vs_id)"
    else
        _log1 "Publishing to Visual Studio Marketplace..."
        ( cd "$projectdir" && VSCE_PAT="$vs_pat" pnpm exec vsce publish --packagePath "$vsix_rel" ) \
            || quit "vsce publish failed."
    fi

    if [ -z "$ovsx_pat" ]; then
        _log1 "  Skip Open VSX (no token in $ovsx_id)"
    else
        _log1 "Publishing to Open VSX..."
        ( cd "$projectdir" && OVSX_PAT="$ovsx_pat" pnpm exec ovsx publish "$vsix_rel" ) \
            || quit "ovsx publish failed."
    fi
}

function step_vsix_publish() {
    [ "$ctx_project_type" == "vsix" ] || return 0
    [ "$opt_local" == 0 ] || return 0
    publish_vsix_marketplaces "$ctx_projectdir" "$ctx_pkgname" "$ctx_version"
}
