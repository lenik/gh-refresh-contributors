# Building context shared by gh-makerelease steps.
# Options remain in opt_* / dpkg_buildopts (set by the CLI).
# Steps read/write ctx_* fields below.

ctx_projectdir=
ctx_project_type=
ctx_version=
ctx_pkgname=
ctx_tag=
ctx_builddir=
ctx_tarball=
ctx_notes=
ctx_changes_file=
ctx_deb_files=()
ctx_attachments=()

function ctx_reset_artifacts() {
    ctx_deb_files=()
    ctx_attachments=()
    ctx_tarball=
    ctx_notes=
    ctx_changes_file=
}

# Resolve repo root and clear artifact slots. Type/version filled by later steps.
function ctx_init() {
    ctx_projectdir=$(git rev-parse --show-toplevel) || quit "Not inside a git repository."
    cd "$ctx_projectdir" || quit "Could not cd to repo projectdir $ctx_projectdir."
    ctx_project_type=
    ctx_version=
    ctx_pkgname=
    ctx_tag=
    ctx_builddir=
    ctx_reset_artifacts
}
