# 번호 예측 모델 검증: python tools/predict_test.py data/lotto_history.csv (앞 구간에서 고르고 뒤 구간에서 채점)
import csv, sys, numpy as np
rows=sorted(csv.DictReader(open(sys.argv[1],encoding='utf-8')),key=lambda r:int(r['epsd']))
N=len(rows); M=np.zeros((N,45))
for i,r in enumerate(rows): M[i,[int(r[f'n{k}'])-1 for k in range(1,7)]]=1
C=np.vstack([np.zeros(45),M.cumsum(0)])
S=250; T=np.arange(S,N)           # t회차는 t-1까지만 사용
F={}
for w in (5,10,20,50,100,200): F[f'최근{w}회 빈도']=np.array([(C[t]-C[t-w])/w for t in T])
F['누적 빈도']=np.array([C[t]/t for t in T])
gap=np.array([[t-1-np.flatnonzero(M[:t,j])[-1] for j in range(45)] for t in T],float); F['미출현 기간']=gap
F['직전회']=M[T-1]; F['2회전']=M[T-2]; F['3회전']=M[T-3]
F['직전회 이웃번호']=np.roll(M[T-1],1,1)+np.roll(M[T-1],-1,1)
F['1년전 같은주']=M[T-52]
co=np.array([M[T0-1]@(M[:T0-1].T@M[1:T0])/T0 for T0 in T]); F['직전회→다음회 전이']=co
pr=np.array([M[t-1]@(M[:t].T@M[:t])/t*(1-M[t-1]) for t in T]); F['동반출현']=pr
X=np.stack([(v-v.mean(1,keepdims=True))/(v.std(1,keepdims=True)+1e-9) for v in F.values()],2); Y=M[T]
def ml(X,lin):                    # 50회마다 재학습하는 예측
    out=np.zeros(Y.shape); rng=np.random.default_rng(0)
    if not lin:
        W=rng.normal(size=(X.shape[2],150)); b=rng.normal(size=150)*1.5; X=np.tanh(X@W*.5+b)
    for a in range(150,len(T),50):
        A=X[:a].reshape(-1,X.shape[2]); y=Y[:a].ravel()-6/45
        out[a:a+50]=X[a:a+50]@np.linalg.solve(A.T@A+300*np.eye(A.shape[1]),A.T@y)
    return out
P={}
for k,v in F.items(): P[k+' 많은쪽']=v; P[k+' 적은쪽']=-v
P['머신러닝(선형 종합)']=ml(X,1); P['머신러닝(비선형 신경망형)']=ml(X,0)
rng=np.random.default_rng(1); J=rng.random(Y.shape)*1e-7
def top(s,k,sl):
    o=np.argsort(-(s+J),1)[:,:k]; return np.take_along_axis(Y,o,1).sum(1)[sl]
n=len(T); A=slice(150,(150+n)//2); B=slice((150+n)//2,n)
nb=len(range(*B.indices(n))); se=(6*(30/45)*(15/45)*39/44/nb)**.5
print(f'선택구간 {T[A][0]+1}~{T[A][-1]+1}회, 시험구간 {T[B][0]+1}~{T[B][-1]+1}회 ({nb}회) 30개 기대 4.000 ±{se:.3f}, 6개 기대 0.800')
R=sorted([(top(s,30,A).mean(),top(s,30,B).mean(),top(s,6,A).mean(),top(s,6,B).mean(),k) for k,s in P.items()],reverse=True)
for a,b,c,d,k in R: print(f'{k:24s} 30개: 선택 {a:.3f} → 시험 {b:.3f} | 6개: 선택 {c:.3f} → 시험 {d:.3f}')
a=np.array([r[0] for r in R]); b=np.array([r[1] for r in R]); print('선택·시험 상관',round(np.corrcoef(a,b)[0,1],3),'시험 최고 z',round((b.max()-4)/se,2),'모델수',len(R))
# 같은 절차를 완전 무작위 가짜 추첨에 돌리면 시험 최고가 어느 정도 나오나
q=[max(rng.hypergeometric(30,15,6,nb).mean() for _ in R) for _ in range(2000)]; print('순수 운으로도 나오는 시험 최고값(중앙·95%)',np.percentile(q,[50,95]).round(3))
c=C[-1]; print('번호별 출현 카이제곱(보정)',round(((c-N*6/45)**2/(N*6/45)).sum()*44/39,1),'기준 60.5')
