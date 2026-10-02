# -*- coding: utf-8 -*-
# fb_base.py
import os
import subprocess
import config

def make_backup():
    svc = config.SERVICES['firebird']
    print("  [Firebird] Остановка службы {0}...".format(svc))
    subprocess.call(["net", "stop", svc])
    
    print("  [Firebird] Копирование файлов баз данных...")
    for db_path in config.FIREBIRD_DB_FILES:
        if os.path.exists(db_path):
            # Быстрое копирование встроенной утилитой Windows xcopy
            subprocess.call(["xcopy", db_path, config.LOCAL_TMP, "/Y", "/I"])
        else:
            print("  [Firebird] ОШИБКА: Файл не найден: {0}".format(db_path))
            
    print("  [Firebird] Запуск службы {0}...".format(svc))
    subprocess.call(["net", "start", svc])

if __name__ == "__main__":
    make_backup()
