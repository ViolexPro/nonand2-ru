import hashlib, json, shutil, tempfile, subprocess
from pathlib import Path
import bsdiff4
from revision import revise

ROOT = Path(__file__).parent
DATA = json.loads((ROOT/'data.json').read_text())

PREVIOUS = {'resources.assets': '6f641fa522a0ba82a6ae82156f5d540ace8cd10a4d2d5da462aa7e78677da62f', 'sharedassets0.assets': 'a18c985826f441714e7c564e6726dc5c81de1ebbca976c3ec3bb809473a64453'}

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

LOCAL = {'resources.assets': '210f4808a4ce8d7d52a4f2ae41895127d7709e8ad7db202995a0cb02625f97aa', 'sharedassets0.assets': '43447c224b3eabdaf7785eaed2e11d3be284329a20ca9f9daa1e75c50b2f20c7'}

def generate(saved, name):
    original, legacy, spans, edits = DATA[name]
    buf = bytearray(saved.read_bytes())
    if hashlib.sha256(buf).hexdigest() != original:
        raise SystemExit('Резервная копия отличается от оригинала.')
    source = b''.join(buf[i:i+n] for i,n in spans)
    for i,value in edits:
        buf[i] = value
    buf.extend(bsdiff4.patch(source, (ROOT/(name+'.diff')).read_bytes()))
    if hashlib.sha256(buf).hexdigest() != legacy:
        raise SystemExit('Не удалось проверить базовый патч.')
    return revise(buf, name, spans)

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
            if current == original and undo:
                continue
            ready = stage/name
            if current == original and not saved.exists():
                backup.mkdir(exist_ok=True)
                shutil.copyfile(dest, stage/'backup')
                (stage/'backup').rename(saved)
            if not saved.is_file() or digest(saved) != original:
                raise SystemExit('Нужны оригинальные файлы совместимой версии. Проверьте файлы игры в Steam.')
            known = (original, PREVIOUS[name], translated, LOCAL[name])
            if not undo or current not in known:
                payload = generate(saved, name)
                expected = hashlib.sha256(payload).hexdigest()
                if current == expected and not undo:
                    continue
                if current not in known and current != expected:
                    raise SystemExit('Другая версия игры или изменённые файлы. Установка отменена.')
            if undo:
                shutil.copyfile(saved, ready)
                expected = original
            else:
                ready.write_bytes(payload)
                del payload
            if digest(ready) != expected:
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
