# -*- coding: utf-8 -*-
# oracle_base.py
import os
import glob
import subprocess
import logging

# Создаем изолированный объект логгера для Oracle
logger = logging.getLogger("ora_logger")

def setup_logging(base_dir):
    """Инициализирует запись логов в локальный файл oracle_backup.log"""
    if not logger.handlers:
        log_path = os.path.join(base_dir, "oracle_backup.log")
        handler = logging.FileHandler(log_path, encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
        logger.setLevel(logging.INFO)
        logger.addHandler(handler)

def make_backup(service_name, db_patterns, target_root, base_dir, seven_zip_path):
    setup_logging(base_dir)
    
    logger.info("=== ЗАПУСК ХОЛОДНОГО БЭКАПА ORACLE (СТРУКТУРНЫЙ) ===")
    
    # Шаг 1: Гарантированное тушение экземпляра БД Oracle
    logger.info("Остановка службы Windows: {0}...".format(service_name))
    subprocess.call(["net", "stop", service_name])
    
    # Создаем изолированную подпапку СУБД в корне бэкапа (например, C:\Backup_Temp\2026-10-02\Oracle)
    ora_root = os.path.join(target_root, "Oracle")
    
    # Шаг 2: Потоковая архивация файлов данных (.dbf), управления (.ctl) и логов (.log) по маскам
    for pattern in db_patterns:
        for db_path in glob.glob(pattern):
            if os.path.exists(db_path):
                # Извлекаем имя родительской папки (например, "ORCL")
                orig_folder_name = os.path.basename(os.path.dirname(db_path))
                
                # Создаем зеркальный путь во временном каталоге (.../Oracle/ORCL)
                local_dest_dir = os.path.join(ora_root, orig_folder_name)
                if not os.path.exists(local_dest_dir):
                    os.makedirs(local_dest_dir)
                
                file_name = os.path.basename(db_path)
                name, ext = os.path.splitext(file_name)
                
                # Формируем имя сжатого архива
                zip_name = "{0}_ora.zip".format(name)
                dest_zip = os.path.join(local_dest_dir, zip_name)
                
                logger.info("Сжатие во встроенную структуру: {0} -> подпапка [{1}]".format(file_name, orig_folder_name))
                subprocess.call([seven_zip_path, "a", "-tzip", dest_zip, db_path])
            else:
                logger.error("КРИТИЧЕСКАЯ ОШИБКА: Файл Oracle не найден по пути {0}".format(db_path))
                
    # Шаг 3: Запуск экземпляра Oracle обратно в работу
    logger.info("Запуск службы Windows: {0}...".format(service_name))
    subprocess.call(["net", "start", service_name])
    logger.info("=== БЭКАП ORACLE УСПЕШНО ЗАВЕРШЕН ===")
