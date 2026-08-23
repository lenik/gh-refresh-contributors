# Install built .deb packages locally and dput .changes when configured.

function step_deb_upload() {
    [ "$ctx_project_type" == "debian" ] || return 0

    local deb
    ctx_deb_files=()
    while IFS= read -r deb; do
        [ -n "$deb" ] && ctx_deb_files+=( "$deb" )
    done < <(find_deb_files "$ctx_projectdir" "$ctx_builddir" "$ctx_version")
    [ ${#ctx_deb_files[@]} -gt 0 ] || quit "No .deb files found."
    _log1 "Debian files: ${ctx_deb_files[*]}"

    run sudo dpkg -i "${ctx_deb_files[@]}"

    ctx_changes_file=$(find_changes_file "$ctx_projectdir" "$ctx_builddir" "$ctx_version")
    [ -n "$ctx_changes_file" ] || quit "No .changes file found."
    _log1 "Changes file: $ctx_changes_file"

    [ "$opt_local" == 0 ] || return 0

    if [ -n "$opt_dput_host" ]; then
        run dput -f "$opt_dput_host" "${ctx_changes_file}"
    else
        _log1 "Skipping dput (no -p/--dput-host; set in $(default_options_file))"
    fi
}
