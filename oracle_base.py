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
    logger.info("=== ЗАПУСК ПРАВИЛЬНОГО ХОЛОДНОГО БЭКАПА ORACLE (СТРУКТУРНЫЙ) ===")
    
    # Имя службы Листенера (проверьте точное имя в services.msc, обычно OracleOraHome92TNSListener)
    listener_service = "OracleOraHome92TNSListener" 
    
    # Шаг 1: Остановка Листенера (закрываем вход для новых сетевых подключений)
    logger.info("Остановка сетевого Листенера: {0}...".format(listener_service))
    subprocess.call(["net", "stop", listener_service])
    
    # Шаг 2: Чистое завершение работы инстанса через SQL*Plus (SHUTDOWN IMMEDIATE)
    logger.info("Вызов SQL*Plus для консистентной остановки базы (SHUTDOWN IMMEDIATE)...")
    sql_script_path = os.path.join(target_root, "shutdown_ora.sql")
    
    # Создаем временный sql-скрипт для авторизации под учетной записью ОС (явно без пароля в коде)
    with open(sql_script_path, "w") as f:
        f.write("connect / as sysdba\n")
        f.write("shutdown immediate\n")
        f.write("exit\n")
        
    try:
        # Корректировка кодировки: копируем текущие переменные окружения Windows
        # и задаем для Oracle родную американскую локаль в DOS-кодировке CP866
        current_env = os.environ.copy()
        current_env["NLS_LANG"] = "AMERICAN_AMERICA.RU8PC866"

        # Запускаем sqlplus, передавая ему наш скрипт команд и настроенное окружение env=current_env.
        # Флаг тихого режима (-s) убран, чтобы видеть лог отключения пользователей на экране.
        subprocess.call(["sqlplus", "/nolog", "@{0}".format(sql_script_path)], env=current_env)
        logger.info("База данных Oracle успешно переведена в консистентное состояние.")
    except Exception as e:
        logger.error("Ошибка при выполнении SHUTDOWN IMMEDIATE: {0}".format(str(e)))
        
    # Удаляем временный sql-файл сценария, чтобы не оставлять мусор
    if os.path.exists(sql_script_path):
        os.remove(sql_script_path)


        
    # Шаг 3: Остановка основной службы Windows для окончательного освобождения файлов в ОС
    logger.info("Остановка службы инстанса: {0}...".format(service_name))
    subprocess.call(["net", "stop", service_name])
    
    # Создаем изолированную подпапку СУБД в корне бэкапа (например, C:\Backup_Temp\2026-10-03\Oracle)
    ora_root = os.path.join(target_root, "Oracle")
    
    # Шаг 4: Потоковая архивация файлов данных (.dbf), управления (.ctl) и логов (.log) по маскам
    for pattern in db_patterns:
        # glob.glob находит все реальные файлы на диске по маскам типа C:\oracle\oradata\ORCL\*.dbf
        for db_path in glob.glob(pattern):
            if os.path.exists(db_path):
                # Извлекаем имя родительской папки, в которой лежит файл базы (например, "ORCL")
                orig_folder_name = os.path.basename(os.path.dirname(db_path))
                
                # Формируем зеркальный путь во временном каталоге (.../Oracle/ORCL)
                local_dest_dir = os.path.join(ora_root, orig_folder_name)
                if not os.path.exists(local_dest_dir):
                    os.makedirs(local_dest_dir)
                
                file_name = os.path.basename(db_path)
                name, ext = os.path.splitext(file_name)
                
                # Формируем имя сжатого архива. Дату в имя файла не добавляем, так как она уже есть в названии корневой папки на FTP!
                zip_name = "{0}_ora.zip".format(name)
                dest_zip = os.path.join(local_dest_dir, zip_name)
                
                logger.info("Сжатие во встроенную структуру: {0} -> подпапка [{1}]".format(file_name, orig_folder_name))
                # 7-Zip берет оригинальный .dbf и сразу сжимает его в зеркальную папку буфера
                subprocess.call([seven_zip_path, "a", "-tzip", dest_zip, db_path])
            else:
                logger.error("КРИТИЧЕСКАЯ ОШИБКА: Файл Oracle не найден по пути {0}".format(db_path))
                
    # Шаг 5: Запуск служб обратно в работу (в обратном порядке)
    # При запуске службы Windows сама считает реестр и автоматически поднимет базу (STARTUP)
    logger.info("Запуск службы инстанса: {0}...".format(service_name))
    subprocess.call(["net", "start", service_name])
    
    # Запускаем сетевой регулировщик (Листенер) обратно, чтобы пустить пользователей по сети
    logger.info("Запуск сетевого Листенера: {0}...".format(listener_service))
    subprocess.call(["net", "start", listener_service])
    
    logger.info("=== БЭКАП ORACLE УСПЕШНО ЗАВЕРШЕН ===")

