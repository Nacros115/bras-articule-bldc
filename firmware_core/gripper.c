#include "gripper.h"
#include <math.h>
#include <string.h>

/* ---------------------------------------------------------------- Modbus */
uint16_t tac_crc16(const uint8_t *d, size_t n)
{
    uint16_t crc = 0xFFFF;
    for (size_t i = 0; i < n; i++) {
        crc ^= d[i];
        for (int b = 0; b < 8; b++) crc = (crc & 1u) ? (uint16_t)((crc >> 1) ^ 0xA001u) : (uint16_t)(crc >> 1);
    }
    return crc;
}

size_t tac_build_read(uint8_t out[8], uint8_t addr, uint16_t reg, uint16_t count)
{
    out[0] = addr; out[1] = TAC_FUNC_READ_INPUT;
    out[2] = (uint8_t)(reg >> 8); out[3] = (uint8_t)reg;
    out[4] = (uint8_t)(count >> 8); out[5] = (uint8_t)count;
    uint16_t c = tac_crc16(out, 6);
    out[6] = (uint8_t)c; out[7] = (uint8_t)(c >> 8);
    return 8;
}

bool tac_parse_read(const uint8_t *in, size_t n, uint8_t addr, uint16_t v[TAC_ROWS][TAC_COLS])
{
    const size_t need = TAC_RSP_LEN;
    if (n < need || in[0] != addr || in[1] != TAC_FUNC_READ_INPUT || in[2] != 2 * TAC_N) return false;
    uint16_t c = tac_crc16(in, need - 2);
    if (in[need - 2] != (uint8_t)c || in[need - 1] != (uint8_t)(c >> 8)) return false;
    for (int i = TAC_ROWS; i > 0; i--)
        for (int j = 0; j < TAC_COLS; j++) {
            int k = (i - 1) * TAC_COLS + j;
            v[TAC_ROWS - i][j] = (uint16_t)(in[3 + 2 * k] << 8 | in[4 + 2 * k]);
        }
    return true;
}

void tac_tare(tac_pad_t *p) { memcpy(p->base, p->raw, sizeof p->raw); }

uint32_t tac_force(const tac_pad_t *p, uint16_t noise)
{
    uint32_t s = 0;
    for (int i = 0; i < TAC_ROWS; i++)
        for (int j = 0; j < TAC_COLS; j++) {
            int d = (int)p->raw[i][j] - (int)p->base[i][j];
            if (d > (int)noise) s += (uint32_t)(d - noise);
        }
    return s;
}

/* ---------------------------------------------------------------- cinematique */
#define AX    12.0f
#define LL    38.0f
#define CR    8.0f
#define DELTA (-70.0f * 0.01745329252f)
#define EX    8.5f
#define ROD   14.0f
#define W_PAD (AX + LL * -0.17364817767f - 0.5f)      /* AX + L sin(-10 deg) - 0,5 */

float grip_s_of_theta(float th)
{
    float fx = AX - CR * sinf(th + DELTA), fz = -CR * cosf(th + DELTA);
    float dx = fx - EX;
    return -fz + sqrtf(ROD * ROD - dx * dx);
}
float grip_gap_of_theta(float th) { return 2.0f * (AX + LL * sinf(th) - W_PAD); }
float grip_theta_of_gap(float gap)
{
    float v = (gap * 0.5f + W_PAD - AX) / LL;
    return asinf(v < -1.0f ? -1.0f : (v > 1.0f ? 1.0f : v));
}
float grip_s_of_gap(float gap) { return grip_s_of_theta(grip_theta_of_gap(gap)); }
float grip_gap_of_s(float s)            /* dichotomie : s croit avec l'ecart sur 0..60 mm */
{
    float lo = 0.0f, hi = GRIP_GAP_MAX + 2.0f;
    if (s <= grip_s_of_gap(lo)) return lo;
    if (s >= grip_s_of_gap(hi)) return hi;
    for (int i = 0; i < 40; i++) { float m = 0.5f * (lo + hi); if (grip_s_of_gap(m) < s) lo = m; else hi = m; }
    return 0.5f * (lo + hi);
}

/* ---------------------------------------------------------------- serrage */
void grip_init(grip_ctrl_t *g)
{
    g->mode = GRIP_POSITION; g->target = 20.0f;
    g->gap_min = 0.5f; g->gap_max = GRIP_GAP_MAX; g->speed = 6.0f; g->seuil = 400;
}
float grip_clamp(const grip_ctrl_t *g, float v) { return v < g->gap_min ? g->gap_min : (v > g->gap_max ? g->gap_max : v); }
void  grip_set_opening(grip_ctrl_t *g, float mm) { g->mode = GRIP_POSITION; g->target = grip_clamp(g, mm); }
void  grip_grasp(grip_ctrl_t *g, uint32_t seuil) { g->seuil = seuil; g->mode = GRIP_SERRER; }

void grip_update(grip_ctrl_t *g, float measured_gap, uint32_t f_a, uint32_t f_b, bool ok, float dt)
{
    if (g->mode == GRIP_SERRER) {
        if (!ok) { g->mode = GRIP_ECHEC; g->target = measured_gap; return; }      /* capteurs muets */
        if (f_a >= g->seuil && f_b >= g->seuil) { g->mode = GRIP_TENU; g->target = measured_gap; return; }
        g->target = grip_clamp(g, g->target - g->speed * dt);
        if (g->target <= g->gap_min + 1e-3f && measured_gap <= g->gap_min + 0.3f) g->mode = GRIP_ECHEC;   /* rien */
    } else if (g->mode == GRIP_TENU) {
        if (ok && (f_a > g->seuil * 3 / 2 || f_b > g->seuil * 3 / 2)) g->target = grip_clamp(g, g->target + 0.5f * g->speed * dt);
    }
}

const char *grip_mode_name(const grip_ctrl_t *g)
{
    static const char *n[] = { "position", "serrage", "tenu", "echec" };
    return n[g->mode];
}
