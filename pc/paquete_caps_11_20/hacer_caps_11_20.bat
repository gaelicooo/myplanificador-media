@echo off
cd /d "%~dp0shorts2d"
set PYTHONIOENCODING=utf-8
for %%C in (cap11_electrico cap12_vacio cap13_brujula cap14_luces cap15_calefaccion cap16_alerones cap17_profundidad cap18_aceite cap19_elt cap20_cebador) do python motor.py guiones\%%C\guion.json --fotos > listos\log_%%C.txt 2>&1
echo HECHO > listos\HECHO_caps_11_20.txt
