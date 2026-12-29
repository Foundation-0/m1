# reset.py <tag>: run the recorder and start other things partway through; print when each began (s after the recorder started).
import subprocess as sp,time,sys
tag=sys.argv[1];rec=sp.Popen(['caffeinate','-i','bin/bursts','135',f'data/heart/{tag}.bin','1048576'],stdout=sp.DEVNULL);T0=time.time()
plan=[(15,'true x3',[['/usr/bin/true']]*3),(30,'processor spin',[['bin/load','int','2','1']]),(45,'memory read load',[['bin/load','memr','2','1']]),(60,'graphics load',[['bin/load','gpu','2','1']]),(75,'recorder copy, 1 GB',[['bin/bursts','2','/dev/null','1048576']]),(90,'matrix load',[['bin/load','amx','2','1']]),(105,'recorder copy, 32 KB',[['bin/bursts','2','/dev/null','32']]),(120,'recorder copy, 1 GB',[['bin/bursts','2','/dev/null','1048576']])]
for at,name,cmds in plan:
    time.sleep(max(0,T0+at-time.time()));a=time.time()-T0
    for c in cmds:sp.run(c,stdout=sp.DEVNULL)
    print(f'{name}: from {a:.1f} to {time.time()-T0:.1f} s',flush=True)
rec.wait()
