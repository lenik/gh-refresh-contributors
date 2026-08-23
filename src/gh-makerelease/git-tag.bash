# Git tag create / push / force-replace for the release tag.

function tag_points_at_head() {
    local tag="$1"
    local tip
    tip=$(git rev-parse "${tag}^{commit}" 2>/dev/null) || return 1
    [ "$tip" = "$(git rev-parse HEAD)" ]
}

function remote_tag_points_at_head() {
    local tag="$1"
    local remote_sha head_sha
    head_sha=$(git rev-parse HEAD)
    remote_sha=$(git ls-remote origin "refs/tags/${tag}^{}" 2>/dev/null | awk '{print $1; exit}')
    if [ -z "$remote_sha" ]; then
        remote_sha=$(git ls-remote origin "refs/tags/${tag}" 2>/dev/null | awk '{print $1; exit}')
    fi
    [ -n "$remote_sha" ] && [ "$remote_sha" = "$head_sha" ]
}

# Ensure tag/release can be created (or force-deleted). No-op when --local.
function step_git_tag_prepare() {
    [ "$opt_local" == 0 ] || return 0

    if [[ -z $opt_force ]]; then
        if git rev-parse "$ctx_tag" &>/dev/null; then
            if tag_points_at_head "$ctx_tag"; then
                _log1 "Tag $ctx_tag already points at HEAD; reusing"
            else
                quit "Tag $ctx_tag already exists locally (not on HEAD). Use -f to replace."
            fi
        fi
        if git ls-remote origin "refs/tags/$ctx_tag" 2>/dev/null | grep -q .; then
            if remote_tag_points_at_head "$ctx_tag"; then
                _log1 "Origin tag $ctx_tag already points at HEAD; reusing"
            else
                quit "Tag $ctx_tag already exists on origin (not on HEAD). Use -f to replace."
            fi
        fi
        if gh release view "$ctx_tag" &>/dev/null; then
            quit "Release $ctx_tag already exists. Use -f to replace."
        fi
    else
        _log1 "Force: deleting existing release and tag if present"
        gh release delete "$ctx_tag" --cleanup-tag -y 2>/dev/null || true
        git tag -d "$ctx_tag" 2>/dev/null || true
    fi
}

# Create local tag and push to origin. No-op when --local.
function step_git_tag_push() {
    [ "$opt_local" == 0 ] || return 0

    if ! git rev-parse "$ctx_tag" &>/dev/null; then
        _log1 "Creating tag $ctx_tag"
        run git tag "$ctx_tag"
    fi
    if [[ -n $opt_force ]]; then
        run git push -f origin "$ctx_tag"
    else
        if remote_tag_points_at_head "$ctx_tag" 2>/dev/null; then
            _log1 "Skipping push: origin/$ctx_tag already at HEAD"
        else
            run git push origin "$ctx_tag"
        fi
    fi
}
