"""Point d'entrée du .exe (PyInstaller n'accepte pas les imports relatifs de scinde/__main__.py)."""

import sys

if sys.stderr is None or sys.stdout is None:
    # .exe sans console : les messages et erreurs vont dans %APPDATA%\Scinde\scinde.log.
    from scinde.paths import app_dir

    log = open(app_dir() / "scinde.log", "a", encoding="utf-8", buffering=1)
    sys.stdout = sys.stdout or log
    sys.stderr = sys.stderr or log

from scinde.__main__ import main

sys.exit(main())
