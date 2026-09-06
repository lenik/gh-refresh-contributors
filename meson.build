project(
    'gh-utils-lenik',
    version: run_command(
        'sh',
        '-c', '''
        v=$(
            command -v zfr >/dev/null 2>&1 && zfr version 2>/dev/null || true
        )
        if [ -z "$v" ] && [ -f VERSION ]; then
            v=$(head -n1 VERSION | tr -d '\r')
            v=${v#v}
        fi
        if [ -z "$v" ]; then
            v="0.0.0" # FIXED TO 0.0.0, DO NOT MODIFY
        fi
        printf '%s' "$v"
        ''',
        check: false,
    ).stdout().strip(),
    license: 'AGPL-3.0-or-later',
)

project_author = 'Lenik'
project_email = 'gh-utils-lenik@bodz.net'
project_year = 2026

py = import('python').find_installation('python3')
fs = import('fs')
asciidoctor = find_program('asciidoctor', required: true)

prefix = get_option('prefix')
bindir = prefix / get_option('bindir')
datadir = prefix / get_option('datadir')
localedir = prefix / get_option('localedir')
mandir = prefix / get_option('mandir')
pkgdocdir = datadir / 'doc' / meson.project_name()

subdir('po')

# Stamp VERSION into a tiny generated module for --version.
version_cfg = configuration_data()
version_cfg.set('VERSION', meson.project_version())
version_py = configure_file(
    input: 'src/gh_utils_version.py.in',
    output: 'gh_utils_version.py',
    configuration: version_cfg,
)

apps = {
    'gh-makerelease': 'src/gh_makerelease.py',
    'gh-refresh-contributors': 'src/gh_refresh_contributors.py',
}

foreach name, src : apps
    custom_target(
        name,
        input: src,
        output: name,
        command: [
            py,
            '-c',
            'import os, shutil, sys; shutil.copyfile(sys.argv[1], sys.argv[2]); os.chmod(sys.argv[2], 0o755)',
            '@INPUT@',
            '@OUTPUT@',
        ],
        build_by_default: true,
        install: true,
        install_dir: bindir,
    )
endforeach

# Shared lib (builddir + install) for same-dir imports (gh-refresh-contributors).
custom_target(
    'gh_utils_lib',
    input: 'src/gh_utils_lib.py',
    output: 'gh_utils_lib.py',
    command: ['cp', '@INPUT@', '@OUTPUT@'],
    build_by_default: true,
    install: true,
    install_dir: bindir,
)

# version_py is already generated into the builddir by configure_file.
install_data(version_py, install_dir: bindir)

foreach name : apps.keys()
    install_data(
        name + '.bash',
        install_dir: datadir / 'bash-completion' / 'completions',
        rename: name,
    )
endforeach

install_data(
    [
        'LICENSE',
        'README.md',
        'README-zh.md',
    ],
    install_dir: pkgdocdir,
)

foreach puff : apps.keys()
    custom_target(
        puff + '-man',
        input: 'docs' / (puff + '.adoc'),
        output: puff + '.1',
        command: [
            asciidoctor,
            '-b', 'manpage',
            '-a', 'project-version=' + meson.project_version(),
            '-a', 'project-year=@0@'.format(project_year),
            '-a', 'project-author=' + project_author,
            '-a', 'project-email=' + project_email,
            '-o', '@OUTPUT@',
            '@INPUT@',
        ],
        build_by_default: true,
        install: true,
        install_dir: mandir / 'man1',
    )
endforeach

man_i18n_langs = [
    'ar', 'de', 'es', 'fr', 'it', 'ja', 'ko', 'pl', 'ru', 'zh_CN', 'zh_TW',
]
foreach puff : apps.keys()
    foreach lang : man_i18n_langs
        man_i18n = custom_target(
            puff + '-man-' + lang,
            input: 'docs' / lang / (puff + '.adoc'),
            output: puff + '.' + lang + '.1',
            command: [
                asciidoctor,
                '-b', 'manpage',
                '-a', 'project-version=' + meson.project_version(),
                '-a', 'project-year=@0@'.format(project_year),
                '-a', 'project-author=' + project_author,
                '-a', 'project-email=' + project_email,
                '-o', '@OUTPUT@',
                '@INPUT@',
            ],
            build_by_default: true,
        )
        meson.add_install_script(
            'sh',
            '-c',
            'install -D -m644 "$0" "${MESON_INSTALL_DESTDIR_PREFIX}/$1"',
            man_i18n,
            get_option('mandir') / lang / 'man1' / (puff + '.1'),
        )
    endforeach
endforeach

run_target(
    'look',
    command: [
        'bash',
        '-euc', '''
            tmpdir=$(mktemp -d)
            DESTDIR=$tmpdir meson install -C "@BUILD_ROOT@"
            tree "$tmpdir"
            rm -fr "$tmpdir"
        ''',
    ],
)

test(
    'unit',
    py,
    args: ['-m', 'pytest', '-q', meson.current_source_dir() / 'tests'],
    workdir: meson.current_source_dir(),
    env: {'PYTHONPATH': meson.current_source_dir() / 'src'},
)
