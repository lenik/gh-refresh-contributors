# Shared helpers for gh-makerelease modules.

function run() {
    echo "  $*"
    "$@"
}

function default_options_file() {
    printf '%s\n' "${XDG_CONFIG_HOME:-$HOME/.config}/gh-makerelease.options"
}

# Default options from ~/.config/gh-makerelease.options (CLI overrides).
function load_default_options() {
    local cfg line
    local -a words
    cfg=$(default_options_file)
    [ -f "$cfg" ] || return 0
    while IFS= read -r line || [ -n "$line" ]; do
        line="${line#"${line%%[![:space:]]*}"}"
        line="${line%"${line##*[![:space:]]}"}"
        [ -n "$line" ] || continue
        [[ "$line" == \#* ]] && continue
        # One CLI token group per line (e.g. "-p s1" or "--dput-host=bodz").
        read -r -a words <<< "$line"
        g_default_opts+=( "${words[@]}" )
    done < "$cfg"
}

# First non-empty line from an identity file (trim leading/trailing whitespace).
function read_identity_token() {
    local f="$1"
    [ -f "$f" ] || return 1
    local line
    while IFS= read -r line || [ -n "$line" ]; do
        line="${line#"${line%%[![:space:]]*}"}"
        line="${line%"${line##*[![:space:]]}"}"
        [ -n "$line" ] && echo "$line" && return 0
    done < "$f"
    return 1
}
