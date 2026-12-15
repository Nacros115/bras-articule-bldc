/* Test sur PC du coeur du firmware avec un modele simple de moteur + encodeur.
 *   make   (ou : gcc -O2 -I../firmware_core sim_main.c ../firmware_core/foc.c ../firmware_core/axis.c
 *            ../firmware_core/arm.c ../firmware_core/kinematics.c -lm -o sim && ./sim) */
#include "arm.h"
#include "foc.h"
#include "hal.h"
#include "kinematics.h"
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#if WITH_WRIST
#include "gripper.h"
#endif

typedef struct { double th, w, duty[3], sdir, off, push; } motor_t;
static motor_t M[N_AXES] = { { .sdir = 1, .off = 1.234 }, { .sdir = -1, .off = 4.321 }, { .sdir = -1, .off = 0.5 },
#if WITH_WRIST
                             { .sdir = 1, .off = 2.2 }, { .sdir = -1, .off = 5.9 }, { .sdir = 1, .off = 0.3 }
#endif
};
static bool s_en; static double s_time; static int s_quiet;

#if WITH_WRIST
/* pince : course reelle du chariot s = S0 + angle moteur * pas / 2pi ; butee aux patins en contact
 * ou sur l'objet (largeur s_obj, 0 = pas d'objet) */
#define S0 14.0
static double s_obj;
static double grip_s_phys(void) { return S0 + M[5].th * 0.7 / (2 * M_PI); }
static double grip_gap_phys(void) { return grip_gap_of_s((float)grip_s_phys()); }
#endif

static void physics(double dt)
{
    const double pp = 7;
    for (int i = 0; i < N_AXES; i++) {
        motor_t *m = &M[i];
        /* J1/J2 : 5010 750 KV (R phase ~0,2 ohm, Kt ~0,0127 N.m/A, rotor plus lourd) ; autres : gimbal */
        const int big = (i < 2);
        const double R = big ? 0.2 : 15.0, Kt = big ? 0.0127 : 0.06, J = big ? 4.0e-5 : 1.0e-5,
                     b = 5e-5, Tf = big ? 0.004 : 0.002;
        double a = m->duty[0] * VBUS, bb = m->duty[1] * VBUS, c = m->duty[2] * VBUS;
        double ual = (2 * a - bb - c) / 3.0, ube = (bb - c) / sqrt(3.0);
        if (!s_en) ual = ube = 0;
        double the = pp * m->th;
        double uq = -ual * sin(the) + ube * cos(the);
        double T = Kt * (uq - Kt * m->w) / R - b * m->w - Tf * tanh(m->w / 0.05);
        m->w += T / J * dt; m->th += m->w * dt;
        m->push = 0;
#if WITH_WRIST
        if (i == 5) {                    /* butee de la pince : patins en contact ou objet */
            double smin = s_obj > 0 ? grip_s_of_gap((float)s_obj) : grip_s_of_gap(0.0f);
            if (grip_s_phys() < smin) {
                m->th = (smin - S0) * 2 * M_PI / 0.7; if (m->w < 0) m->w = 0;
                m->push = T < 0 ? -T : 0;  /* couple de serrage */
            }
        }
#endif
    }
    s_time += dt;
}

void hal_pwm_set(int ax, float da, float db, float dc) { M[ax].duty[0] = da; M[ax].duty[1] = db; M[ax].duty[2] = dc; }
void hal_driver_enable(bool on) { s_en = on; }
bool hal_enc_read(int ax, uint16_t *raw)
{
    double a = fmod(M[ax].sdir * M[ax].th + M[ax].off, 2 * M_PI); if (a < 0) a += 2 * M_PI;
    *raw = (uint16_t)(a / (2 * M_PI) * 16384.0) & 0x3FFF; return true;
}
void hal_delay_ms(uint32_t ms) { for (uint32_t i = 0; i < ms * 20; i++) physics(50e-6); }
uint32_t hal_millis(void) { return (uint32_t)(s_time * 1000); }
void hal_uart_write(const char *s, size_t n) { if (!s_quiet) fwrite(s, 1, n, stdout); }
int  hal_uart_getc(void) { return -1; }
bool hal_estop_pressed(void) { return false; }
void hal_led(int n, bool on) { (void)n; (void)on; }

#if WITH_WRIST
/* capteurs tactiles simules : repondent a la requete Modbus ; la pression suit le couple de serrage */
static uint8_t q[2][80]; static int qn[2], qr[2];
void hal_sens_write(int ch, const uint8_t *d, size_t n)
{
    if (n != 8 || d[0] != 1 || d[1] != 4) return;
    double F = s_obj > 0 ? M[5].push / 0.016 * 800.0 : 0.0;     /* ~800 a pleine tension */
    uint8_t *r = q[ch]; r[0] = 1; r[1] = 4; r[2] = 64;
    for (int k = 0; k < 32; k++) { uint16_t v = (uint16_t)(200 + (F > 0 ? F / 32 + 30 : 0)); r[3 + 2 * k] = v >> 8; r[4 + 2 * k] = v & 0xFF; }
    uint16_t c = tac_crc16(r, 67); r[67] = c & 0xFF; r[68] = c >> 8;
    qn[ch] = 69; qr[ch] = 0;
}
int hal_sens_getc(int ch) { return qr[ch] < qn[ch] ? q[ch][qr[ch]++] : -1; }
#endif

