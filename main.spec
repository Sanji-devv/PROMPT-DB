# -*- mode: python ; coding: utf-8 -*-
# Build: python -m PyInstaller main.spec   ->   dist/PROMPT DB/PROMPT DB.exe
# A folder instead of one file: a single .exe would unpack itself at every start.
from PyInstaller.utils.win32.versioninfo import (FixedFileInfo, StringFileInfo, StringStruct, StringTable,
                                                 VarFileInfo, VarStruct, VSVersionInfo)

VERSION = (0, 0, 2, 0)
TEXT = '.'.join(map(str, VERSION[:3]))

version = VSVersionInfo(
    ffi=FixedFileInfo(filevers=VERSION, prodvers=VERSION),
    kids=[
        StringFileInfo([StringTable('040904B0', [
            StringStruct('ProductName', 'PROMPT DB'),
            StringStruct('FileDescription', 'PROMPT DB'),
            StringStruct('FileVersion', TEXT),
            StringStruct('ProductVersion', TEXT),
            StringStruct('OriginalFilename', 'PROMPT DB.exe'),
        ])]),
        VarFileInfo([VarStruct('Translation', [0x0409, 1200])]),
    ],
)

# prompts_data.json and settings.json are personal data and stay out of the build.
a = Analysis(
    ['main.py'],
    datas=[('translations.json', '.'), ('promptdb/ui/assets', 'promptdb/ui/assets')],
)

# Parts of Qt the app never uses: the software OpenGL fallback, Qt's own
# translations and encrypted network connections (only a local socket is used).
UNUSED = ('opengl32sw.dll', 'libssl-3-x64.dll', 'libcrypto-3-x64.dll')


def used(entry):
    name = entry[0].replace('\\', '/')
    return not (name.endswith(UNUSED) or '/Qt6/translations/' in name or '/Qt6/plugins/tls/' in name)


a.binaries = [entry for entry in a.binaries if used(entry)]
a.datas = [entry for entry in a.datas if used(entry)]
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='PROMPT DB',
    icon='promptdb/ui/assets/icon.ico',
    version=version,
    console=False,
    upx=False,
)

COLLECT(exe, a.binaries, a.datas, name='PROMPT DB', upx=False)
