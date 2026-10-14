# -*- coding: utf-8 -*-
# main.py
import os
import sys
import subprocess
import configparser
import shutil  # Добавляем стандартный модуль для надежного удаления папок
from datetime import datetime

# Импортируем наши модули бэкапа
import fb_base
import oracle_base
# ИНСТРУКЦИЯ ДЛЯ НОВОГО МОДУЛЯ: Если у вас появится новая СУБД (например, MS SQL),
# создайте файл mssql_base.py и импортируйте его сюда аналогичной строчкой:
# import mssql_base

def load_config(base_dir):
    """Чтение конфигурационного INI-файла с поддержкой UTF-8"""
    config = configparser.ConfigParser()
    # Находим config.ini в той же папке, где лежит main.py
    ini_path = os.path.join(base_dir, "config.ini")
    
    if not os.path.exists(ini_path):
        print("[Диспетчер] КРИТИЧЕСКАЯ ОШИБКА: Файл конфигурации {0} не найден!".format(ini_path))
        sys.exit(1)
        
    config.read(ini_path, encoding="utf-8")
    return config

def main():
    # Определяем корневую директорию скрипта для логов
    base_dir = os.path.dirname(os.path.abspath(__file__))
    
    # Загружаем настройки
    cfg = load_config(base_dir)
    local_tmp = cfg.get("paths", "local_tmp")
    winscp_path = cfg.get("ftp", "winscp_path")
    winscp_session = cfg.get("ftp", "winscp_session")
    seven_zip_path = cfg.get("paths", "seven_zip")
    
    # Формируем имя корневой папки бэкапа с текущей датой (например, C:\Backup_Temp\2026-10-03)
    cur_date = datetime.now().strftime("%Y-%m-%d")
    target_root = os.path.join(local_tmp, cur_date)
    
    # Создаем временную папку для архивов, если её физически нет на диске
    if not os.path.exists(target_root):
        os.makedirs(target_root)

    # Определяем, какой бэкап запустить (читаем аргумент из командной строки Windows)
    # Системный шедулер будет передавать этот параметр при вызове (all / firebird / oracle)
    target = sys.argv[1].lower() if len(sys.argv) > 1 else "all"
    print("[Диспетчер] Запуск бэкапа по сценарию: {0}".format(target))


    # --- БЛОК ПРОВЕРКИ СВОБОДНОГО МЕСТА НА ДИСКЕ ПЕРЕД НАЧАЛОМ БЭКАПА ---
    # Собираем все маски/пути файлов в зависимости от сценария запуска
    active_patterns = []
    if target in ["firebird", "all"]:
        active_patterns.extend([p.strip() for p in cfg.get("databases", "firebird_files").split(",")])
    if target in ["oracle", "all"]:
        active_patterns.extend([p.strip() for p in cfg.get("databases", "oracle_files").split(",")])
        
    # Считаем суммарный размер всех найденных файлов БД
    total_db_size = 0
    for pattern in active_patterns:
        # Если в конфигурации указан точный путь к файлу
        if os.path.isfile(pattern):
            total_db_size += os.path.getsize(pattern)
        # Если указана папка, суммируем её содержимое
        elif os.path.isdir(pattern):
            for root, dirs, files_in_dir in os.walk(pattern):
                for f in files_in_dir:
                    fp = os.path.join(root, f)
                    if os.path.isfile(fp):
                        total_db_size += os.path.getsize(fp)

    # Рассчитываем необходимый объем с запасом (коэффициент 0.4 под сжатие -mx1 + 10 ГБ запаса)
    # Переводим байты в гигабайты для удобства и наглядности
    required_space = int((total_db_size * 0.4) + (10 * 1024 * 1024 * 1024))
    
    # Получаем информацию о диске, на котором находится временная папка бэкапа
    disk_info = shutil.disk_usage(local_tmp)
    free_space = disk_info.free

    # Сравниваем свободное место с расчетным значением
    if free_space < required_space:
        print("[Диспетчер] КРИТИЧЕСКАЯ ОШИБКА: Недостаточно места на диске {0}!".format(os.path.splitdrive(local_tmp)[0]))
        print("[Диспетчер] Требуется минимум: {0:.2f} ГБ, доступно: {1:.2f} ГБ.".format(required_space / (1024**3), free_space / (1024**3)))
        print("[Диспетчер] Выполнение бэкапа прервано для предотвращения сбоя системы.")
        sys.exit(1)
    else:
        print("[Диспетчер] Проверка места успешна. На диске доступно {0:.2f} ГБ. Требуется около {1:.2f} ГБ.".format(free_space / (1024**3), required_space / (1024**3)))
    # --- КОНЕЦ БЛОКА ПРОВЕРКИ ---


    # --- ЭТАП 1: ЗАПУСК ВЫБРАННЫХ МОДУЛЕЙ СУБД ---
    
    # Если цель 'firebird' или 'all', передаем параметры в модуль Firebird
    if target in ["firebird", "all"]:
        fb_service = cfg.get("services", "firebird")
        # Извлекаем пути/маски файлов и очищаем пробелы вокруг них
        fb_patterns = [p.strip() for p in cfg.get("databases", "firebird_files").split(",")]
        fb_base.make_backup(fb_service, fb_patterns, target_root, base_dir, seven_zip_path)
        
    # Если цель 'oracle' или 'all', запускаем модуль Oracle
    if target in ["oracle", "all"]:
        ora_service = cfg.get("services", "oracle")
        ora_patterns = [p.strip() for p in cfg.get("databases", "oracle_files").split(",")]
        oracle_base.make_backup(ora_service, ora_patterns, target_root, base_dir, seven_zip_path)

    # ИНСТРУКЦИЯ ДЛЯ НОВОГО МОДУЛЯ: Чтобы интегрировать новую СУБД (например, mssql), добавьте сюда такой блок:
    # if target in ["mssql", "all"]:
    #     ms_service = cfg.get("services", "mssql")
    #     ms_patterns = [p.strip() for p in cfg.get("databases", "mssql_files").split(",")]
    #     mssql_base.make_backup(ms_service, ms_patterns, target_root, base_dir, seven_zip_path)

    # --- ЭТАП 2: ОТПРАВКА СТРУКТУРЫ НА FTP ЧЕРЕЗ WINSCP ---
    # Проверяем, появились ли внутри папки даты какие-либо подкаталоги СУБД
    if os.path.exists(target_root) and os.listdir(target_root):
        print("[Диспетчер] Обнаружены папки для отправки. Вызов WinSCP...")
        script_txt_path = os.path.join(local_tmp, "winscp_script.txt")
        
        # ГЕНЕРИРУЕМ СЦЕНАРИЙ ДЛЯ WINSCP
        # Наш ручной тест доказал: команда "put {имя_папки}" сама рекурсивно копирует всё дерево каталогов!
        winscp_commands = (
            "option batch abort\n"   # Прерывать отправку в случае сетевой ошибки
            "option confirm off\n"   # Отключить интерактивные подтверждения
            "open {0}\n"             # Подключиться к зашифрованной сессии Xlight
            "lcd {1}\n"              # Перейти в локальную временную папку
            "put {2}\n"              # Отправить папку с датой (структура внутри воссоздастся сама)
            "exit\n"                 # Закрыть сессию
        ).format(winscp_session, local_tmp, cur_date)
        
        with open(script_txt_path, "w", encoding="utf-8") as f:
            f.write(winscp_commands)
            
        try:
            # Вызываем WinSCP через консольный режим /script
            result = subprocess.call([winscp_path, "/script={0}".format(script_txt_path)])
            if result == 0:
                print("[Диспетчер] Структура каталогов успешно перенесена на FTP.")
            else:
                print("[Диспетчер] ОШИБКА: WinSCP вернул код ошибки {0}.".format(result))
        except Exception as e:
            print("[Диспетчер] Критический сбой при отправке через WinSCP: {0}".format(str(e)))
            
        # --- ЭТАП 3: ФИНАЛЬНАЯ ОЧИСТКА ВРЕМЕННОЙ ПАПКИ ---
        print("[Диспетчер] Удаление локальных временных файлов...")
        # Безопасно и чисто удаляем папку даты со всеми вложенными каталогами СУБД
        if os.path.exists(target_root):
            try:
                shutil.rmtree(target_root)
                print("[Диспетчер] Локальный буфер успешно очищен.")
            except Exception as e:
                print("[Диспетчер] Ошибка при очистке буфера: {0}".format(str(e)))
                
        if os.path.exists(script_txt_path):
            os.remove(script_txt_path)
    else:
        print("[Диспетчер] Временная папка пуста. Отправка на FTP пропущена.")

if __name__ == "__main__":
    main()
