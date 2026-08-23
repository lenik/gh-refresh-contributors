# RPM / dist build via rpm/Makefile when present.

function build_dist_rpm() {
    local projectdir="$1"
    has_rpm_makefile "$projectdir" || return 0
    _log1 "Building dist and RPM (rpm/Makefile)"
    # rpm depends on spec/dist; srpm is a separate RPM source package.
    run make -C "$projectdir/rpm" rpm srpm
}
