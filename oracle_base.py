# -*- coding: utf-8 -*-
# oracle_base.py
import os
import subprocess
import logging
from datetime import datetime

logger = logging.getLogger("ora_logger")

def setup_logging(base_dir):
    log_path = os.path.join(base_dir, "oracle_backup.log")
    handler = logging.FileHandler(log_path, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
    logger.setLevel(logging.INFO)
    logger.addHandler(handler)

def make_backup(service_name, db_files, tmp_dir, base_dir):
    setup_logging(base_dir)
    cur_date = datetime.now().strftime("%Y-%m-%d")
    
    logger.info("=== СТАРТ БЭКАПА ORACLE ===")
    logger.info("Остановка службы {0}...".format(service_name))
    subprocess.call(["net", "stop", service_name])
    
    for db_path in db_files:
        if os.path.exists(db_path):
            file_name = os.path.basename(db_path)
            name, ext = os.path.splitext(file_name)
            new_name = "{0}_{1}{2}".format(name, cur_date, ext)
            dest_path = os.path.join(tmp_dir, new_name)
            
            logger.info("Копирование: {0} -> {1}".format(file_name, new_name))
            subprocess.call(["xcopy", db_path, tmp_dir, "/Y", "/I"])
            os.rename(os.path.join(tmp_dir, file_name), dest_path)
        else:
            logger.error("Файл базы не найден: {0}".format(db_path))
            
    logger.info("Запуск службы {0}...".format(service_name))
    subprocess.call(["net", "start", service_name])
    logger.info("=== ЗАВЕРШЕНИЕ БЭКАПА ORACLE ===")
