# GitHub release notes and gh release create.

function get_release_notes() {
    local type="$1"
    local projectdir="$2"
    local version="$3"

    local notes
    notes=$(mktemp)

    case "$type" in
        debian)
            local changelog="$projectdir/debian/changelog"
            printf '%s\n\n' "Release ${version}" > "$notes"
            if dpkg-parsechangelog -l "$changelog" -S Changes 2>/dev/null \
                    | awk '/^  \* / { sub(/^  \* /, "- "); print }' >> "$notes"; then
                :
            else
                awk '/^  \* / { sub(/^  \* /, "- "); print } /^  -- / { exit }' "$changelog" >> "$notes"
            fi
            printf '\nSee README.md and debian/changelog.\n' >> "$notes"
            ;;
        vsix|nodejs)
            _log1 "Getting release notes from recent commit"
            printf '%s\n\n' "Release ${version}" > "$notes"
            git log -1 --format=%B >> "$notes"
            printf '\n' >> "$notes"
            ;;
    esac

    echo "$notes"
}

function step_gh_release() {
    [ "$opt_local" == 0 ] || return 0

    step_collect_artifacts

    ctx_notes=$(get_release_notes "$ctx_project_type" "$ctx_projectdir" "$ctx_version")
    trap 'rm -f "$ctx_notes"' EXIT

    _log1 "Creating GitHub release $ctx_tag"
    run gh release create "$ctx_tag" "$ctx_tarball" "${ctx_attachments[@]}" \
        --title "$ctx_tag" --notes-file "$ctx_notes"

    echo "Created release $ctx_tag"
}
