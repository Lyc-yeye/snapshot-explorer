"""Native build, bilingual GUI self-check and distributable archive creation."""
import hashlib
import importlib.metadata as metadata
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import tarfile
import zipfile
import requests

ROOT=Path(__file__).resolve().parent
FONT_REVISION='f8d157532fbfaeda587e826d4cd5b21a49186f7c'
FONT_ROOT=f'https://raw.githubusercontent.com/notofonts/noto-cjk/{FONT_REVISION}/Sans/'


def public_file(url,path):
    if path.exists():return
    response=requests.get(url,timeout=(15,90));response.raise_for_status()
    path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(response.content)


def licenses(destination):
    destination.mkdir(parents=True,exist_ok=True)
    notes=['Third-party software bundled for this native build:','']
    packages=['numpy','matplotlib','requests','h5py','Pillow','contourpy','cycler','fonttools',
              'kiwisolver','packaging','python-dateutil','six','urllib3','idna','charset-normalizer',
              'certifi','pyinstaller','defusedxml','openpyxl','et_xmlfile']
    for package in packages:
        try:dist=metadata.distribution(package)
        except metadata.PackageNotFoundError:continue
        notes.append(f'{package} {dist.version}')
        for entry in dist.files or []:
            if re.match(r'(?i)^(licen[sc]e|copying|notice)',Path(str(entry)).name):
                path=Path(dist.locate_file(entry))
                if path.is_file() and path.suffix not in ('.py','.pyc') and path.stat().st_size<1_000_000:
                    shutil.copyfile(path,destination/(package+'__'+str(entry).replace('/','__').replace('\\','__')))
    # Keep CPython/Tcl/Tk notices already maintained in the source distribution.
    for path in (ROOT/'THIRD_PARTY_LICENSES').iterdir():
        if path.is_file():shutil.copyfile(path,destination/path.name)
    public_file(FONT_ROOT+'LICENSE',destination/'NotoSansCJK_OFL.txt')
    notes+=['','Bundled Noto Sans CJK SC font: SIL Open Font License 1.1.',
            'https://github.com/notofonts/noto-cjk','',f'Python {platform.python_version()}',
            f'Build platform: {platform.system()} {platform.machine()}']
    (destination.parent/'THIRD_PARTY_NOTICES.txt').write_text('\n'.join(notes)+'\n',encoding='utf8')


def main():
    os.chdir(ROOT)
    system=platform.system()
    machine=platform.machine().lower()
    arch='arm64' if machine in ('arm64','aarch64') else 'x86_64'
    label={'Darwin':'macOS','Linux':'Linux','Windows':'Windows'}[system]
    name=f'SnapshotExplorer-{label}-{arch}'
    resources=ROOT/'build/native-resources'
    fonts=resources/'fonts'
    public_file(FONT_ROOT+'OTF/SimplifiedChinese/NotoSansCJKsc-Regular.otf',fonts/'NotoSansCJKsc-Regular.otf')
    licenses(resources/'licenses')
    from PyInstaller.__main__ import run
    args=['--clean','--noconfirm','--name','SnapshotExplorer',
          '--hidden-import','PIL._tkinter_finder',
          '--onedir' if system=='Darwin' else '--onefile']
    if system in ('Windows','Darwin'):args+=['--windowed']
    if system=='Darwin':args+=['--target-architecture',arch,'--osx-bundle-identifier','io.github.lycyeye.snapshotexplorer']
    for source,target in [('catalog.json','.'),('USAGE_AND_DATA.md','.'),('QUICK_START.md','.'),
                          ('QUICK_START_EN.md','.'),('examples','examples'),(str(fonts),'fonts'),
                          (str(resources/'licenses'),'THIRD_PARTY_LICENSES'),
                          (str(resources/'THIRD_PARTY_NOTICES.txt'),'.')]:
        args+=['--add-data',source+os.pathsep+target]
    for module in ['lxml','pandas','scipy','torch','tensorflow','IPython','pytest','PyQt5','PySide6']:
        args+=['--exclude-module',module]
    args+=['app.py'];run(args)
    dist=ROOT/'dist'
    executable=(dist/'SnapshotExplorer.app/Contents/MacOS/SnapshotExplorer' if system=='Darwin'
                else dist/('SnapshotExplorer.exe' if system=='Windows' else 'SnapshotExplorer'))
    report=ROOT/'build/native.self-test.txt'
    subprocess.run([str(executable),'--lang','en','--self-test',str(report)],check=True,timeout=180)
    if not report.read_text(encoding='utf8').startswith('PASS:'):raise RuntimeError('Packaged self-check did not pass.')
    stage=ROOT/'build'/name;stage.mkdir(exist_ok=True)
    if system=='Darwin':
        shutil.copytree(dist/'SnapshotExplorer.app',stage/'SnapshotExplorer.app',symlinks=True,dirs_exist_ok=True)
    else:shutil.copy2(executable,stage/executable.name)
    for filename in ['README.md','QUICK_START.md','QUICK_START_EN.md','USAGE_AND_DATA.md','VALIDATION.md','LICENSE']:
        shutil.copyfile(ROOT/filename,stage/filename)
    shutil.copytree(resources/'licenses',stage/'THIRD_PARTY_LICENSES',dirs_exist_ok=True)
    shutil.copyfile(resources/'THIRD_PARTY_NOTICES.txt',stage/'THIRD_PARTY_NOTICES.txt')
    shutil.copyfile(report,stage/'VERIFIED.txt')
    shutil.copytree(ROOT/'examples',stage/'examples',dirs_exist_ok=True)
    bundle=ROOT/'bundle';bundle.mkdir(exist_ok=True)
    if system=='Linux':
        archive=bundle/(name+'.tar.gz')
        with tarfile.open(archive,'w:gz') as file:file.add(stage,arcname=name)
    elif system=='Darwin':
        archive=bundle/(name+'.zip')
        subprocess.run(['ditto','-c','-k','--sequesterRsrc','--keepParent',str(stage),str(archive)],check=True)
    else:
        archive=bundle/(name+'.zip')
        with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as file:
            for path in stage.rglob('*'):
                if path.is_file():file.write(path,str(path.relative_to(stage.parent)))
    (bundle/(archive.name+'.sha256')).write_text(hashlib.sha256(archive.read_bytes()).hexdigest()+'  '+archive.name+'\n',encoding='ascii')
    print(f'Native package verified: {archive.name}',flush=True)


if __name__=='__main__':main()
