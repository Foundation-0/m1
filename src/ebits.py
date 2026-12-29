import random,subprocess as sp,sys,time,json
seed=int(sys.argv[1]);R=random.Random(seed);C=['zero','ones','flip','rand'];seq=[]
for _ in range(4): b=C[:];R.shuffle(b);seq+=b
r=sp.Popen(['bin/rec','60',f'data/ebits_{seed}.tsv']);time.sleep(1.5)
log=[json.loads(sp.run(['bin/ebits',c,'3.4','4'],capture_output=True,text=True).stdout) for c in seq]
r.wait();json.dump(log,open(f'data/ebits_{seed}.json','w'));print(seq)
