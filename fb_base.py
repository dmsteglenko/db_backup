# -*- coding: utf-8 -*-
# fb_base.py
# Этот код можно взять за эталон и сделать из него точную копию для любой другой новой БД.
import os
import glob
import subprocess
import logging

# Создаем изолированный объект логгера для Firebird
logger = logging.getLogger("fb_logger")

def setup_logging(base_dir):
    """Инициализирует запись логов в локальный файл fb_backup.log"""
    if not logger.handlers:
        log_path = os.path.join(base_dir, "fb_backup.log")
        handler = logging.FileHandler(log_path, encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
        logger.setLevel(logging.INFO)
        logger.addHandler(handler)

def make_backup(service_name, db_patterns, target_root, base_dir, seven_zip_path):
    setup_logging(base_dir)
    
    logger.info("=== ЗАПУСК ХОЛОДНОГО БЭКАПА FIREBIRD (СТРУКТУРНЫЙ) ===")
    
    # Шаг 1: Полная остановка службы СУБД для освобождения дескрипторов файлов
    logger.info("Остановка службы Windows: {0}...".format(service_name))
    subprocess.call(["net", "stop", service_name])
    
    # Создаем изолированную подпапку СУБД в корне бэкапа (например, C:\Backup_Temp\2026-10-02\Firebird)
    fb_root = os.path.join(target_root, "Firebird")
    
    # Шаг 2: Потоковая архивация оригинальных файлов напрямую во временную структуру папок
    for pattern in db_patterns:
        # glob.glob находит все реальные файлы на диске по маскам типа C:\JACTICE\*.GDB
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
                
                # Имя архива. Дату в имя файла не добавляем, так как она уже есть в названии корневой папки на FTP!
                zip_name = "{0}_fb.zip".format(name)
                dest_zip = os.path.join(local_dest_dir, zip_name)
                
                logger.info("Сжатие во встроенную структуру: {0} -> подпапка [{1}]".format(file_name, orig_folder_name))
                # 7-Zip берет оригинальный fdb и сразу сжимает его в зеркальную папку буфера
                # 'a' (добавить в архив), '-tzip' (выходной формат ZIP)
                subprocess.call([seven_zip_path, "a", "-tzip", dest_zip, db_path])
            else:
                logger.error("КРИТИЧЕСКАЯ ОШИБКА: Файл базы не найден по пути {0}".format(db_path))
                
    # Шаг 3: Обязательный запуск службы обратно, чтобы СУБД снова стала доступна пользователям
    logger.info("Запуск службы Windows: {0}...".format(service_name))
    subprocess.call(["net", "start", service_name])
    logger.info("=== БЭКАП FIREBIRD УСПЕШНО ЗАВЕРШЕН ===")
