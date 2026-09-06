# bash completion for gh-makerelease (shortcut → zfr-publish)
# Author: Lenik <gh-utils-lenik@bodz.net>
# License: AGPL-3.0-or-later

_gh_makerelease() {
    local cur
    _init_completion -s || return

    # Forward to zfr-publish completion when available.
    if declare -F _zfr_publish >/dev/null 2>&1; then
        _zfr_publish "$@"
        return
    fi
    if [[ "$cur" == -* ]]; then
        COMPREPLY=($(compgen -W '-j --job -C --chdir -b --build-binary -n --no-pre-clean -u --upload --unsigned -p --dput-host -d --docker -B --base-image -s --docker-server -l --local -t --test -f --force -I --no-install -T --no-tag -U --no-upload -R --no-release -Y --no-rpm -D --no-deb -v --verbose -q --quiet -h --help' -- "$cur"))
        return
    fi
}

complete -F _gh_makerelease gh-makerelease