static void run(double seconds)
{
    int n = (int)(seconds * CTRL_HZ);
    for (int i = 0; i < n; i++) { for (int k = 0; k < 10; k++) physics(1.0 / CTRL_HZ / 10); arm_tick(); }
}
static void cmd(const char *c) { char b[64]; strcpy(b, c); printf("> %s\n", c); arm_command(b); }
static int fails;
#define CHECK(cond, msg) do { if (!(cond)) { printf("ECHEC: %s\n", msg); fails++; } else printf("ok: %s\n", msg); } while (0)

int main(void)
{
    /* 1. cinematique : aller-retour directe/inverse */
    double worst = 0;
    for (float a = -2.5f; a < 2.5f; a += 0.37f) for (float b = -1.5f; b < 1.5f; b += 0.31f) for (float c = 0.1f; c < 2.3f; c += 0.29f) {
        float q[3] = { a, b, c }, x[3], q2[3], x2[3];
        kin_forward(q, x);
        if (!kin_inverse(x, q2)) { worst = 1e9; continue; }
        kin_forward(q2, x2);
        for (int i = 0; i < 3; i++) if (fabs(x[i] - x2[i]) > worst) worst = fabs(x[i] - x2[i]);
    }
    printf("cinematique : erreur max aller-retour %.4f mm\n", worst);
    CHECK(worst < 0.05, "cinematique inverse coherente avec la directe");

    /* 2. calibration avec sens capteur et offsets inconnus */
    arm_init();
    cmd("cal");
    for (int i = 0; i < N_AXES; i++) {
        double exp_zero = fmod(7 * M[i].sdir * M[i].off, 2 * M_PI); if (exp_zero < 0) exp_zero += 2 * M_PI;
        double e = fabs(foc_wrap_pi((float)(g_axis[i].zero_el - exp_zero)));
        printf("axe %d : dir %+.0f (attendu %+.0f), erreur zero electrique %.3f rad\n", i, g_axis[i].dir, M[i].sdir, e);
        CHECK(g_axis[i].calibrated && g_axis[i].dir == M[i].sdir && e < 0.15, "calibration");
    }
    /* 3. suivi de position */
    cmd("home"); cmd("en");
#if WITH_WRIST
    cmd("j 45 -30 60 45 -90");
    float tgt[5] = { 45, -30, 60, 45, -90 };
    run(5.0);
    for (int i = 0; i < 5; i++) {
#else
    cmd("j 45 -30 60");
    float tgt[3] = { 45, -30, 60 };
    run(4.0);
    for (int i = 0; i < 3; i++) {
#endif
        float q = axis_joint(&g_axis[i]) * 180.0f / FOC_PI;
        printf("axe %d : %.2f deg (consigne %.1f)\n", i, q, tgt[i]);
        CHECK(fabsf(q - tgt[i]) < 0.5f, "position atteinte");
    }
    CHECK(arm_fault() == NULL, "aucun defaut");
    /* 4. consigne cartesienne */
    cmd("xyz 120 40 180"); run(4.0); cmd("pos");
    float q[3], x[3]; for (int i = 0; i < 3; i++) q[i] = axis_joint(&g_axis[i]);
    kin_forward(q, x);
    CHECK(fabsf(x[0] - 120) < 1.5f && fabsf(x[1] - 40) < 1.5f && fabsf(x[2] - 180) < 1.5f, "point cartesien atteint");
    /* 5. limites et securite */
    cmd("j 500 0 0"); run(4.0);
    CHECK(fabsf(axis_joint(&g_axis[0]) * 180.0f / FOC_PI - 170.0f) < 0.5f, "butee logicielle respectee");
#if WITH_WRIST
    /* 6. pince : prise d'origine, ouverture, serrage a force sur un objet de 25 mm */
    cmd("gh"); run(8.0);
    printf("pince : chariot mesure %.3f / reel %.3f mm (contact %.3f)\n", axis_joint(&g_axis[AXIS_GRIP]), grip_s_phys(), grip_s_of_gap(0.0f));
    CHECK(arm_grip_homed() && fabs(axis_joint(&g_axis[AXIS_GRIP]) - grip_s_phys()) < 0.15, "prise d'origine de la pince");
    run(3.0);
    printf("pince a %.2f mm (consigne 10)\n", grip_gap_phys());
    CHECK(fabs(grip_gap_phys() - 10.0) < 0.5, "ouverture 10 mm apres la prise d'origine");
    cmd("g 40"); run(5.0);
    printf("pince a %.2f mm (consigne 40)\n", grip_gap_phys());
    CHECK(fabs(grip_gap_phys() - 40.0) < 0.5, "ouverture 40 mm");
    cmd("tz"); s_obj = 25.0;
    cmd("gf 400"); run(8.0); cmd("st");
    printf("pince : %s, ecart reel %.2f mm (objet 25)\n", arm_grip_mode(), grip_gap_phys());
    CHECK(!strcmp(arm_grip_mode(), "tenu") && fabs(grip_gap_phys() - 25.0) < 0.5 && arm_fault() == NULL, "objet de 25 mm serre et tenu");
    s_obj = 0; cmd("g 40"); run(5.0);
    CHECK(fabs(grip_gap_phys() - 40.0) < 0.5 && arm_fault() == NULL, "reouverture apres serrage");
#endif
    M[0].w = 0; M[0].th += 3.0;          /* choc : l'axe 0 saute de 3 rad moteur = 34 deg articulation */
    run(0.05);
    CHECK(arm_fault() != NULL, "defaut de suivi detecte");
    printf(fails ? "\n%d ECHEC(S)\n" : "\nTOUS LES TESTS PASSENT\n", fails);
    return fails;
}
