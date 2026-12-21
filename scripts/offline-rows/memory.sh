#!/bin/bash
set -euo pipefail
umask 077
src=$(cd "$(dirname "$0")" && pwd)
db=$1
out=$2
export GOMAXPROCS=3 GOWORK=off HGRN_IMAGE="$3"
limit=${4:-512}
case $limit in
512) cases=(0 1 32 128 256 512 513) ;;
2048) cases=(512 1024 2048 2049) ;;
*) exit 2 ;;
esac
mkdir "$out"
cd "$db"
pkg=$(mktemp -d "$db/experiments/evidence/grmem.XXXXXXXX")
trap 'rm -rf "$pkg"' EXIT
cp experiments/evidence/graphrows/*.{m,metal,go} "$src/memory/memory_test.go" "$pkg/"
python3 - "$pkg" "$limit" <<'PY'
from pathlib import Path
import sys
pkg=Path(sys.argv[1])
for name, line, msg in [
('graphrows_darwin.m','if(!ok){','fprintf(stderr,"DEVICE_OPEN %llu\\n",(unsigned long long)b->device.currentAllocatedSize);'),
('graphrows_darwin.m','[cmd commit];','fprintf(stderr,"DEVICE_RUN %u %llu\\n",n,(unsigned long long)b->device.currentAllocatedSize);'),
('provider.go','if len(ids) > 512 {','fmt.Println("ENCODED",len(ids))')]:
    path=pkg/name
    s=path.read_text()
    assert s.count(line)==1
    path.write_text(s.replace(line,msg+'\n'+line))
if sys.argv[2]=='2048':
    for name in ['provider.go','metal_darwin.go','graphrows_darwin.m','memory_test.go']:
        path=pkg/name
        s=path.read_text()
        assert '512' in s
        path.write_text(s.replace('512','2048').replace('513','2049'))
PY
go test -c -tags graphmetal,noui,nolocalllm -o "$out/probe" "$pkg"
for n in "${cases[@]}";do
    ROW_TOKENS=$n /usr/bin/time -l "$out/probe" -test.v -test.run '^TestMemoryWindow$' > "$out/$n.log" 2>&1
done
python3 - "$out" "$limit" "${cases[@]}" <<'PY'
import sys,csv,re
from pathlib import Path
out=Path(sys.argv[1])
with (out/'memory.csv').open('w') as f:
    w=csv.writer(f,lineterminator='\n')
    w.writerow(['case','footprint_bytes','rss_bytes','device_allocated_bytes','warm_us'])
    limit=int(sys.argv[2])
    for n in map(int,sys.argv[3:]):
        log=(out/f'{n}.log').read_text()
        def read(pattern):
            return int(re.search(pattern,log)[1])
        sizes=re.findall(r'DEVICE_(?:OPEN|RUN \d+) (\d+)',log)
        assert bool(sizes)==bool(n)
        calls=re.findall('ENCODED (\\d+)',log)
        assert calls==[str(n)]*(0 if n<2 else 1 if n==limit+1 else 4)
        times=re.findall(r'SAMPLE \d+ [123] -?\d+ (\d+)',log)
        assert len(times)==(3 if 2<=n<=limit else 0)
        w.writerow([{0:'baseline',1:'open',limit+1:f'{limit+1} rejected'}.get(n,n),read(r'(\d+)  peak memory footprint'),read(r'(\d+)  maximum resident'),max(map(int,sizes),default=0),' '.join(times)])
PY
cat "$out/memory.csv"
