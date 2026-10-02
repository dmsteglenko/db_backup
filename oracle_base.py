# -*- coding: utf-8 -*-
# oracle_base.py
import os
import glob
import subprocess
import logging

logger = logging.getLogger("ora_logger")

def setup_logging(base_dir):
    if not logger.handlers:
        log_path = os.path.join(base_dir, "oracle_backup.log")
        handler = logging.FileHandler(log_path, encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
        logger.setLevel(logging.INFO)
        logger.addHandler(handler)

def make_backup(service_name, db_patterns, target_root, base_dir, seven_zip_path):
    setup_logging(base_dir)
    logger.info("=== ЗАПУСК БЭКАПА ORACLE (СТРУКТУРНЫЙ) ===")
    
    # 1. Остановка экземпляра Oracle
    logger.info("Остановка службы: {0}...".format(service_name))
    subprocess.call(["net", "stop", service_name])
    
    # Создаем изолированную подпапку СУБД в корне бэкапа (C:\Backup_Temp\2026-10-02\Oracle)
    ora_root = os.path.join(target_root, "Oracle")
    
    # 2. Поиск и сжатие файлов
    for pattern in db_patterns:
        for db_path in glob.glob(pattern):
            if os.path.exists(db_path):
                # Извлекаем имя родительской папки (например, "ORCL")
                orig_folder_name = os.path.basename(os.path.dirname(db_path))
                
                # Создаем зеркальный путь (.../Oracle/ORCL)
                local_dest_dir = os.path.join(ora_root, orig_folder_name)
                if not os.path.exists(local_dest_dir):
                    os.makedirs(local_dest_dir)
                
                file_name = os.path.basename(db_path)
                name, ext = os.path.splitext(file_name)
                
                zip_name = "{0}_ora.zip".format(name)
                dest_zip = os.path.join(local_dest_dir, zip_name)
                
                logger.info("Архивация: {0} -> подпапка [{1}]".format(file_name, orig_folder_name))
                subprocess.call([seven_zip_path, "a", "-tzip", dest_zip, db_path])
            else:
                logger.error("Файл не найден: {0}".format(db_path))
                
    # 3. Запуск Oracle обратно
    logger.info("Запуск службы: {0}...".format(service_name))
    subprocess.call(["net", "start", service_name])
    logger.info("=== ЗАВЕРШЕНИЕ БЭКАПА ORACLE ===")
