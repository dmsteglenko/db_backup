# -*- coding: utf-8 -*-
# main.py
import os
import sys
import subprocess
import configparser
from datetime import datetime

# Импортируем дочерние модули бэкапа
import fb_base
import oracle_base

def load_config(base_dir):
    """Считывает локальные настройки из config.ini"""
    config = configparser.ConfigParser()
    ini_path = os.path.join(base_dir, "config.ini")
    if not os.path.exists(ini_path):
        print("[Ошибка] Файл конфигурации {0} не найден!".format(ini_path))
        sys.exit(1)
    config.read(ini_path, encoding="utf-8")
    return config

def main():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    cfg = load_config(base_dir)
    
    local_tmp = cfg.get("paths", "local_tmp")
    winscp_path = cfg.get("ftp", "winscp_path")
    winscp_session = cfg.get("ftp", "winscp_session")
    seven_zip_path = cfg.get("paths", "seven_zip")
    
    # Формируем имя корневой папки бэкапа с текущей датой (например, C:\Backup_Temp\2026-10-02)
    cur_date = datetime.now().strftime("%Y-%m-%d")
    target_root = os.path.join(local_tmp, cur_date)
    
    if not os.path.exists(target_root):
        os.makedirs(target_root)

    # Читаем аргумент командной строки (all / firebird / oracle)
    target = sys.argv[1].lower() if len(sys.argv) > 1 else "all"
    print("[Диспетчер] Запуск сценария: {0}".format(target))

    # --- ЭТАП 1: ЗАПУСК МОДУЛЕЙ БЭКАПА ---
    if target in ["firebird", "all"]:
        fb_service = cfg.get("services", "firebird")
        fb_patterns = [p.strip() for p in cfg.get("databases", "firebird_files").split(",")]
        fb_base.make_backup(fb_service, fb_patterns, target_root, base_dir, seven_zip_path)
        
    if target in ["oracle", "all"]:
        ora_service = cfg.get("services", "oracle")
        ora_patterns = [p.strip() for p in cfg.get("databases", "oracle_files").split(",")]
        oracle_base.make_backup(ora_service, ora_patterns, target_root, base_dir, seven_zip_path)

    # --- ЭТАП 2: ОТПРАВКА СТРУКТУРЫ НА FTP ЧЕРЕЗ WINSCP ---
    # Проверяем, появились ли внутри папки даты какие-либо подкаталоги СУБД
    if os.path.exists(target_root) and os.listdir(target_root):
        print("[Диспетчер] Структура папок создана. Вызов WinSCP...")
        script_txt_path = os.path.join(local_tmp, "winscp_script.txt")
        
        # Генерируем временный скрипт команд для WinSCP
        # Флаг "put -r" заставит WinSCP скопировать всю папку вместе со вложенной структурой
        winscp_commands = (
            "option batch abort\n"
            "option confirm off\n"
            "open {0}\n"
            "lcd {1}\n"
            "put -r {2}\n" 
            "exit\n"
        ).format(winscp_session, local_tmp, cur_date)
        
        with open(script_txt_path, "w", encoding="utf-8") as f:
            f.write(winscp_commands)
            
        try:
            subprocess.call([winscp_path, "/script={0}".format(script_txt_path)])
            print("[Диспетчер] Структура каталогов успешно перенесена на FTP.")
        except Exception as e:
            print("[Диспетчер] Критический сбой WinSCP: {0}".format(str(e)))
            
        # --- ЭТАП 3: ОЧИСТКА ВРЕМЕННОГО БУФЕРА ---
        print("[Диспетчер] Удаление локальных временных файлов...")
        # Так как внутри папки теперь подкаталоги, используем команду ОС rmdir /s /q
        subprocess.call(["rmdir", "/s", "/q", target_root])
        if os.path.exists(script_txt_path):
            os.remove(script_txt_path)
    else:
        print("[Диспетчер] Бэкапы не создавались. Отправка отменена.")

if __name__ == "__main__":
    main()

