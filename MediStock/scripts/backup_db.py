import sqlite3, shutil
from pathlib import Path
src=Path(__file__).resolve().parents[1]/"instance"/"medistock.db"
dst=Path.cwd()/"medistock_backup.db"
shutil.copy2(src,dst)
print(f"Backup created: {dst}")
