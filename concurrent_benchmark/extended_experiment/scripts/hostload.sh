#!/bin/bash
# Per-CPU busy fraction (3 s sample) on a lab host, every $2 seconds; observation only (/proc/stat, no process inspection).
h=$1; every=${2:-300}
while true; do
  timeout 30 ssh -o BatchMode=yes $h.ece.ncsu.edu 'python3 -c "
import time,json
def s():
    d={}
    for l in open(\"/proc/stat\"):
        if l.startswith(\"cpu\") and l[3]!=\" \":
            f=l.split(); v=list(map(int,f[1:])); d[f[0]]=(sum(v), v[3]+v[4])
    return d
a=s(); time.sleep(3); b=s()
print(json.dumps({\"t\":time.strftime(\"%Y-%m-%dT%H:%M:%S\"),\"load\":open(\"/proc/loadavg\").read().split()[:3],\"busy\":{k:round(1-(b[k][1]-a[k][1])/max(1,b[k][0]-a[k][0]),2) for k in a}}))
"' >> logs/hostload_$h.jsonl 2>/dev/null
  sleep $every
done
