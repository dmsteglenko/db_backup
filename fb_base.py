# -*- coding: utf-8 -*-
# fb_base.py
import os
import subprocess
import logging
from datetime import datetime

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

def make_backup(service_name, db_files, tmp_dir, base_dir, seven_zip_path):
    setup_logging(base_dir)
    cur_date = datetime.now().strftime("%Y-%m-%d")
    
    logger.info("=== ЗАПУСК ХОЛОДНОГО БЭКАПА FIREBIRD ===")
    
    # Шаг 1: Полная остановка службы СУБД для освобождения дескрипторов файлов
    logger.info("Остановка службы Windows: {0}...".format(service_name))
    subprocess.call(["net", "stop", service_name])
    
    # Шаг 2: Потоковая архивация оригинальных файлов напрямую во временную папку
    for db_path in db_files:
        if os.path.exists(db_path):
            file_name = os.path.basename(db_path)
            name, ext = os.path.splitext(file_name)
            
            # Формируем имя будущего архива (например, base1_fb_2026-10-02.zip)
            zip_name = "{0}_fb_{1}.zip".format(name, cur_date)
            dest_zip = os.path.join(tmp_dir, zip_name)
            
            logger.info("Сжатие и перенос: {0} -> {1}".format(file_name, zip_name))
            
            # Запускаем 7-Zip: 'a' (архивировать), '-tzip' (выходной формат ZIP)
            # Утилита сама читает тяжелый fdb и пишет уже сжатый маленький файл в tmp_dir
            subprocess.call([seven_zip_path, "a", "-tzip", dest_zip, db_path])
        else:
            logger.error("КРИТИЧЕСКАЯ ОШИБКА: Файл базы не найден по пути {0}".format(db_path))
            
    # Шаг 3: Обязательный запуск службы обратно, чтобы СУБД снова стала доступна пользователям
    logger.info("Запуск службы Windows: {0}...".format(service_name))
    subprocess.call(["net", "start", service_name])
    logger.info("=== БЭКАП FIREBIRD УСПЕШНО ЗАВЕРШЕН ===")
