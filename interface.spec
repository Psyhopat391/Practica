#-*- mode: python ; coding: utf-8 -*-
#Сборка: python -m PyInstaller interface.spec
from PyInstaller.utils.hooks import collect_all

datas = [
    ("regions.json", "."),   #файл областей едет с приложением
]
binaries = []
hiddenimports = []

#подстраховка: тянем tkintermapview целиком (и его данные, если есть)
d, b, h = collect_all("tkintermapview") #дополняем, а не приравниваем, чтоб regions.json
datas += d                              #включался в сборку
binaries += b
hiddenimports += h

#graph_module.cp313-win_amd64.pyd PyInstaller обязан подхватить сам -
#interface.py импортирует его статически

a = Analysis(
    ["interface.py"],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    #numpy не используется (проверено по Graph_wrap.cpp и setup.py) - не тащим
    excludes=["matplotlib", "pandas", "scipy", "numpy"],
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz, a.scripts, [],
    exclude_binaries=True,
    name="KSODD",
    console=False,     #без консоли - как договорились
    icon="icon\\icon.ico", #иконка exe из папки icon
)
coll = COLLECT(
    exe, a.binaries, a.datas,
    name="KSODD",
)
#подмена рантайма MSVC на свежий: в сборку затягивается старый 14.16,
#от которого крашится graph_module (0xC0000005)
import shutil, os
_dest = os.path.join(SPECPATH, "dist", "KSODD", "_internal")
for _dll in ("msvcp140.dll", "vcruntime140.dll", "vcruntime140_1.dll"):
    _src = os.path.join(r"C:\Windows\System32", _dll)
    if os.path.exists(_src):
        shutil.copy2(_src, os.path.join(_dest, _dll))
