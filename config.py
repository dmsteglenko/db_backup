# -*- coding: utf-8 -*-
# config.py - Локальные настройки (НЕ отправляются на GitHub)

# --- Настройки отправки на FTP ---
WINSCP_PATH = r"C:\WinSCP\WinSCP.com"
WINSCP_SESSION = "Xlight_Backup_Server"  # Имя зашифрованной сессии в WinSCP

# --- Временная папка для сбора файлов бэкапа ---
LOCAL_TMP = r"C:\Backup_Temp"

# --- Службы СУБД, которыми нужно управлять (Имя службы из services.msc) ---
SERVICES = {
    'firebird': "FirebirdServerDefaultInstance",
    'oracle': "OracleServiceORCL"  # Вместо ORCL укажите ваш SID
}

# --- Пути к исходным файлам баз данных, которые нужно скопировать ---
FIREBIRD_DB_FILES = [
    r"C:\Db\base1.fdb",
    r"C:\Db\base2.fdb"
]

ORACLE_DB_FILES = [
    r"C:\oracle\oradata\ORCL\system01.dbf",
    r"C:\oracle\oradata\ORCL\sysaux01.dbf",
    r"C:\oracle\oradata\ORCL\users01.dbf",
    r"C:\oracle\oradata\ORCL\undotbs01.dbf"
    # Добавьте сюда также .ctl (файлы управления) и .log (лог-файлы)
]
