import os
import queue
import re
import sys
import tempfile
import threading
import tkinter as tk
import winreg
from pathlib import Path
from tkinter import filedialog, ttk
import patch


def locate():
    candidates = [Path(sys.executable).parent]
    steam = [Path(os.environ.get("ProgramFiles(x86)", "C:/Program Files (x86)")) / "Steam"]
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as key:
            steam.append(Path(winreg.QueryValueEx(key, "SteamPath")[0]))
    except OSError:
        pass
    for base in steam:
        libraries = [base]
        try:
            vdf = (base / "steamapps/libraryfolders.vdf").read_text(encoding="utf-8")
            libraries.extend(Path(x.replace("\\\\", "\\")) for x in re.findall(r'"path"\s*"([^"]+)"', vdf))
        except OSError:
            pass
        for library in libraries:
            candidates.append(library / "steamapps/common/nonand2")
    return next((str(p) for p in candidates if (p / "project_nonmp.exe").is_file()), "")


def window():
    app = tk.Tk()
    app.title("nonand2  •  Русификатор")
    app.resizable(False, False)
    app.option_add("*Font", "{Segoe UI} 11")
    panel = ttk.Frame(app, padding=24)
    panel.pack()
    ttk.Label(panel, text="Русификатор nonand2  1.2.0 RC1", font=("Segoe UI", 17, "bold")).pack(anchor="w")
    ttk.Label(panel, text="Меню и диалоги на русском. Перевод машинный с ручной правкой.").pack(anchor="w", pady=(6, 22))
    folder = tk.StringVar(value=locate())
    message = tk.StringVar()
    row = ttk.Frame(panel)
    row.pack(fill="x")
    ttk.Entry(row, textvariable=folder, state="readonly", width=48).pack(side="left", expand=True, fill="x")
    events = queue.Queue()

    def status():
        if not folder.get():
            message.set("Выберите папку с файлом project_nonmp.exe.")
        else:
            message.set("Закройте игру и нажмите «Установить». Перед заменой файлов появится резервная копия.")
        install.configure(state="normal" if folder.get() else "disabled")
        saved = Path(folder.get()) / "Nonand2-RU-backup/resources.assets"
        restore.configure(state="normal" if folder.get() and saved.is_file() else "disabled")

    def choose():
        path = filedialog.askdirectory(title="Выберите папку, где находится project_nonmp.exe")
        if path:
            folder.set(path)
            status()

    def work(path, undo):
        try:
            if not (path / "project_nonmp.exe").is_file() or not (path / "project_nonmp_Data").is_dir():
                raise SystemExit("Игра не найдена. Выберите папку с файлом project_nonmp.exe.")
            patch.apply(path, undo)
            text = ("Исходные файлы восстановлены." if undo else "Готово! Русификатор установлен.") + " Можно запускать игру."
        except SystemExit as error:
            text = str(error)
        except PermissionError:
            text = "Нет доступа к файлам. Закройте игру и проверьте права на папку."
        except FileNotFoundError:
            text = "Не хватает файлов. Проверьте папку игры и резервную копию."
        except Exception as error:
            text = "Не удалось завершить операцию. Сообщите автору код ошибки: " + type(error).__name__
        events.put(text)

    def poll():
        try:
            result = events.get_nowait()
        except queue.Empty:
            app.after(150, poll)
            return
        bar.stop()
        bar.configure(value=0)
        browse.configure(state="normal")
        app.protocol("WM_DELETE_WINDOW", app.destroy)
        status()
        message.set(result)

    def start(undo):
        for button in (browse, install, restore):
            button.configure(state="disabled")
        app.protocol("WM_DELETE_WINDOW", lambda: None)
        message.set("Восстанавливаем файлы…" if undo else "Проверяем файлы и готовим перевод… Не запускайте игру.")
        bar.start()
        threading.Thread(target=work, args=(Path(folder.get()), undo)).start()
        app.after(150, poll)

    browse = ttk.Button(row, text="Выбрать папку…", command=choose)
    browse.pack(side="right", padx=(10, 0))
    ttk.Label(panel, textvariable=message, wraplength=490, width=65, anchor="w").pack(fill="x", pady=15)
    bar = ttk.Progressbar(panel, mode="indeterminate")
    bar.pack(fill="x")
    actions = ttk.Frame(panel)
    actions.pack(fill="x", pady=(18, 0))
    install = ttk.Button(actions, text="Установить", padding=9, command=lambda: start(False))
    restore = ttk.Button(actions, text="Восстановить оригинал", padding=9, command=lambda: start(True))
    install.pack(side="left", expand=True, fill="x")
    restore.pack(side="left", expand=True, fill="x", padx=(10, 0))
    status()
    return app



if __name__ == '__main__':
    if len(sys.argv)==3 and sys.argv[1]=='--test-build':
        try:
            app=window()
            app.withdraw()
            app.update()
            app.destroy()
            with patch.workspace() as t:
                import shutil
                root=Path(t)
                data=root/'project_nonmp_Data'
                data.mkdir()
                for name in patch.DATA:
                    shutil.copyfile(Path(sys.argv[2])/name,data/name)
                for undo in (False,False,True):
                    patch.apply(root,undo)
                    for name,details in patch.DATA.items():
                        assert patch.digest(data/name)==(details[0] if undo else patch.hashlib.sha256(patch.generate(Path(sys.argv[2])/name,name)).hexdigest())
        except BaseException:
            import traceback
            Path('selftest-error.log').write_text(traceback.format_exc(),encoding='utf8')
            raise SystemExit(1)
    else:
        window().mainloop()
