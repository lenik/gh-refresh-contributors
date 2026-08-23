# Prerequisite checks for the detected project type.

function check_prereqs() {
    local projectdir="$1"
    local project_type="$2"

    _log1 "Checking prerequisites..."
    _log1 "  inside git repo"
    _log1 "  📌 Project type detected: $project_type"

    case "$project_type" in
        debian)
            local n_tool=0
            if command -v debuild &>/dev/null; then
                _log1 "  ✅ debuild available"
                (( n_tool++ ))
            fi
            if command -v dpkg-buildpackage &>/dev/null; then
                _log1 "  ✅ dpkg-buildpackage available"
                (( n_tool++ ))
            fi
            if [ "$n_tool" -eq 0 ]; then
                quit "debuild or dpkg-buildpackage not found."
            fi
            if has_rpm_makefile "$projectdir"; then
                if command -v make &>/dev/null; then
                    _log1 "  ✅ make available (rpm/)"
                else
                    quit "make not found (required for rpm/Makefile)."
                fi
                if command -v rpmbuild &>/dev/null; then
                    _log1 "  ✅ rpmbuild available"
                else
                    quit "rpmbuild not found (required for rpm/Makefile)."
                fi
            fi
            ;;
        vsix|nodejs)
            if command -v pnpm &>/dev/null; then
                _log1 "  ✅ pnpm available"
            else
                quit "pnpm not found."
            fi
            ;;
    esac

    if command -v gh &>/dev/null; then
        _log1 "  ✅ gh CLI available"
    else
        quit "gh CLI not found."
    fi

    if gh auth status -h github.com &>/dev/null; then
        _log1 "  ✅ gh authenticated"
    else
        quit "gh not authenticated."
    fi
}

function step_prereqs() {
    check_prereqs "$ctx_projectdir" "$ctx_project_type"
}
