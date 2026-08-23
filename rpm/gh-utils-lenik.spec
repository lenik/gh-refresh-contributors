# Version is injected by rpm/Makefile (VERSION / RPM_VERSION globals).
# RPM Version cannot contain '-'; hyphens are mapped to '_'.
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

BuildArch:      noarch
BuildRequires:  meson
BuildRequires:  ninja-build
BuildRequires:  asciidoctor
Requires:       git
Requires:       gh
Requires:       bash-shlib

%description
This package provides:

* gh-refresh-contributors: temporarily renames the repository default branch
  (e.g. main or master) to a temporary name and renames it back, which
  triggers GitHub to refresh the repository contributors list on the web
  interface.
* gh-makerelease: creates a GitHub release from the version in debian/changelog,
  including a source tarball, Debian packages, and (when rpm/Makefile
  exists) dist/RPM artifacts.

Requires a GitHub CLI (gh) authenticated session and a git repo with
remote "origin" pointing to the GitHub repository.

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
%{_libdir}/%{name}/gh-makerelease/
%{_datadir}/bash-completion/completions/gh-makerelease
%{_mandir}/man1/gh-makerelease.1*
%{_bindir}/gh-refresh-contributors
%{_datadir}/bash-completion/completions/gh-refresh-contributors
%{_mandir}/man1/gh-refresh-contributors.1*
%{_datadir}/doc/%{name}/

%changelog
* Thu Aug 20 2026 Lenik <gh-utils-lenik@bodz.net>
- Align spec with debian/control (Meson, AGPL-3.0-or-later).
- Version comes from the packaging CLI, the same method meson.build uses.
