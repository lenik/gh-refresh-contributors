# bash completion for gh-refresh-contributors
# Author: Lenik <gh-utils-lenik@bodz.net>
# License: AGPL-3.0-or-later

_gh_refresh_contributors() {
    local cur prev words cword
    _init_completion -s || return

    case "$prev" in
        -b|--branch|-t|--tmp-branch)
            return
            ;;
    esac

    if [[ "$cur" == -* ]]; then
        COMPREPLY=($(compgen -W '-b --branch -t --tmp-branch -v --verbose -q --quiet -h --help' -- "$cur"))
        return
    fi

    return
}

complete -F _gh_refresh_contributors gh-refresh-contributors
