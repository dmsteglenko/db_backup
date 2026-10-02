# -*- coding: utf-8 -*-
# main.py
import os
import subprocess
from datetime import datetime
import config

# Импортируем функции бэкапа из наших дочерних файлов
import fb_base
import oracle_base

def main():
    cur_date = datetime.now().strftime("%Y-%m-%d")
    print("=== ДИСПЕТЧЕР БЭКАПОВ: СТАРТ ДЛЯ {0} ===".format(cur_date))
    
    if not os.path.exists(config.LOCAL_TMP):
        os.makedirs(config.LOCAL_TMP)
        
    # 1. Последовательный запуск бэкапа баз
    print("--> Запуск бэкапа Firebird...")
    fb_base.make_backup()
    
    print("--> Запуск бэкапа Oracle...")
    oracle_base.make_backup()
    
    # 2. Добавление даты к именам скопированных файлов во временной папке
    print("--> Добавление меток даты к файлам...")
    for file in os.listdir(config.LOCAL_TMP):
        file_path = os.path.join(config.LOCAL_TMP, file)
        if os.path.isfile(file_path) and not file.endswith(".txt"):
            name, ext = os.path.splitext(file)
            if cur_date not in name:
                new_name = "{0}_{1}{2}".format(name, cur_date, ext)
                os.rename(file_path, os.path.join(config.LOCAL_TMP, new_name))
                
    # 3. Отправка всей папки на FTP сервер через WinSCP
    print("--> Отправка файлов на Xlight FTP...")
    script_txt_path = os.path.join(config.LOCAL_TMP, "winscp_script.txt")
    
    winscp_commands = (
        "option batch abort\n"
        "option confirm off\n"
        "open {0}\n"
        "lcd {1}\n"
        "put *\n"
        "exit\n"
    ).format(config.WINSCP_SESSION, config.LOCAL_TMP)
    
    with open(script_txt_path, "w") as f:
        f.write(winscp_commands)
        
    try:
        subprocess.call([config.WINSCP_PATH, "/script={0}".format(script_txt_path)])
        print("--> Все файлы успешно переданы по FTP.")
    except Exception as e:
        print("--> ОШИБКА работы WinSCP: {0}".format(str(e)))
        
    # 4. Очистка временной локальной папки
    print("--> Очистка временной папки...")
    for file in os.listdir(config.LOCAL_TMP):
        try:
            os.remove(os.path.join(config.LOCAL_TMP, file))
        except:
            pass
            
    print("=== ДИСПЕТЧЕР БЭКАПОВ: РАБОТА ПОЛНОСТЬЮ ЗАВЕРШЕНА ===")

if __name__ == "__main__":
    main()
