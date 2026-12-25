// Quagmire IV (two arbitrary mixed alphabets, periodic key) solver driven by crib constraints.
// stage1: exhaustive DFS over the free parameters left by the cribs, scored with a reduced-alphabet n-gram LLR; keeps top K.
// extend: beam extension placing the remaining cipher letters; prints final candidates.
// usage: q4beam stage1 PREFIX K lo hi OUTFILE        (first free shift restricted to [lo,hi))
//        q4beam extend PREFIX K_list(comma) OUT.txt IN1 [IN2 ...]
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <stdint.h>
#define MAXP 16
typedef struct { float score; int8_t s[MAXP]; int8_t b[26]; int8_t sym[26]; } Cand;   // sym[slot] = symbol id or STAR
static int N, P, NB, NA, NCOMP, NCONS, A, STAR;
static int ct[256];
static char CT[256];
static int nodeLetter[64], nodeComp[64], nodeForm[64][MAXP];
static int cons[16][MAXP], consLast[16];
static char rest[32];
static float *T[6]; static long POW[6];
static float LOG26, LOG2;
static int nsteps, stepL[256], stepC[256], stepNew[256]; static float maxT[6], stepBound[257];
// heap (min-heap on score)
static Cand *heap; static long hn = 0, HK = 0;
static void heap_push(const Cand *c) {
  if (hn < HK) { long i = hn++; heap[i] = *c; while (i > 0) { long p = (i - 1) / 2; if (heap[p].score <= heap[i].score) break; Cand t = heap[p]; heap[p] = heap[i]; heap[i] = t; i = p; } }
  else if (c->score > heap[0].score) { heap[0] = *c; long i = 0; for (;;) { long l = 2 * i + 1, r = l + 1, m = i; if (l < hn && heap[l].score < heap[m].score) m = l; if (r < hn && heap[r].score < heap[m].score) m = r; if (m == i) break; Cand t = heap[m]; heap[m] = heap[i]; heap[i] = t; i = m; } }
}
static inline float thresh(void) { return hn < HK ? -1e30f : heap[0].score; }
static float score_dyn(const int8_t *s, const int8_t *b, const int8_t *sym) {
  float sc = 0; long ctx = 0; int len = 0;
  for (int i = 0; i < N; i++) {
    int bv = b[ct[i]];
    if (bv < 0) { ctx = 0; len = 0; continue; }
    int slot = bv - s[i % P]; if (slot < 0) slot += 26;
    int y = sym[slot];
    sc += T[len + 1][(ctx << 4) | y];
    ctx = ((ctx << 4) | y) & 0xFFFF; if (len < 4) len++;
  }
  return sc;
}
static inline float score_static(const int *sh, const int8_t *b, const int8_t *sym, float thr) {
  float sc = 0; long ctx = 0; int len = 0;
  for (int k = 0; k < nsteps; k++) {
    if (stepNew[k]) { ctx = 0; len = 0; }
    int slot = b[stepL[k]] - sh[stepC[k]]; if (slot < 0) slot += 26;
    int y = sym[slot];
    sc += T[len + 1][(ctx << 4) | y];
    ctx = ((ctx << 4) | y) & 0xFFFF; if (len < 4) len++;
    if (sc + stepBound[k + 1] < thr) return -1e30f;
  }
  return sc;
}
// ---- stage 1 ----
static int s[MAXP], base[64];
static int8_t curb[26], cursym[26];
static int shiftOrderLo, shiftOrderHi;
static unsigned long long leaves = 0;
static int compNodes[16][64], compN[16];
static void dfs_comp(int c, uint32_t bmask, uint32_t amask) {
  if (c == NCOMP) {
    leaves++;
    float sc = score_static(s, curb, cursym, thresh());
    if (sc > thresh()) { Cand cd; cd.score = sc; memset(cd.s, 0, MAXP); for (int k = 0; k < P; k++) cd.s[k] = s[k]; memcpy(cd.b, curb, 26); memcpy(cd.sym, cursym, 26); heap_push(&cd); }
    return;
  }
  int omax = (c == 0) ? 1 : 26;
  for (int o = 0; o < omax; o++) {
    uint32_t bm = bmask, am = amask; int ok = 1;
    for (int t = 0; t < compN[c]; t++) {
      int x = compNodes[c][t]; int v = base[x] + o; if (v >= 26) v -= 26;
      if (x < NB) { if (bm >> v & 1) { ok = 0; break; } bm |= 1u << v; }
      else { if (am >> v & 1) { ok = 0; break; } am |= 1u << v; }
    }
    if (!ok) continue;
    for (int t = 0; t < compN[c]; t++) { int x = compNodes[c][t]; int v = base[x] + o; if (v >= 26) v -= 26; if (x < NB) curb[nodeLetter[x]] = v; else cursym[v] = x - NB; }
    dfs_comp(c + 1, bm, am);
    for (int t = 0; t < compN[c]; t++) { int x = compNodes[c][t]; int v = base[x] + o; if (v >= 26) v -= 26; if (x < NB) curb[nodeLetter[x]] = -1; else cursym[v] = STAR; }
  }
}
static void dfs_shift(int k) {
  if (k == P) {
    for (int x = 0; x < NB + NA; x++) { int v = nodeForm[x][0]; for (int j = 1; j < P; j++) v += nodeForm[x][j] * s[j]; base[x] = v % 26; }
    dfs_comp(0, 0, 0); return;
  }
  int lo = 0, hi = 26; if (k == 1) { lo = shiftOrderLo; hi = shiftOrderHi; }
  for (int v = lo; v < hi; v++) {
    if (k == 2) { fprintf(stderr, "progress s1=%d s2=%d leaves=%llu\n", s[1], v, leaves); }
    s[k] = v; int ok = 1;
    for (int c = 0; c < NCONS && ok; c++) if (consLast[c] == k) { int t = cons[c][0]; for (int j = 1; j <= k; j++) t += cons[c][j] * s[j]; if (t % 26) ok = 0; }
    if (ok) dfs_shift(k + 1);
  }
}
static void load(const char *prefix) {
  char fn[512]; sprintf(fn, "%s.plan", prefix); FILE *f = fopen(fn, "r"); if (!f) { perror(fn); exit(1); }
  if (fscanf(f, "%d %d %255s %d %d %d %d", &N, &P, CT, &NB, &NA, &NCOMP, &NCONS) != 7) exit(1);
  for (int i = 0; i < N; i++) ct[i] = CT[i] - 'A';
  for (int x = 0; x < NB + NA; x++) { char L[4]; if (fscanf(f, "%3s %d", L, &nodeComp[x]) != 2) exit(1); nodeLetter[x] = L[0] - 'A'; for (int j = 0; j < P; j++) if (fscanf(f, "%d", &nodeForm[x][j]) != 1) exit(1); }
  for (int c = 0; c < NCONS; c++) { for (int j = 0; j < P; j++) if (fscanf(f, "%d", &cons[c][j]) != 1) exit(1); if (fscanf(f, "%d", &consLast[c]) != 1) exit(1); }
  if (fscanf(f, "%31s", rest) != 1) rest[0] = 0;
  fclose(f);
  for (int c = 0; c < NCOMP; c++) compN[c] = 0;
  for (int x = 0; x < NB + NA; x++) compNodes[nodeComp[x]][compN[nodeComp[x]]++] = x;
  sprintf(fn, "%s.lm", prefix); f = fopen(fn, "rb"); int32_t a; if (fread(&a, 4, 1, f) != 1) exit(1); A = a; STAR = A - 1;
  POW[0] = 1; for (int n = 1; n <= 5; n++) POW[n] = POW[n - 1] * A;
  for (int n = 1; n <= 5; n++) { T[n] = malloc(sizeof(float) * POW[n]); if (fread(T[n], sizeof(float), POW[n], f) != (size_t)POW[n]) exit(1); }
  fclose(f); LOG26 = logf(26.f); LOG2 = logf(2.f);
  // re-index tables in base 16 so contexts are maintained with shifts/masks
  for (int n = 1; n <= 5; n++) {
    long sz = 1L << (4 * n); float *t = malloc(sizeof(float) * sz); for (long i = 0; i < sz; i++) t[i] = -30.f;
    for (long i = 0; i < POW[n]; i++) { long v = i, j = 0; for (int k = 0; k < n; k++) { j |= (v % A) << (4 * k); v /= A; } t[j] = T[n][i]; }
    for (long j = 0; j < sz; j++) if (t[j] > -29.f) t[j] += ((j & 15) == STAR) ? LOG2 : LOG26;
    free(T[n]); T[n] = t; maxT[n] = -1e30f; for (long j = 0; j < sz; j++) if (t[j] > -29.f && t[j] > maxT[n]) maxT[n] = t[j];
  }
  // static scoring steps for stage 1: positions whose cipher letter is a crib cipher letter
  { int isb[26]; memset(isb, 0, sizeof isb); for (int x = 0; x < NB; x++) isb[nodeLetter[x]] = 1;
    nsteps = 0; int prev = -2;
    for (int i = 0; i < N; i++) if (isb[ct[i]]) { stepL[nsteps] = ct[i]; stepC[nsteps] = i % P; stepNew[nsteps] = (prev != i - 1); nsteps++; prev = i; }
    stepBound[nsteps] = 0; { int len[256]; int l = 0; for (int k = 0; k < nsteps; k++) { if (stepNew[k]) l = 0; len[k] = l; if (l < 4) l++; }
      for (int k = nsteps - 1; k >= 0; k--) stepBound[k] = stepBound[k + 1] + maxT[len[k] + 1]; } }
}
static int cmpc(const void *a, const void *b) { float x = ((const Cand *)a)->score, y = ((const Cand *)b)->score; return x < y ? 1 : x > y ? -1 : 0; }
int main(int argc, char **argv) {
  if (argc < 4) return 1;
  load(argv[2]);
  if (!strcmp(argv[1], "stage1")) {
    HK = atol(argv[3]); shiftOrderLo = atoi(argv[4]); shiftOrderHi = atoi(argv[5]);
    heap = malloc(sizeof(Cand) * HK);
    memset(curb, -1, 26); memset(cursym, STAR, 26); s[0] = 0;
    dfs_shift(1);
    qsort(heap, hn, sizeof(Cand), cmpc);
    FILE *o = fopen(argv[6], "wb"); fwrite(heap, sizeof(Cand), hn, o); fclose(o);
    fprintf(stderr, "stage1 [%d,%d): leaves %llu kept %ld best %.2f worst %.2f\n", shiftOrderLo, shiftOrderHi, leaves, hn, hn ? heap[0].score : 0, hn ? heap[hn - 1].score : 0);
  } else if (!strcmp(argv[1], "extend")) {
    long Ks[40]; int nk = 0; { char *tok = strtok(argv[3], ","); while (tok && nk < 40) { Ks[nk++] = atol(tok); tok = strtok(NULL, ","); } }
    // read all candidates
    long cap = 1 << 20, n = 0; Cand *cur = malloc(sizeof(Cand) * cap);
    for (int a = 5; a < argc; a++) { FILE *f = fopen(argv[a], "rb"); if (!f) continue; Cand c; while (fread(&c, sizeof(Cand), 1, f) == 1) { if (n == cap) { cap *= 2; cur = realloc(cur, sizeof(Cand) * cap); } cur[n++] = c; } fclose(f); }
    qsort(cur, n, sizeof(Cand), cmpc);
    if (n > Ks[0]) n = Ks[0];
    fprintf(stderr, "extend: start with %ld candidates (best %.2f, worst %.2f)\n", n, cur[0].score, cur[n - 1].score);
    int nrest = strlen(rest);
    for (int t = 0; t < nrest; t++) {
      int L = rest[t] - 'A'; long K = Ks[(t + 1 < nk) ? t + 1 : nk - 1];
      HK = K; hn = 0; heap = malloc(sizeof(Cand) * K);
      for (long i = 0; i < n; i++) {
        Cand c = cur[i]; uint32_t used = 0; for (int y = 0; y < 26; y++) if (c.b[y] >= 0) used |= 1u << c.b[y];
        for (int v = 0; v < 26; v++) if (!(used >> v & 1)) { c.b[L] = v; float sc = score_dyn(c.s, c.b, c.sym); if (sc > thresh()) { c.score = sc; heap_push(&c); } }
      }
      free(cur); cur = heap; n = hn; qsort(cur, n, sizeof(Cand), cmpc);
      fprintf(stderr, "placed %c: kept %ld (best %.2f, worst %.2f)\n", rest[t], n, cur[0].score, cur[n - 1].score);
    }
    FILE *o = fopen(argv[4], "w");
    for (long i = 0; i < n; i++) {
      fprintf(o, "%.3f ", cur[i].score);
      for (int k = 0; k < P; k++) fprintf(o, "%d,", cur[i].s[k]);
      fputc(' ', o);
      for (int y = 0; y < 26; y++) fprintf(o, "%d,", cur[i].b[y]);
      fputc(' ', o);
      for (int k = 0; k < N; k++) { int bv = cur[i].b[ct[k]]; if (bv < 0) { fputc('?', o); continue; } int slot = (bv - cur[i].s[k % P] + 26) % 26; int y = cur[i].sym[slot]; if (y == STAR) fputc('a' + slot, o); else fputc(nodeLetter[NB + y] + 'A', o); }
      fputc('\n', o);
    }
    fclose(o);
  }
  return 0;
}
