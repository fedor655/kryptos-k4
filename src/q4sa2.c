// Crib-consistent simulated annealing for Quagmire IV (arbitrary mixed alphabets, periodic key).
// Every state satisfies all cribs by construction: the state is (linear parameters t[L]) + (placement of the remaining cipher letters).
// Objective: reduced-alphabet n-gram log-likelihood ratio of the fully reduced text.
// usage: q4sa2 PLAN.lin LMFILE restarts iters seed OUT.txt
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <stdint.h>
#define MAXP 32
#define MAXL 40
static int N, P, L, NB, NA, A, STAR;
static int ct[256]; static char CT[256];
static int nodeLetter[64], nodeForm[64][MAXL + 1], shiftForm[MAXP][MAXL + 1];
static char rest[32]; static int nrest;
static float *T[6];
static uint64_t rs;
static inline uint32_t rnd(void) { rs ^= rs << 13; rs ^= rs >> 7; rs ^= rs << 17; return (uint32_t)(rs >> 11); }
static inline double rndu(void) { return (rnd() & 0xFFFFFF) / 16777216.0; }
typedef struct { int t[MAXL]; int8_t s[MAXP]; int8_t b[26]; int8_t sym[26]; } State;
static float score(const State *S) {
  float sc = 0; long ctx = 0; int len = 0;
  for (int i = 0; i < N; i++) {
    int slot = S->b[ct[i]] - S->s[i % P]; if (slot < 0) slot += 26;
    int y = S->sym[slot];
    sc += T[len + 1][(ctx << 4) | y];
    ctx = ((ctx << 4) | y) & 0xFFFF; if (len < 4) len++;
  }
  return sc;
}
// derive crib node values + shifts from t; returns 0 if not injective. fills b (crib letters only, others -1) and sym
static int derive(State *S) {
  uint32_t bm = 0, am = 0;
  memset(S->b, -1, 26); memset(S->sym, STAR, 26);
  for (int x = 0; x < NB + NA; x++) {
    int v = nodeForm[x][0]; for (int j = 0; j < L; j++) v += nodeForm[x][j + 1] * S->t[j]; v %= 26;
    if (x < NB) { if (bm >> v & 1) return 0; bm |= 1u << v; S->b[nodeLetter[x]] = v; }
    else { if (am >> v & 1) return 0; am |= 1u << v; S->sym[v] = x - NB; }
  }
  for (int k = 0; k < P; k++) { int v = shiftForm[k][0]; for (int j = 0; j < L; j++) v += shiftForm[k][j + 1] * S->t[j]; S->s[k] = v % 26; }
  return 1;
}
// place remaining letters: keep previous slots where still free, others to random free slots
static void place_rest(State *S, const int8_t *prevb) {
  uint32_t used = 0; for (int y = 0; y < 26; y++) if (S->b[y] >= 0) used |= 1u << S->b[y];
  int pend[32], np = 0;
  for (int j = 0; j < nrest; j++) { int y = rest[j] - 'A'; int v = prevb ? prevb[y] : -1; if (v >= 0 && !(used >> v & 1)) { S->b[y] = v; used |= 1u << v; } else pend[np++] = y; }
  int fr[32], nf = 0; for (int v = 0; v < 26; v++) if (!(used >> v & 1)) fr[nf++] = v;
  for (int i = nf - 1; i > 0; i--) { int j = rnd() % (i + 1); int t = fr[i]; fr[i] = fr[j]; fr[j] = t; }
  for (int i = 0; i < np; i++) S->b[pend[i]] = fr[i];
}
int main(int argc, char **argv) {
  FILE *f = fopen(argv[1], "r"); if (!f) return 1;
  if (fscanf(f, "%d %d %d %255s %d %d", &N, &P, &L, CT, &NB, &NA) != 6) return 1;
  for (int i = 0; i < N; i++) ct[i] = CT[i] - 'A';
  for (int x = 0; x < NB + NA; x++) { char Ls[4]; if (fscanf(f, "%3s", Ls) != 1) return 1; nodeLetter[x] = Ls[0] - 'A'; for (int j = 0; j <= L; j++) if (fscanf(f, "%d", &nodeForm[x][j]) != 1) return 1; }
  for (int k = 0; k < P; k++) for (int j = 0; j <= L; j++) if (fscanf(f, "%d", &shiftForm[k][j]) != 1) return 1;
  if (fscanf(f, "%31s", rest) != 1) rest[0] = 0; nrest = strlen(rest); fclose(f);
  f = fopen(argv[2], "rb"); int32_t a; if (fread(&a, 4, 1, f) != 1) return 1; A = a; STAR = A - 1;
  { long pw = 1; float l26 = logf(26.f), l2 = logf(2.f);
    for (int n = 1; n <= 5; n++) { pw *= A; float *raw = malloc(sizeof(float) * pw); if (fread(raw, sizeof(float), pw, f) != (size_t)pw) return 1;
      long sz = 1L << (4 * n); T[n] = malloc(sizeof(float) * sz); for (long i = 0; i < sz; i++) T[n][i] = -30.f;
      for (long i = 0; i < pw; i++) { long v = i, j = 0; for (int k = 0; k < n; k++) { j |= (v % A) << (4 * k); v /= A; } T[n][j] = raw[i] + (((j & 15) == STAR) ? l2 : l26); }
      free(raw); } }
  fclose(f);
  int restarts = atoi(argv[3]); long iters = atol(argv[4]); rs = strtoull(argv[5], 0, 10) * 0x9E3779B97F4A7C15ULL + 0x1234567ULL;
  FILE *out = fopen(argv[6], "w");
  for (int r = 0; r < restarts; r++) {
    State cur, best, nw;
    do { for (int j = 0; j < L; j++) cur.t[j] = rnd() % 26; } while (!derive(&cur));
    place_rest(&cur, NULL);
    float cs = score(&cur), bs = cs; best = cur;
    double T0 = 6.0, T1 = 0.35;
    for (long it = 0; it < iters; it++) {
      double Tm = T0 * pow(T1 / T0, (double)it / iters);
      nw = cur;
      uint32_t mv = rnd() % 10;
      if (mv < 4) {                      // change one linear parameter
        int j = rnd() % L; int d = (rnd() & 1) ? (1 + rnd() % 25) : ((rnd() & 1) ? 1 : 25);
        nw.t[j] = (nw.t[j] + d) % 26;
        if (!derive(&nw)) continue;
        place_rest(&nw, cur.b);
      } else if (mv < 5 && L > 1) {      // change two parameters at once
        int j = rnd() % L, k = rnd() % L; nw.t[j] = rnd() % 26; nw.t[k] = rnd() % 26;
        if (!derive(&nw)) continue;
        place_rest(&nw, cur.b);
      } else {                           // swap the slots of two remaining cipher letters
        if (nrest < 2) continue;
        int i = rnd() % nrest, j = rnd() % nrest; if (i == j) continue;
        int y1 = rest[i] - 'A', y2 = rest[j] - 'A'; int8_t tmp = nw.b[y1]; nw.b[y1] = nw.b[y2]; nw.b[y2] = tmp;
      }
      float ns = score(&nw);
      if (ns >= cs || rndu() < exp((ns - cs) / Tm)) { cur = nw; cs = ns; if (cs > bs) { bs = cs; best = cur; } }
    }
    fprintf(out, "%.3f ", bs);
    for (int k = 0; k < P; k++) fprintf(out, "%d,", best.s[k]);
    fputc(' ', out);
    for (int y = 0; y < 26; y++) fprintf(out, "%d,", best.b[y]);
    fputc(' ', out);
    for (int k = 0; k < N; k++) { int slot = (best.b[ct[k]] - best.s[k % P] + 26) % 26; int y = best.sym[slot]; if (y == STAR) fputc('a' + slot, out); else fputc(nodeLetter[NB + y] + 'A', out); }
    fputc('\n', out); fflush(out);
    fprintf(stderr, "restart %d best %.2f\n", r, bs);
  }
  fclose(out);
  return 0;
}
