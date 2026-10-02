# -*- coding: utf-8 -*-
# main.py
import os
import sys
import subprocess
import configparser

# Импортируем изолированные модули бэкапа баз данных
import fb_base
import oracle_base

def load_config(base_dir):
    """Считывает настройки из текстового config.ini с поддержкой кириллицы UTF-8"""
    config = configparser.ConfigParser()
    ini_path = os.path.join(base_dir, "config.ini")
    
    if not os.path.exists(ini_path):
        print("[Ошибка] Файл конфигурации {0} не найден!".format(ini_path))
        sys.exit(1)
        
    config.read(ini_path, encoding="utf-8")
    return config

def main():
    # Определяем корневую директорию скрипта для сохранения относительных путей логов
    base_dir = os.path.dirname(os.path.abspath(__file__))
    
    # Загружаем переменные из INI-файла
    cfg = load_config(base_dir)
    local_tmp = cfg.get("paths", "local_tmp")
    winscp_path = cfg.get("ftp", "winscp_path")
    winscp_session = cfg.get("ftp", "winscp_session")
    seven_zip_path = cfg.get("paths", "seven_zip")
    
    # Создаем временную папку для архивов, если её физически нет на диске
    if not os.path.exists(local_tmp):
        os.makedirs(local_tmp)

    # Читаем аргумент командной строки (например, 'firebird' или 'oracle')
    # Если аргумент не передан, по умолчанию ставится 'all' (бэкапить всё последовательно)
    target = sys.argv[1].lower() if len(sys.argv) > 1 else "all"
    print("[Диспетчер] Запуск бэкапа по сценарию: {0}".format(target))

    # --- ЭТАП 1: ЗАПУСК ВЫБРАННЫХ МОДУЛЕЙ СУБД ---
    
    # Если цель 'firebird' или 'all', передаем параметры в модуль Firebird
    if target in ["firebird", "all"]:
        fb_service = cfg.get("services", "firebird")
        fb_files = [p.strip() for p in cfg.get("databases", "firebird_files").split(",")]
        fb_base.make_backup(fb_service, fb_files, local_tmp, base_dir, seven_zip_path)
        
    # If цель 'oracle' или 'all', запускаем модуль Oracle
    if target in ["oracle", "all"]:
        ora_service = cfg.get("services", "oracle")
        ora_files = [p.strip() for p in cfg.get("databases", "oracle_files").split(",")]
        oracle_base.make_backup(ora_service, ora_files, local_tmp, base_dir, seven_zip_path)

    # --- ЭТАП 2: ТРАНСПОРТ НА FTP СЕРВЕР XLIGHT ---
    
    # Сканируем временную папку на наличие сжатых .zip архивов
    zip_files = [f for f in os.listdir(local_tmp) if f.endswith(".zip")]
    
    if zip_files:
        print("[Диспетчер] Обнаружены архивы для отправки. Вызов WinSCP...")
        script_txt_path = os.path.join(local_tmp, "winscp_script.txt")
        
        # Генерируем временный скрипт команд для WinSCP
        winscp_commands = (
            "option batch abort\n"   # Прерывать отправку в случае сетевой ошибки
            "option confirm off\n"   # Отключить интерактивные подтверждения
            "open {0}\n"             # Подключиться к зашифрованной сессии Xlight
            "lcd {1}\n"              # Перейти в локальную временную папку
            "put *\n"                # Загрузить все файлы
            "exit\n"                 # Закрыть сессию
        ).format(winscp_session, local_tmp)
        
        with open(script_txt_path, "w", encoding="utf-8") as f:
            f.write(winscp_commands)
            
        try:
            # Вызываем WinSCP через консольный режим /script
            subprocess.call([winscp_path, "/script={0}".format(script_txt_path)])
            print("[Диспетчер] Все файлы успешно улетели по FTP.")
        except Exception as e:
            print("[Диспетчер] Критический сбой при отправке через WinSCP: {0}".format(str(e)))
            
        # --- ЭТАП 3: ФИНАЛЬНАЯ ОЧИСТКА ВРЕМЕННОЙ ПАПКИ ---
        print("[Диспетчер] Очистка временного буфера...")
        for file in os.listdir(local_tmp):
            try:
                os.remove(os.path.join(local_tmp, file))
            except:
                pass
    else:
        print("[Диспетчер] Временная папка пуста. Отправка на FTP пропущена.")

if __name__ == "__main__":
    main()
