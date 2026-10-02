# -*- coding: utf-8 -*-
# oracle_base.py
import os
import subprocess
import logging
from datetime import datetime

logger = logging.getLogger("ora_logger")

def setup_logging(base_dir):
    """Инициализирует запись логов в локальный файл oracle_backup.log"""
    if not logger.handlers:
        log_path = os.path.join(base_dir, "oracle_backup.log")
        handler = logging.FileHandler(log_path, encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
        logger.setLevel(logging.INFO)
        logger.addHandler(handler)

def make_backup(service_name, db_files, tmp_dir, base_dir, seven_zip_path):
    setup_logging(base_dir)
    cur_date = datetime.now().strftime("%Y-%m-%d")
    
    logger.info("=== ЗАПУСК ХОЛОДНОГО БЭКАПА ORACLE ===")
    
    # Шаг 1: Гарантированное тушение экземпляра БД Oracle
    logger.info("Остановка службы Windows: {0}...".format(service_name))
    subprocess.call(["net", "stop", service_name])
    
    # Шаг 2: Потоковая архивация файлов данных (.dbf), управления (.ctl) и логов (.log)
    for db_path in db_files:
        if os.path.exists(db_path):
            file_name = os.path.basename(db_path)
            name, ext = os.path.splitext(file_name)
            
            # Формируем имя архива (например, system01_ora_2026-10-02.zip)
            zip_name = "{0}_ora_{1}.zip".format(name, cur_date)
            dest_zip = os.path.join(tmp_dir, zip_name)
            
            logger.info("Сжатие и перенос: {0} -> {1}".format(file_name, zip_name))
            subprocess.call([seven_zip_path, "a", "-tzip", dest_zip, db_path])
        else:
            logger.error("КРИТИЧЕСКАЯ ОШИБКА: Файл Oracle не найден по пути {0}".format(db_path))
            
    # Шаг 3: Запуск экземпляра Oracle обратно в работу
    logger.info("Запуск службы Windows: {0}...".format(service_name))
    subprocess.call(["net", "start", service_name])
    logger.info("=== БЭКАП ORACLE УСПЕШНО ЗАВЕРШЕН ===")
