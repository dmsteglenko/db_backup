# -*- coding: utf-8 -*-
# fb_base.py
import os
import glob
import subprocess
import logging

logger = logging.getLogger("fb_logger")

def setup_logging(base_dir):
    if not logger.handlers:
        log_path = os.path.join(base_dir, "fb_backup.log")
        handler = logging.FileHandler(log_path, encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
        logger.setLevel(logging.INFO)
        logger.addHandler(handler)

def make_backup(service_name, db_patterns, target_root, base_dir, seven_zip_path):
    setup_logging(base_dir)
    logger.info("=== ЗАПУСК БЭКАПА FIREBIRD (СТРУКТУРНЫЙ) ===")
    
    # 1. Остановка службы СУБД
    logger.info("Остановка службы: {0}...".format(service_name))
    subprocess.call(["net", "stop", service_name])
    
    # Создаем изолированную подпапку СУБД в корне бэкапа (C:\Backup_Temp\2026-10-02\Firebird)
    fb_root = os.path.join(target_root, "Firebird")
    
    # 2. Обработка путей и масок из INI-файла
    for pattern in db_patterns:
        # glob.glob находит все реальные файлы по маскам типа *.GDB
        for db_path in glob.glob(pattern):
            if os.path.exists(db_path):
                # Вытаскиваем имя папки, в которой лежит файл базы (например, "JACTICE")
                orig_folder_name = os.path.basename(os.path.dirname(db_path))
                
                # Формируем зеркальный путь во временном каталоге (.../Firebird/JACTICE)
                local_dest_dir = os.path.join(fb_root, orig_folder_name)
                if not os.path.exists(local_dest_dir):
                    os.makedirs(local_dest_dir)
                
                file_name = os.path.basename(db_path)
                name, ext = os.path.splitext(file_name)
                
                # Имя архива. Дату в имя файла не добавляем, так как она уже есть в имени корневой папки!
                zip_name = "{0}_fb.zip".format(name)
                dest_zip = os.path.join(local_dest_dir, zip_name)
                
                logger.info("Архивация: {0} -> подпапка [{1}]".format(file_name, orig_folder_name))
                # 7-Zip берет оригинальный fdb и сразу сжимает его в зеркальную папку буфера
                subprocess.call([seven_zip_path, "a", "-tzip", dest_zip, db_path])
            else:
                logger.error("Файл не найден: {0}".format(db_path))
                
    # 3. Запуск службы обратно в работу
    logger.info("Запуск службы: {0}...".format(service_name))
    subprocess.call(["net", "start", service_name])
    logger.info("=== ЗАВЕРШЕНИЕ БЭКАПА FIREBIRD ===")
