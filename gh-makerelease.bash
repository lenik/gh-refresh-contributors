# bash completion for gh-makerelease
# Author: Lenik <gh-utils-lenik@bodz.net>
# License: AGPL-3.0-or-later

_gh_makerelease() {
    local cur
    _init_completion -s || return

    if [[ "$cur" == -* ]]; then
        COMPREPLY=($(compgen -W '-C --chdir -b --build-binary -n --no-pre-clean -u --upload --unsigned -p --dput-host -d --docker -B --base-image -s --docker-server -l --local -t --test -f --force -I --no-install -T --no-tag -U --no-upload -R --no-release -P --no-publish -Y --no-rpm -D --no-deb -v --verbose -q --quiet -h --help --version' -- "$cur"))
        return
    fi

    return
}

complete -F _gh_makerelease gh-makerelease
