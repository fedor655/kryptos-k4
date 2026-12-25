// Simulated annealing for Quagmire IV (two unknown mixed alphabets + periodic shifts) with crib penalties.
// usage: q4sa CIPHERTEXT period restarts iters seed [cribs given as pos:WORD ...]
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <stdint.h>
static float *Q;
static uint64_t rs;
static inline uint32_t rnd(void){ rs ^= rs<<13; rs ^= rs>>7; rs ^= rs<<17; return (uint32_t)(rs>>16); }
static inline double rndu(void){ return (rnd() & 0xFFFFFF) / 16777216.0; }
static int N, P; static int ct[200]; static int crib[200];
static double LAMBDA=25.0;
static double eval(const int*pa,const int*cai,const int*s,int*pt,int*miss){
  int m=0; for(int i=0;i<N;i++){ int v=cai[ct[i]]-s[i%P]; if(v<0)v+=26; pt[i]=pa[v]; if(crib[i]>=0 && crib[i]!=pt[i]) m++; }
  double sc=0; for(int i=0;i+3<N;i++) sc+=Q[((pt[i]*26+pt[i+1])*26+pt[i+2])*26+pt[i+3]];
  *miss=m; return sc - LAMBDA*m;
}
int main(int argc,char**argv){
  FILE*f=fopen("work/quad.bin","rb"); Q=malloc(sizeof(float)*456976); if(fread(Q,sizeof(float),456976,f)!=456976)return 1; fclose(f);
  const char*C=argv[1]; N=strlen(C); P=atoi(argv[2]); int restarts=atoi(argv[3]); long iters=atol(argv[4]); rs=strtoull(argv[5],0,10)*2654435761ULL+88172645463325252ULL;
  for(int i=0;i<N;i++){ct[i]=C[i]-'A';crib[i]=-1;}
  for(int a=6;a<argc;a++){ int pos=atoi(argv[a]); const char*w=strchr(argv[a],':')+1; for(int k=0;w[k];k++)crib[pos+k]=w[k]-'A'; }
  double gbest=-1e18; 
  for(int r=0;r<restarts;r++){
    int pa[26],ca[26],cai[26],s[64],pt[200],miss;
    for(int i=0;i<26;i++){pa[i]=i;ca[i]=i;}
    for(int i=25;i>0;i--){int j=rnd()%(i+1);int t=pa[i];pa[i]=pa[j];pa[j]=t; j=rnd()%(i+1); t=ca[i];ca[i]=ca[j];ca[j]=t;}
    for(int i=0;i<26;i++)cai[ca[i]]=i;
    for(int i=0;i<P;i++)s[i]=rnd()%26;
    double cur=eval(pa,cai,s,pt,&miss), best=cur; int bpa[26],bca[26],bs[64],bmiss=miss;
    memcpy(bpa,pa,sizeof pa);memcpy(bca,ca,sizeof ca);memcpy(bs,s,sizeof(int)*P);
    double T0=12.0,T1=0.8;
    for(long it=0;it<iters;it++){
      double T=T0*pow(T1/T0,(double)it/iters);
      int mv=rnd()%10; int a=rnd()%26,b=rnd()%26; int olds=0,ri=0;
      if(mv<4){ if(a==b)continue; int t=pa[a];pa[a]=pa[b];pa[b]=t; }
      else if(mv<8){ if(a==b)continue; int t=ca[a];ca[a]=ca[b];ca[b]=t; cai[ca[a]]=a;cai[ca[b]]=b; }
      else { ri=rnd()%P; olds=s[ri]; s[ri]=(mv==8)? rnd()%26 : (olds+((rnd()&1)?1:25))%26; }
      int m2; double nw=eval(pa,cai,s,pt,&m2);
      if(nw>=cur || rndu()<exp((nw-cur)/T)){ cur=nw; miss=m2; if(cur>best){best=cur;bmiss=m2;memcpy(bpa,pa,sizeof pa);memcpy(bca,ca,sizeof ca);memcpy(bs,s,sizeof(int)*P);} }
      else { if(mv<4){int t=pa[a];pa[a]=pa[b];pa[b]=t;} else if(mv<8){int t=ca[a];ca[a]=ca[b];ca[b]=t;cai[ca[a]]=a;cai[ca[b]]=b;} else s[ri]=olds; }
    }
    int bcai[26]; for(int i=0;i<26;i++)bcai[bca[i]]=i; int mm; double sc=eval(bpa,bcai,bs,pt,&mm);
    double pure=(sc+LAMBDA*mm)/(N-3);
    printf("restart %d: score/quadgram %.3f crib-mismatches %d  ",r,pure,mm); for(int i=0;i<N;i++)putchar('A'+pt[i]); printf("\n"); fflush(stdout);
    if(sc>gbest)gbest=sc;
  }
  return 0;
}
