// K_i = s1*w1[(i+a)%L1] + s2*w2[(i+b)%L2] + u[i%p]   (u unknown periodic, p<=15), 12 tableau models, keyword letters indexed STD or KA
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#define NK 24
static const char *K4="OBKRUOXOGHULBSOLIFBBWFLRVQQPRNGKSSOTWTQSJQSSEKZZWATJKLUDIAWINFBNYPVTTMZFPKWGDKZXTJCDIGKUHUAUEKCAR";
static const char *STD="ABCDEFGHIJKLMNOPQRSTUVWXYZ"; static const char *KA="KRYPTOSABCDEFGHIJLMNQUVWXZ";
int main(int argc,char**argv){
  int kpos[NK],kpl[NK],kcl[NK],IDX[2][26],SH[12][NK]; char MN[12][32];
  const char *w1="EASTNORTHEAST",*w2="BERLINCLOCK"; int k=0;
  for(int i=0;i<13;i++){kpos[k]=21+i;kpl[k]=w1[i]-'A';k++;} for(int i=0;i<11;i++){kpos[k]=63+i;kpl[k]=w2[i]-'A';k++;}
  for(int i=0;i<NK;i++)kcl[i]=K4[kpos[i]]-'A';
  for(int i=0;i<26;i++){IDX[0][STD[i]-'A']=i;IDX[1][KA[i]-'A']=i;}
  int m=0; for(int pa=0;pa<2;pa++)for(int ca=0;ca<2;ca++)for(int v=0;v<3;v++){
    for(int q=0;q<NK;q++){int pi=IDX[pa][kpl[q]],ci=IDX[ca][kcl[q]]; SH[m][q]= v==0?(ci-pi+26)%26: v==1?(ci+pi)%26:(pi-ci+26)%26;}
    sprintf(MN[m],"%s:P=%s,C=%s",v==0?"vig":v==1?"beau":"var",pa?"KA":"STD",ca?"KA":"STD"); m++;}
  static char (*W)[40]; W=malloc(400000*40); int nw=0; FILE*f=fopen(argv[1],"r"); while(nw<400000 && fscanf(f,"%39s",W[nw])==1)nw++; fclose(f);
  int single = argc>2;  // single-keyword mode: w2 omitted
  long long tests=0,hits=0;
  for(int x=0;x<nw;x++){ int L1=strlen(W[x]);
   for(int y=(single?nw-1:x);y<nw;y++){ int L2=strlen(W[y]);
    for(int ka=0;ka<2;ka++) for(int a=0;a<L1;a++) for(int b=0;b<(single?1:L2);b++) for(int sg=0;sg<(single?2:4);sg++){
      int base[NK];
      for(int q=0;q<NK;q++){int i=kpos[q]; int v1=IDX[ka][W[x][(i+a)%L1]-'A'], v2= single?0:IDX[ka][W[y][(i+b)%L2]-'A'];
        base[q]=((sg&1?-v1:v1)+(sg&2?-v2:v2)+52)%26;}
      for(int mm=0;mm<12;mm++){
        int r[NK]; for(int q=0;q<NK;q++) r[q]=(SH[mm][q]-base[q]+26)%26;
        for(int p=1;p<=15;p++){ tests++;
          signed char seen[15]; memset(seen,-1,15); int ok=1;
          for(int q=0;q<NK;q++){int c=kpos[q]%p; if(seen[c]<0)seen[c]=r[q]; else if(seen[c]!=r[q]){ok=0;break;}}
          if(ok){hits++; printf("HIT %s idx=%s w1=%s off=%d w2=%s off=%d signs=%d period=%d third=",MN[mm],ka?"KA":"STD",W[x],a,single?"-":W[y],b,sg,p);
            for(int c=0;c<p;c++)putchar(seen[c]<0?'?':(ka?KA:STD)[seen[c]]); printf("\n");}
        }
      }
    }
   }
  }
  fprintf(stderr,"keywords %d tests %lld hits %lld\n",nw,tests,hits);
}
