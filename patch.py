import hashlib, json, shutil, tempfile, subprocess
from pathlib import Path
import bsdiff4

ROOT = Path(__file__).parent
DATA = json.loads((ROOT/'data.json').read_text())

PREVIOUS = {'resources.assets': '6f641fa522a0ba82a6ae82156f5d540ace8cd10a4d2d5da462aa7e78677da62f', 'sharedassets0.assets': 'a18c985826f441714e7c564e6726dc5c81de1ebbca976c3ec3bb809473a64453'}

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def apply(path, undo=False):
    if b'project_nonmp.exe' in subprocess.check_output(['tasklist.exe','/FI','IMAGENAME eq project_nonmp.exe'], creationflags=subprocess.CREATE_NO_WINDOW).lower():
        raise SystemExit('Закройте игру перед установкой или восстановлением.')
    folder = path/'project_nonmp_Data'
    backup = path/'Nonand2-RU-backup'
    with workspace(folder) as temp:
        stage = Path(temp)
        changes = []
        for name,(original,translated,spans,edits) in DATA.items():
            dest = folder/name
            current = digest(dest)
            saved = backup/name
            if current == (original if undo else translated):
                if not undo and not saved.exists():
                    raise SystemExit('Перевод уже установлен. Оригиналы можно вернуть через проверку файлов Steam.')
                continue
            if current not in (PREVIOUS[name], translated if undo else original):
                raise SystemExit('Другая версия игры или изменённые файлы. Установка отменена.')
            if current == PREVIOUS[name] and not saved.exists():
                raise SystemExit("Для обновления нужна резервная копия исходной игры. Проверьте файлы в Steam.")
            ready = stage/name
            if undo:
                shutil.copyfile(saved, ready)
            else:
                backup.mkdir(exist_ok=True)
                if not saved.exists():
                    shutil.copyfile(dest, stage/'backup')
                    (stage/'backup').rename(saved)
                if digest(saved) != original:
                    raise SystemExit('Резервная копия отличается от оригинала.')
                buf = bytearray(saved.read_bytes())
                source = b''.join(buf[i:i+n] for i,n in spans)
                for i,value in edits:
                    buf[i] = value
                buf.extend(bsdiff4.patch(source, (ROOT/(name+'.diff')).read_bytes()))
                ready.write_bytes(buf)
            if digest(ready) != (original if undo else translated):
                raise SystemExit('Проверка подготовленных файлов не пройдена.')
            changes.append((dest,ready,current))
        done = []
        try:
            for dest,ready,current in changes:
                if digest(dest) != current:
                    raise SystemExit('Файлы игры изменились во время установки.')
                old = stage/(dest.name+'.old')
                shutil.copyfile(dest,old)
                ready.replace(dest)
                done.append((old,dest))
        except BaseException:
            for old,dest in reversed(done):
                old.replace(dest)
            raise

from contextlib import contextmanager
import time

@contextmanager
def workspace(folder=None):
    stage = Path(tempfile.mkdtemp(dir=folder)).resolve()
    try:
        yield stage
    finally:
        # Windows can hold recently replaced files open briefly.
        for delay in (0.1,0.2,0.5,1,2,3):
            try:
                shutil.rmtree(stage)
                break
            except FileNotFoundError:
                break
            except OSError as exc:
                if exc.winerror not in (5,32,145):
                    raise
                time.sleep(delay)
        else:
            shutil.rmtree(stage)
