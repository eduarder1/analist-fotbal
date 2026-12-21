"""Local snapshots and validated publication of generated data."""
from contextlib import contextmanager
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED
import json
import re
import shutil
import os

PATTERN = re.compile(r"(?:[0-9]{4}(?:\.open)?\.(?:csv|json)|(?:baseline|evaluation|quality|fpl|players|context|bulletin|research)-[0-9]{4}\.json|xg-[0-9]{4}\.csv|(?:ziua|preferences|live|lineups|verified|espn|profiles|backtest)\.json|fixtures\.csv|details\.json|shots-[0-9]{4}\.csv|metrics\.zip|Analist-fotbal\.html|(?:buletin|raport|loturi|tactica)\.md)")


def inventory(root):
    return {p.name:sha256(p.read_bytes()).hexdigest() for p in root.iterdir()
            if PATTERN.fullmatch(p.name) and p.is_file() and not p.is_symlink()}


def snapshot(root,files):
    folder=root/"backups"
    folder.mkdir(exist_ok=True)
    tag=datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    path=folder/(tag+".zip")
    with ZipFile(path,"x",compression=ZIP_DEFLATED) as z:
        z.writestr("manifest.json",json.dumps(files))
        z.writestr("times.json",json.dumps({n:(root/n).stat().st_mtime_ns for n in files}))
        for name in files:
            z.write(root/name,name)
    with ZipFile(path) as z:
        verify(z)
    return path


def verify(z):
    files=json.loads(z.read("manifest.json"))
    for name,digest in files.items():
        if not PATTERN.fullmatch(name) or sha256(z.read(name)).hexdigest()!=digest:
            raise ValueError("Invalid snapshot: "+name)
    return files


def restore(path,dest):
    """Restore only to a new directory, never overwrite a live ledger."""
    with ZipFile(path) as z:
        files=verify(z)
        times=json.loads(z.read('times.json'))
        dest.mkdir(parents=True,exist_ok=False)
        for name in files:
            (dest/name).write_bytes(z.read(name))
            os.utime(dest/name,ns=(times[name],times[name]))
    return len(files)


def protect(old,new):
    for name in inventory(old):
        if not re.fullmatch(r"[0-9]{4}\.json",name):
            continue
        before=json.loads((old/name).read_bytes())
        after=json.loads((new/name).read_bytes())
        for match,r in before.items():
            current=after.get(match,{})
            if match not in after or any(r.get(k)!=current.get(k) for k in
                    ("prob","pick","odds","kickoff","created","model","experimental")):
                raise ValueError("Frozen forecast modified: "+match)
            if current.get("quotes",[])[:len(r.get("quotes",[]))]!=r.get("quotes",[]):
                raise ValueError("Price history modified: "+match)


@contextmanager
def transaction(root):
    root.mkdir(exist_ok=True,parents=True)
    lock=root/".update.lock"
    lock.touch(exist_ok=False)
    try:
        before=inventory(root)
        backup=snapshot(root,before) if before else None
        with TemporaryDirectory(dir=root) as tmp:
            stage=Path(tmp)
            for name in before:
                shutil.copy2(root/name,stage/name)
            yield stage
            protect(root,stage)
            after=inventory(stage)
            if before!=inventory(root) or before.keys()-after.keys():
                raise ValueError("Data changed during update")
            changes={n:{"previous":before.get(n),"current":v} for n,v in after.items() if before.get(n)!=v}
            event=dict(time=datetime.now(timezone.utc).isoformat(),backup=backup.name if backup else None,changes=changes)
            written=[]
            try:
                for name in changes:
                    (stage/name).replace(root/name)
                    written.append(name)
                for name in after.keys() & before.keys()-changes.keys():
                    shutil.copystat(stage/name,root/name)
                with (root/"changes.jsonl").open("a",encoding="utf8") as f:
                    f.write(json.dumps(event)+"\n")
            except BaseException:
                if backup:
                    restore(backup,stage/"rollback")
                for name in written:
                    if name in before:
                        (stage/"rollback"/name).replace(root/name)
                    else:
                        (root/name).unlink()
                raise
    finally:
        lock.unlink(missing_ok=True)


if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("archive",type=Path)
    parser.add_argument("destination",type=Path)
    args=parser.parse_args()
    print(restore(args.archive,args.destination),"files restored")
