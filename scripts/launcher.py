"""Point d'entrée du .exe (PyInstaller n'accepte pas les imports relatifs de scinde/__main__.py)."""

import sys
import traceback

if sys.stderr is None or sys.stdout is None:
    # .exe sans console : les messages et erreurs vont dans %APPDATA%\Scinde\scinde.log.
    from scinde.paths import app_dir

    log = open(app_dir() / "scinde.log", "a", encoding="utf-8", buffering=1)
    sys.stdout = sys.stdout or log
    sys.stderr = sys.stderr or log

cli = len(sys.argv) > 1
if cli and sys.platform == "win32":
    # En ligne de commande, pas de boîte d'erreur Windows (DLL introuvable…) qui attendrait un clic.
    import ctypes

    SEM_FAILCRITICALERRORS, SEM_NOGPFAULTERRORBOX, SEM_NOOPENFILEERRORBOX = 0x0001, 0x0002, 0x8000
    ctypes.windll.kernel32.SetErrorMode(SEM_FAILCRITICALERRORS | SEM_NOGPFAULTERRORBOX | SEM_NOOPENFILEERRORBOX)

try:
    from scinde.__main__ import main

    code = main()
except SystemExit:
    raise
except BaseException:
    # Sans ça, PyInstaller afficherait une fenêtre « Unhandled exception » qui bloque tout.
    traceback.print_exc()
    sys.stderr.flush()
    code = 1
sys.exit(code)
