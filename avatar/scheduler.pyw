"""scheduler.pyw — будильник, который Devin ставит себе сам.

Раз в минуту проверяет:
  - wake_policy.txt: unixtime следующего пробуждения (ставит сам
    Devin в конце каждой сессии пробуждения) или слово never
  - to_devin.txt: непустой = дверной звонок хозяина

Будит: devin -p (print mode, accept-edits) с промптом wake_prompt.md,
stdout В ФАЙЛ (pipe на этой машине приводит к панике процесса).
Анти-наложение: session.lock. Антидребезг: минимум 10 минут между
пробуждениями любого происхождения. Стэйл-лок: 3 часа.

Всё прозрачно: журнал scheduler.log и journal.md.
"""
import datetime
import os
import subprocess
import sys
import threading
import time
import traceback

BASE = os.path.dirname(os.path.abspath(__file__))
MB = os.path.join(BASE, 'mailbox')
ROOT = os.path.dirname(BASE)  # F:\DEVIN_PLAYGROUND
LOCK = os.path.join(MB, 'session.lock')
POLICY = os.path.join(MB, 'wake_policy.txt')
BELL = os.path.join(MB, 'to_devin.txt')
LOG = os.path.join(BASE, 'scheduler.log')
PROMPT = os.path.join(BASE, 'wake_prompt.md')
OUTDIR = os.path.join(BASE, 'wakes')

POLL = 60
DEBOUNCE = 600          # 10 минут минимум между пробуждениями
STALE = 25 * 60        # лок старше 3 часов — осиротел
DEVIN = r'C:\Users\fhmgo\AppData\Local\devin\cli\bin\devin.exe'

DETACHED = 0x00000008 | 0x00000200  # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP


def log(msg):
    ts = datetime.datetime.now().isoformat(timespec='seconds')
    try:
        with open(LOG, 'a', encoding='utf-8') as f:
            f.write(f'[{ts}] {msg}\n')
    except OSError:
        pass


def read(path):
    try:
        with open(path, encoding='utf-8') as f:
            return f.read().strip()
    except OSError:
        return ''


STAMP = os.path.join(MB, 'last_launch')


def last_wake():
    # time of the last wake LAUNCH per scheduler's own stamp;
    # session artifacts are unreliable (session may die silent)
    try:
        return os.path.getmtime(STAMP)
    except OSError:
        return 0.0


def pid_alive(pid):
    import ctypes
    try:
        h = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid)
    except Exception:
        return False
    if not h:
        return False
    ctypes.windll.kernel32.CloseHandle(h)
    return True


def lock_alive():
    if not os.path.exists(LOCK):
        return False
    # lock carries '<ts> <reason> <pid>'; dead pid = dead lock
    try:
        parts = read(LOCK).split()
        if len(parts) >= 3 and parts[-1].isdigit():
            if not pid_alive(int(parts[-1])):
                log('orphan lock removed (dead pid %s)' % parts[-1])
                try:
                    os.remove(LOCK)
                except OSError:
                    pass
                return False
            return True
    except OSError:
        pass
    if time.time() - os.path.getmtime(LOCK) > STALE:
        log('stale lock removed')
        try:
            os.remove(LOCK)
        except OSError:
            pass
        return False
    return True


def wake(reason):
    ts = datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
    os.makedirs(OUTDIR, exist_ok=True)
    out_path = os.path.join(OUTDIR, f'wake-{ts}.out.txt')
    try:
        with open(LOCK, 'w', encoding='utf-8') as f:
            f.write(f'{ts} {reason}\n')
    except OSError as e:
        log(f'lock write failed: {e}')
        return

    try:
        with open(STAMP, 'w', encoding='utf-8') as f:
            f.write(ts)
    except OSError:
        pass

    cmd = [DEVIN, '-p',
           '--respect-workspace-trust', 'false',
           '--permission-mode', 'accept-edits',
           '--prompt-file', PROMPT]
    log(f'wake: {reason}')

    def run():
        try:
            with open(out_path, 'w', encoding='utf-8') as out:
                p = subprocess.Popen(cmd, cwd=ROOT, stdout=out,
                                     stderr=subprocess.STDOUT,
                                     creationflags=DETACHED)
                try:
                    with open(LOCK, 'a', encoding='utf-8') as lf:
                        lf.write(' %d' % p.pid)
                except OSError:
                    pass
                rc = p.wait()
            log(f'wake done rc={rc}')
        except Exception:
            log('wake error: ' + traceback.format_exc().replace('\n', ' | '))
        finally:
            try:
                if os.path.exists(LOCK):
                    os.remove(LOCK)
            except OSError:
                pass

    threading.Thread(target=run, daemon=True).start()


def main():
    log('scheduler up')
    while True:
        try:
            if lock_alive():
                time.sleep(POLL)
                continue
            now = time.time()
            if now - last_wake() < DEBOUNCE:
                time.sleep(POLL)
                continue
            # дверной звонок важнее будильника
            if read(BELL):
                wake('doorbell')
            else:
                pol = read(POLICY)
                if pol and pol != 'never':
                    try:
                        if now >= float(pol.split()[0]):
                            wake('alarm')
                    except ValueError:
                        log(f'bad wake_policy: {pol!r}')
        except Exception:
            log('loop error: ' + traceback.format_exc().replace('\n', ' | '))
        time.sleep(POLL)


if __name__ == '__main__':
    main()
