// transposition + periodic substitution checker for K4 (plaintext-position crib model)
// usage: tcheck perms < file  (97-byte records)   |  tcheck columnar WMIN WMAX
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#define N 97
#define NK 24
#define PMAX 26
static const char *K4="OBKRUOXOGHULBSOLIFBBWFLRVQQPRNGKSSOTWTQSJQSSEKZZWATJKLUDIAWINFBNYPVTTMZFPKWGDKZXTJCDIGKUHUAUEKCAR";
static const char *STD="ABCDEFGHIJKLMNOPQRSTUVWXYZ";
static const char *KA="KRYPTOSABCDEFGHIJLMNQUVWXZ";
static int kpos[NK]; static int kpl[NK]; // known plaintext positions & letters (0..25 std)
static int c4[N];
static uint8_t SH[12][26][26]; // model, plain letter(std idx), cipher letter(std idx) -> shift
static const char *MN[12];
static long long ntested=0, nhits=0;
static void init(void){
  const char *w1="EASTNORTHEAST", *w2="BERLINCLOCK"; int k=0;
  for(int i=0;i<13;i++){kpos[k]=21+i;kpl[k]=w1[i]-'A';k++;}
  for(int i=0;i<11;i++){kpos[k]=63+i;kpl[k]=w2[i]-'A';k++;}
  for(int i=0;i<N;i++)c4[i]=K4[i]-'A';
  int idx[2][26];
  for(int i=0;i<26;i++){idx[0][STD[i]-'A']=i;idx[1][KA[i]-'A']=i;}
  static char names[12][32]; int m=0;
  for(int pa=0;pa<2;pa++)for(int ca=0;ca<2;ca++)for(int v=0;v<3;v++){
    for(int p=0;p<26;p++)for(int c=0;c<26;c++){
      int pi=idx[pa][p], ci=idx[ca][c]; int s= v==0? (ci-pi+26)%26 : v==1? (ci+pi)%26 : (pi-ci+26)%26;
      SH[m][p][c]=s;}
    sprintf(names[m],"%s:P=%s,C=%s",v==0?"vig":v==1?"beau":"var",pa?"KA":"STD",ca?"KA":"STD"); MN[m]=names[m]; m++;}
}
// pi[j] = ciphertext index holding plaintext position j
static void check(const uint8_t *pi, const char *tag){
  ntested++;
  int cl[NK]; for(int k=0;k<NK;k++)cl[k]=c4[pi[kpos[k]]];
  for(int m=0;m<12;m++){
    int sh[NK]; for(int k=0;k<NK;k++)sh[k]=SH[m][kpl[k]][cl[k]];
    for(int conv=0;conv<2;conv++){
      for(int p=1;p<=PMAX;p++){
        int8_t seen[PMAX]; memset(seen,-1,sizeof seen); int ok=1, ncol=0;
        for(int k=0;k<NK;k++){
          int idx = conv? pi[kpos[k]] : kpos[k]; int r=idx%p;
          if(seen[r]<0)seen[r]=sh[k]; else {ncol++; if(seen[r]!=sh[k]){ok=0;break;}}
        }
        if(ok && ncol>=5){
          nhits++;
          printf("HIT %s model=%s conv=%c period=%d collisions=%d perm:",tag,MN[m],conv?'B':'A',p,ncol);
          for(int j=0;j<N;j++)printf(" %d",pi[j]); printf("\n"); fflush(stdout);
        }
      }
    }
  }
}
static void check_both(const uint8_t *pi,const char *tag){
  uint8_t inv[N]; for(int j=0;j<N;j++)inv[pi[j]]=j; check(pi,tag); check(inv,tag);
}
static int nextperm(int *a,int n){int i=n-2;while(i>=0&&a[i]>=a[i+1])i--; if(i<0)return 0;int j=n-1;while(a[j]<=a[i])j--;int t=a[i];a[i]=a[j];a[j]=t;for(int l=i+1,r=n-1;l<r;l++,r--){t=a[l];a[l]=a[r];a[r]=t;}return 1;}
int main(int argc,char**argv){
  init();
  if(argc>1 && !strcmp(argv[1],"perms")){
    uint8_t rec[N]; char tag[64]; long long r=0;
    while(fread(rec,1,N,stdin)==N){ sprintf(tag,"rec%lld",r++); check_both(rec,tag);}    
  } else if(argc>3 && !strcmp(argv[1],"columnar")){
    int wmin=atoi(argv[2]), wmax=atoi(argv[3]);
    for(int w=wmin;w<=wmax;w++){
      int ord[16]; for(int i=0;i<w;i++)ord[i]=i; char tag[64];
      int rows=(N+w-1)/w;
      do{
        // write plaintext in rows of width w; read columns in order ord[0],ord[1],... top-down
        // variants: column read top-down (0) / bottom-up (1) / alternating (2)
        for(int var=0;var<3;var++){
          uint8_t pi[N]; int c=0;
          for(int oi=0;oi<w;oi++){ int col=ord[oi];
            int up = (var==1) || (var==2 && (oi&1));
            if(!up){ for(int r=0;r<rows;r++){int j=r*w+col; if(j<N) pi[j]=c++;} }
            else { for(int r=rows-1;r>=0;r--){int j=r*w+col; if(j<N) pi[j]=c++;} }
          }
          sprintf(tag,"col w=%d var=%d",w,var); check_both(pi,tag);
        }
      }while(nextperm(ord,w));
      fprintf(stderr,"width %d done, tested so far %lld hits %lld\n",w,ntested,nhits);
    }
  }
  fprintf(stderr,"tested %lld permutations (x12 models x2 conventions x%d periods), hits %lld\n",ntested,PMAX,nhits);
  return 0;
}
