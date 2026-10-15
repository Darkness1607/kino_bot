import shutil
import os
import glob
from datetime import datetime
from config import config

async def create_backup():
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = f"backup_{timestamp}.db"
    shutil.copy(config.DB_NAME, backup_path)
    # Eski backuplarni tozalash (oxirgi 5 tasini qoldirish)
    backups = sorted(glob.glob("backup_*.db"), reverse=True)
    for old in backups[5:]:
        os.remove(old)
    return backup_path
