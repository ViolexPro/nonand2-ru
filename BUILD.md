# Сборка установщика

Этот раздел нужен только разработчикам. [Готовый установщик для игроков](https://github.com/ViolexPro/nonand2-ru/releases/latest/download/Nonand2-RU.exe).

Для 1.2.0 использовались Windows x64, Python 3.10 с Tcl/Tk, bsdiff4 1.4.4 и PyInstaller 6.10.0. Из каталога проекта в PowerShell выполните

```powershell
python -m pip install bsdiff4==1.4.4 pyinstaller==6.10.0
./build.ps1
```

Результат сборки — `dist/Nonand2-RU.exe`. Для самопроверки закройте игру и передайте установщику аргумент `--test-build` и путь к папке с оригинальными resources.assets и sharedassets0.assets совместимой версии. Проверка выполняется на временных копиях.
