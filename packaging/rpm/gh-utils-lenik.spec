# Version is injected by packaging/rpm/Makefile via `zfr version`.
# RPM Version cannot contain '-'; use `zfr version -r` (hyphens → '_').
# srcversion is the unsanitized Meson/git version and names the tarball.
%{!?version:%global version 0.0.0}
%{!?srcversion:%global srcversion %{version}}

Name:           gh-utils-lenik
Version:        %{version}
Release:        1%{?dist}
Summary:        GitHub CLI helper tools

License:        AGPL-3.0-or-later
URL:            https://github.com/lenik/gh-utils-lenik
Packager:       Lenik <gh-utils-lenik@bodz.net>
Source0:        %{name}-%{srcversion}.tar.xz

%global debug_package %{nil}
BuildArch:      noarch
BuildRequires:  meson
BuildRequires:  ninja-build
BuildRequires:  python3
BuildRequires:  gettext
BuildRequires:  asciidoctor
Requires:       python3
Requires:       git
Requires:       gh

%description
This package provides:
.
* gh-refresh-contributors: temporarily renames the repository default branch
(e.g. main or master) to a temporary name and renames it back, which
triggers GitHub to refresh the repository contributors list on the web
interface.
* gh-makerelease: creates a GitHub release from the version in debian/changelog,
including a source tarball, Debian packages, and (when packaging/
recipes exist) RPM and other platform artifacts.
.
Requires a GitHub CLI (gh) authenticated session and a git repo with
remote "origin" pointing to the GitHub repository.
.
Implemented in Python 3 (Meson build).

%prep
%setup -q -n %{name}-%{srcversion}

%build
meson setup build \
    --prefix=%{_prefix} \
    --bindir=%{_bindir} \
    --datadir=%{_datadir} \
    --mandir=%{_mandir} \
    --sysconfdir=%{_sysconfdir} \
    --localstatedir=%{_localstatedir} \
    --buildtype=plain
meson compile -C build

%install
meson install -C build --destdir=%{buildroot}

%files
%{_bindir}/gh-makerelease
%{_bindir}/gh-refresh-contributors
%{_bindir}/gh_utils_lib.py
%{_bindir}/gh_utils_version.py
%{_bindir}/gh_makerelease/
%{_datadir}/bash-completion/completions/gh-makerelease
%{_datadir}/bash-completion/completions/gh-refresh-contributors
%{_mandir}/man1/gh-makerelease.1*
%{_mandir}/man1/gh-refresh-contributors.1*
%{_mandir}/*/man1/gh-makerelease.1*
%{_mandir}/*/man1/gh-refresh-contributors.1*
%{_datadir}/locale/*/LC_MESSAGES/gh-utils-lenik.mo
%{_datadir}/doc/%{name}/

%changelog
* Sun Aug 30 2026 Lenik <gh-utils-lenik@bodz.net>
- 2.4.4: L1 Arabic i18n; packaging/ platform recipes; Meson i18n-derive.
* Sun Aug 23 2026 Lenik <gh-utils-lenik@bodz.net>
- 2.0.0: rewrite tools in Python 3; modular gh_makerelease package.
- Drop bash-shlib dependency; add gettext translations and unit tests.
