// Running-key crib drag for K4, position-preserving models.
// reads letters (A-Z); any other byte = segment break. Tests every offset o: key letter for K4 position i is T[o+i].
// tests: DIRECT (12 tableau models x key index alphabet STD/KA),
//        PMASK  (unknown mono mask on plaintext side), CMASK (unknown mono mask on cipher side),
//        KMASK  (unknown mono relabeling of the key text) for the 12 models.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#define NK 24
static const char *K4="OBKRUOXOGHULBSOLIFBBWFLRVQQPRNGKSSOTWTQSJQSSEKZZWATJKLUDIAWINFBNYPVTTMZFPKWGDKZXTJCDIGKUHUAUEKCAR";
static const char *STD="ABCDEFGHIJKLMNOPQRSTUVWXYZ";
static const char *KA="KRYPTOSABCDEFGHIJLMNQUVWXZ";
static int kpos[NK], kpl[NK], kcl[NK];
static int IDX[2][26];
static uint8_t SH[12][NK]; static char MN[12][32];
static long long tested=0,hits=0;
static void report(const char*kind,const char*detail,const unsigned char*T,long o,int rev,const char*fname){
  hits++; printf("HIT %s %s file=%s offset=%ld rev=%d key[21..33]=",kind,detail,fname,o,rev);
  for(int i=21;i<34;i++)putchar(T[o+i]); printf(" key[63..73]="); for(int i=63;i<74;i++)putchar(T[o+i]); printf("\n"); fflush(stdout);
}
static void scan(const unsigned char*T,long n,int rev,const char*fname){
  // T: values 0..25 or 255 for break; printed as letters -> keep separate letter buffer
  static unsigned char *L=NULL; L=realloc(L,n+1); for(long i=0;i<n;i++)L[i]=T[i]<26?'A'+T[i]:'.';
  // precompute next break
  long *nb=malloc(sizeof(long)*(n+1)); nb[n]=n; for(long i=n-1;i>=0;i--) nb[i]= T[i]>25? i: nb[i+1];
  for(long o=0;o+74<=n;o++){
    if(nb[o+21] < o+74) continue; // break inside needed window
    tested++;
    int kt[NK]; for(int k=0;k<NK;k++)kt[k]=T[o+kpos[k]];
    // DIRECT
    for(int m=0;m<12;m++)for(int ka=0;ka<2;ka++){
      int ok=1; for(int k=0;k<NK;k++){ if(IDX[ka][kt[k]]!=SH[m][k]){ok=0;break;} }
      if(ok){char d[64];sprintf(d,"%s keyidx=%s",MN[m],ka?"KA":"STD");report("DIRECT",d,L,o,rev,fname);}
    }
    // KMASK: key text letter -> shift must be an injective function
    for(int m=0;m<12;m++){
      int8_t f[26],g[26]; memset(f,-1,26); memset(g,-1,26); int ok=1;
      for(int k=0;k<NK;k++){int t=kt[k],s=SH[m][k];
        if(f[t]<0){ if(g[s]>=0){ok=0;break;} f[t]=s; g[s]=t;} else if(f[t]!=s){ok=0;break;} }
      if(ok)report("KMASK",MN[m],L,o,rev,fname);
    }
    // PMASK: sigma(P) = idx_ca(C) -/+ idx_ka(T)
    for(int ca=0;ca<2;ca++)for(int ka=0;ka<2;ka++)for(int sg=0;sg<2;sg++){
      int8_t f[26],g[26]; memset(f,-1,26); memset(g,-1,26); int ok=1;
      for(int k=0;k<NK;k++){int c=IDX[ca][kcl[k]],t=IDX[ka][kt[k]]; int v= sg? (c+t)%26 : (c-t+26)%26; int p=kpl[k];
        if(f[p]<0){ if(g[v]>=0){ok=0;break;} f[p]=v; g[v]=p;} else if(f[p]!=v){ok=0;break;} }
      if(ok){char d[64];sprintf(d,"C=%s keyidx=%s sign=%c",ca?"KA":"STD",ka?"KA":"STD",sg?'+':'-');report("PMASK",d,L,o,rev,fname);}
    }
    // CMASK: tau(C) = idx_pa(P) +/- idx_ka(T)
    for(int pa=0;pa<2;pa++)for(int ka=0;ka<2;ka++)for(int sg=0;sg<2;sg++){
      int8_t f[26],g[26]; memset(f,-1,26); memset(g,-1,26); int ok=1;
      for(int k=0;k<NK;k++){int p=IDX[pa][kpl[k]],t=IDX[ka][kt[k]]; int v= sg? (p+t)%26 : (p-t+26)%26; int c=kcl[k];
        if(f[c]<0){ if(g[v]>=0){ok=0;break;} f[c]=v; g[v]=c;} else if(f[c]!=v){ok=0;break;} }
      if(ok){char d[64];sprintf(d,"P=%s keyidx=%s sign=%c",pa?"KA":"STD",ka?"KA":"STD",sg?'+':'-');report("CMASK",d,L,o,rev,fname);}
    }
  }
  free(nb);
}
int main(int argc,char**argv){
  const char *w1="EASTNORTHEAST", *w2="BERLINCLOCK"; int k=0;
  for(int i=0;i<13;i++){kpos[k]=21+i;kpl[k]=w1[i]-'A';k++;}
  for(int i=0;i<11;i++){kpos[k]=63+i;kpl[k]=w2[i]-'A';k++;}
  for(int i=0;i<NK;i++)kcl[i]=K4[kpos[i]]-'A';
  for(int i=0;i<26;i++){IDX[0][STD[i]-'A']=i;IDX[1][KA[i]-'A']=i;}
  int m=0;
  for(int pa=0;pa<2;pa++)for(int ca=0;ca<2;ca++)for(int v=0;v<3;v++){
    for(int q=0;q<NK;q++){int pi=IDX[pa][kpl[q]],ci=IDX[ca][kcl[q]]; SH[m][q]= v==0?(ci-pi+26)%26: v==1?(ci+pi)%26:(pi-ci+26)%26;}
    sprintf(MN[m],"%s:P=%s,C=%s",v==0?"vig":v==1?"beau":"var",pa?"KA":"STD",ca?"KA":"STD"); m++;}
  for(int a=1;a<argc;a++){
    FILE*f=fopen(argv[a],"rb"); if(!f)continue; fseek(f,0,SEEK_END); long n=ftell(f); fseek(f,0,SEEK_SET);
    unsigned char*buf=malloc(n+1); n=fread(buf,1,n,f); fclose(f);
    for(long i=0;i<n;i++) buf[i]= (buf[i]>='A'&&buf[i]<='Z')? buf[i]-'A' : 255;
    scan(buf,n,0,argv[a]);
    for(long i=0;i<n/2;i++){unsigned char t=buf[i];buf[i]=buf[n-1-i];buf[n-1-i]=t;}
    scan(buf,n,1,argv[a]);
    free(buf);
  }
  fprintf(stderr,"offsets tested %lld, hits %lld\n",tested,hits);
  return 0;
}
