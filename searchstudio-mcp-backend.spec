# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_all, collect_submodules, copy_metadata

datas = [('src/super_search_mcp/skills', 'super_search_mcp/skills')]
for _dist in ('fastmcp', 'mcp', 'prefab_ui'):
    datas += copy_metadata(_dist)
_ca_datas, _ca_bins, _ca_hidden = collect_all('cachetools')

a = Analysis(
    ['run_server.py'],
    pathex=['src'],
    binaries=_ca_bins,
    datas=datas + _ca_datas,
    hiddenimports=[
        'uvicorn.logging', 'uvicorn.loops.asyncio', 'uvicorn.lifespan.on',
        'uvicorn.protocols.http.h11_impl', 'uvicorn.protocols.http.httptools_impl',
        # TAURI_PRODUCTION_PITFALLS.md section E
        '_strptime', '_datetime', 'joserfc', 'joserfc.jwk', 'joserfc.jwt',
    ] + _ca_hidden + collect_submodules('super_search_mcp') + collect_submodules('key_value'),
    excludes=['tkinter', 'setuptools', 'pip', 'wheel', 'test', 'tests', '_distutils_hack', 'pytest'],
    noarchive=True,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, a.binaries, a.datas,
    name='searchstudio-mcp-backend',
    debug=False, strip=False, upx=False, runtime_tmpdir=None,
    # A console exe: stdio for AI clients needs the pipes. The desktop shell starts it
    # with CREATE_NO_WINDOW, so no window appears there.
    console=True,
)
