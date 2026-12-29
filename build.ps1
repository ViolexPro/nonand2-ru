$tcl = Join-Path (python -c "import sys; print(sys.base_prefix)") 'tcl'
python -m PyInstaller --onefile --windowed --noupx --name Nonand2-RU --add-data "$tcl/tcl8.6;_tcl_data" --add-data "$tcl/tk8.6;_tk_data" --add-data "ru.xz;." --add-data "data.json;." --add-data "*.diff;." --add-data "bsdiff4-LICENSE.txt;." installer.py
