# -*- coding: utf-8 -*-
# main.py
import os
import sys
import subprocess
import configparser

import fb_base
import oracle_base

def load_config(base_dir):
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
    
    if not os.path.exists(local_tmp):
        os.makedirs(local_tmp)

    # Определяем, какой бэкап запустить (читаем аргумент из командной строки Windows)
    # Системный шедулер будет передавать этот параметр при вызове
    target = sys.argv[1].lower() if len(sys.argv) > 1 else "all"

    print("[Диспетчер] Цель бэкапа: {0}".format(target))

    # 1. Запуск выбранных модулей СУБД
    if target in ["firebird", "all"]:
        fb_service = cfg.get("services", "firebird")
        fb_files = [p.strip() for p in cfg.get("databases", "firebird_files").split(",")]
        fb_base.make_backup(fb_service, fb_files, local_tmp, base_dir)
        
    if target in ["oracle", "all"]:
        ora_service = cfg.get("services", "oracle")
        ora_files = [p.strip() for p in cfg.get("databases", "oracle_files").split(",")]
        oracle_base.make_backup(ora_service, ora_files, local_tmp, base_dir)

    # 2. Отправка собранного на FTP (выполняется только если в папке что-то появилось)
    zip_files = [f for f in os.listdir(local_tmp) if not f.endswith(".txt")]
    if zip_files:
        print("[Диспетчер] Отправка файлов на FTP через WinSCP...")
        script_txt_path = os.path.join(local_tmp, "winscp_script.txt")
        winscp_commands = (
            "option batch abort\n"
            "option confirm off\n"
            "open {0}\n"
            "lcd {1}\n"
            "put *\n"
            "exit\n"
        ).format(winscp_session, local_tmp)
        
        with open(script_txt_path, "w") as f:
            f.write(winscp_commands)
            
        try:
            subprocess.call([winscp_path, "/script={0}".format(script_txt_path)])
            print("[Диспетчер] Транспорт завершен успешно.")
        except Exception as e:
            print("[Диспетчер] ОШИБКА работы WinSCP: {0}".format(str(e)))
            
        # 3. Очистка временной папки
        for file in os.listdir(local_tmp):
            try:
                os.remove(os.path.join(local_tmp, file))
            except:
                pass
    else:
        print("[Диспетчер] Папка пуста. Отправка на FTP не требуется.")

if __name__ == "__main__":
    main()
