# -*- coding: utf-8 -*-
# oracle_base.py
import os
import subprocess
import config

def make_backup():
    svc = config.SERVICES['oracle']
    print("  [Oracle] Остановка службы {0}...".format(svc))
    subprocess.call(["net", "stop", svc])
    
    print("  [Oracle] Копирование файлов базы данных...")
    for db_path in config.ORACLE_DB_FILES:
        if os.path.exists(db_path):
            subprocess.call(["xcopy", db_path, config.LOCAL_TMP, "/Y", "/I"])
        else:
            print("  [Oracle] ОШИБКА: Файл не найден: {0}".format(db_path))
            
    print("  [Oracle] Запуск службы {0}...".format(svc))
    subprocess.call(["net", "start", svc])

if __name__ == "__main__":
    make_backup()
