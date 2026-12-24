import subprocess, sys, resource, time, statistics as st
old, new = sys.argv[1:3]
def t(exe, threads, m, k, f):
    a = resource.getrusage(resource.RUSAGE_CHILDREN); w = time.time()
    subprocess.run([exe,'-limit','thread',str(threads),f,'-morphology',m,k,'null:'], check=True)
    b = resource.getrusage(resource.RUSAGE_CHILDREN)
    return time.time()-w, b.ru_utime+b.ru_stime-a.ru_utime-a.ru_stime
def rss(exe, th, m, k, f):
    p = subprocess.run(['/usr/bin/time','-f','%M',exe,'-limit','thread',str(th),f,'-morphology',m,k,'null:'], stderr=subprocess.PIPE, text=True); return int(p.stderr.split()[-1])//1024
subprocess.run([old,'-size','1920x1080','-seed','7','plasma:fractal','-attenuate','.3','+noise','Gaussian','-depth','16','p.mpc'], check=True)
subprocess.run([old,'p.mpc','-crop','64x64+9+9','+repage','s.mpc'], check=True)
subprocess.run([old,'p.mpc','-colorspace','Gray','-threshold','50%','b.mpc'], check=True)
subprocess.run([old,'p.mpc','(','+clone','-colorspace','Gray',')','-compose','CopyOpacity','-composite','a.mpc'], check=True)
subprocess.run([old,'-size','65536x16','-seed','7','xc:gray50','+noise','Random','w.mpc'], check=True)
cases = [('w','Dilate','Square:1'),('w','Erode','1x1:1'),('w','Dilate','Disk:5'),('p','Dilate','Diamond:1'),('p','Dilate','Plus:1'),('p','Erode','1x1:1'),('p','Dilate','Rectangle:2x1'),('p','Erode','Square:1'),('p','Dilate','Disk:2'),('a','Dilate','Disk:2'),('b','Close','Disk:3'),
 ('p','Dilate','Disk:5'),('p','Erode','Square:7'),('p','Dilate','Ring:5,7'),('p','Dilate','Rectangle:31x1'),('p','Dilate','Rectangle:1x31'),('p','Dilate','Disk:10'),('p','Dilate','Disk:20'),('s','Dilate','Diamond:1'),('s','Erode','Disk:10')]
for f,m,k in cases:
    for th in (1,4):
        slow = k in ('Disk:20','Disk:10') and f == 'p'
        R = [(t(old,th,m,k,f+'.mpc'), t(new,th,m,k,f+'.mpc')) for _ in range(2 if slow else 5)]
        o, n = [st.median(r[0][0] for r in R)], [st.median(r[1][0] for r in R)]
        oc, nc = st.median(r[0][1] for r in R), st.median(r[1][1] for r in R)
        print(f'{f} {m:7}{k:16} threads {th}: wall {o[0]:7.3f} -> {n[0]:6.3f} s  x{o[0]/n[0]:6.1f}   cpu {oc:7.3f} -> {nc:6.3f}   rss {rss(old,th,m,k,f+".mpc")} -> {rss(new,th,m,k,f+".mpc")} MB', flush=True)
