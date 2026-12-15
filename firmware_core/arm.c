#include "arm.h"
#include "foc.h"
#include "hal.h"
#include "kinematics.h"
#include <math.h>
#include <stdlib.h>
#include <string.h>
#if WITH_WRIST
#include "gripper.h"
#endif

#define DEG (FOC_PI / 180.0f)

axis_t g_axis[N_AXES];
static const char *s_fault;
static bool s_enabled;

/* ---------------------------------------------------------------- sortie texte (sans printf flottant) */
static void put(const char *s) { hal_uart_write(s, strlen(s)); }

static void put_f(float v, int dec)
{
    char b[24]; int i = 0;
    if (v < 0.0f) { b[i++] = '-'; v = -v; }
    long scale = 1; for (int k = 0; k < dec; k++) scale *= 10;
    long n = (long)(v * (float)scale + 0.5f);
    long ip = n / scale, fp = n % scale;
    char t[12]; int j = 0;
    do { t[j++] = (char)('0' + ip % 10); ip /= 10; } while (ip && j < 11);
    while (j) b[i++] = t[--j];
    if (dec) { b[i++] = '.'; for (long s = scale / 10; s; s /= 10) b[i++] = (char)('0' + (fp / s) % 10); }
    b[i] = 0; put(b);
}

static void put3(const char *label, const float v[3], float k, int dec)
{
    put(label);
    for (int i = 0; i < 3; i++) { put(" "); put_f(v[i] * k, dec); }
    put("\r\n");
}

/* ---------------------------------------------------------------- etat */
const char *arm_fault(void) { return s_fault; }

static void arm_disable(const char *why)
{
    hal_driver_enable(false);
    for (int i = 0; i < N_AXES; i++) axis_enable(&g_axis[i], false);
    s_enabled = false;
    if (why) { s_fault = why; put("DEFAUT: "); put(why); put("\r\n"); }
}

static bool arm_ready(void)
{
    for (int i = 0; i < N_AXES; i++) if (!g_axis[i].calibrated || !g_axis[i].homed) return false;
    return true;
}

/* ---------------------------------------------------------------- poignet + pince */
#if WITH_WRIST
static grip_ctrl_t s_grip;
static tac_pad_t   s_pad[2];
static bool        s_grip_homed;
static int         s_grip_homing;          /* 0 : non ; >0 : ticks ecoules */
static float       s_grip_u0, s_grip_qmin0;
#define S_CONTACT  (grip_s_of_gap(0.0f))   /* course du chariot quand les patins se touchent */

const char *arm_grip_mode(void) { return grip_mode_name(&s_grip); }
bool        arm_grip_homed(void) { return s_grip_homed; }
static float grip_gap(void) { return grip_gap_of_s(axis_joint(&g_axis[AXIS_GRIP])); }

static void tac_poll(int ch, uint32_t now)
{
    tac_pad_t *p = &s_pad[ch];
    int c;
    if (p->waiting) {
        while (p->n < sizeof p->buf && (c = hal_sens_getc(ch)) >= 0) p->buf[p->n++] = (uint8_t)c;
        if (p->n >= TAC_RSP_LEN) {
            p->ok = tac_parse_read(p->buf, p->n, 1, p->raw);
            if (!p->ok) p->errors++;
            p->waiting = false;
        } else if (now - p->sent_ms > 40u) { p->ok = false; p->errors++; p->waiting = false; }
    } else if (now - p->sent_ms >= 20u) {                       /* 50 Hz par doigt */
        uint8_t req[8];
        while (hal_sens_getc(ch) >= 0) { }
        tac_build_read(req, 1, TAC_REG_DATA, TAC_N);
        hal_sens_write(ch, req, 8);
        p->n = 0; p->sent_ms = now; p->waiting = true;
    }
}

static void grip_home_end(bool ok)
{
    axis_t *a = &g_axis[AXIS_GRIP];
    a->u_limit = s_grip_u0; a->qmin = s_grip_qmin0;
    s_grip_homing = 0;
    if (ok) {
        axis_set_joint(a, S_CONTACT);
        s_grip_homed = true;
        grip_set_opening(&s_grip, 10.0f);
        put("pince : zero = patins en contact, ouverture a 10 mm\r\n> ");
    } else {
        axis_set_target(a, axis_joint(a));
        put("pince : pas de contact trouve en 15 s\r\n> ");
    }
}

static void wrist_tick(float dt)
{
    static uint32_t div;
    axis_t *a = &g_axis[AXIS_GRIP];
    uint32_t now = hal_millis();
    tac_poll(0, now); tac_poll(1, now);
    if (s_grip_homing && !s_enabled) { grip_home_end(false); return; }
    if (s_grip_homing) {                         /* fermeture douce jusqu'au contact des patins */
        s_grip_homing++;
        a->target -= 1.0f * dt;                  /* chariot a 1 mm/s vers le haut */
        if (a->ref - axis_joint(a) < -0.4f) grip_home_end(true);
        else if (s_grip_homing > (int)(15.0f * CTRL_HZ)) grip_home_end(false);
        return;
    }
    if (!s_grip_homed || !s_enabled || ++div < (uint32_t)(CTRL_HZ / 100.0f)) return;    /* 100 Hz */
    div = 0;
    grip_update(&s_grip, grip_gap(), tac_force(&s_pad[0], TAC_NOISE), tac_force(&s_pad[1], TAC_NOISE),
                s_pad[0].ok && s_pad[1].ok, 0.01f);
    axis_set_target(a, grip_s_of_gap(s_grip.target));
}
#endif

void arm_init(void)
{
    for (int i = 0; i < N_AXES; i++) axis_init(&g_axis[i], i);
    hal_driver_enable(false);
    s_fault = NULL; s_enabled = false;
#if WITH_WRIST
    grip_init(&s_grip);
    memset(s_pad, 0, sizeof s_pad);
    s_grip_homed = false; s_grip_homing = 0;
    put("\r\nBras 5 axes + pince BLDC - tapez 'help'\r\n> ");
#else
    put("\r\nBras 3 axes BLDC - tapez 'help'\r\n> ");
#endif
}

void arm_tick(void)
{
    const float dt = 1.0f / CTRL_HZ;
    for (int i = 0; i < N_AXES; i++) {
        axis_t *a = &g_axis[i];
        axis_sense(a, dt);
        if (s_enabled && a->enc_err > ENC_ERR_MAX) arm_disable("encodeur");
        bool check = true;
#if WITH_WRIST
        if (i == AXIS_GRIP && s_grip_homing) check = false;
#endif
        if (s_enabled && check && fabsf(a->ref - axis_joint(a)) > a->follow_max) arm_disable("erreur de suivi");
    }
#if WITH_WRIST
    wrist_tick(dt);
#endif
    if (s_enabled && hal_estop_pressed()) arm_disable("arret bouton");
    for (int i = 0; i < N_AXES; i++) axis_control(&g_axis[i], dt);
    hal_led(0, s_enabled);
    hal_led(1, s_fault != NULL);
}

/* ---------------------------------------------------------------- commandes */
static int parse_floats(char *s, float *v, int max)
{
    int n = 0;
    while (n < max) {
        char *end;
        float f = strtof(s, &end);
        if (end == s) break;
        v[n++] = f; s = end;
    }
    return n;
}

static void cmd_pos(void)
{
    float q[3], xyz[3];
    for (int i = 0; i < 3; i++) q[i] = axis_joint(&g_axis[i]);
    kin_forward(q, xyz);
    put3("articulations (deg):", q, 1.0f / DEG, 2);
    put3(WITH_WRIST ? "centre du poignet xyz (mm):" : "outil xyz (mm):", xyz, 1.0f, 1);
#if WITH_WRIST
    put("poignet tangage "); put_f(axis_joint(&g_axis[3]) / DEG, 2);
    put(" rotation "); put_f(axis_joint(&g_axis[4]) / DEG, 2);
    put(" deg | pince "); put_f(grip_gap(), 1); put(s_grip_homed ? " mm\r\n" : " mm (NON-ref : 'gh')\r\n");
#endif
}

#if WITH_WRIST
static void cmd_tactile(void)
{
    for (int k = 0; k < 2; k++) {
        put(k ? "doigt B : " : "doigt A : "); put(s_pad[k].ok ? "ok" : "MUET");
        put(", force "); put_f((float)tac_force(&s_pad[k], TAC_NOISE), 0);
        put(", erreurs "); put_f((float)s_pad[k].errors, 0); put("\r\n");
        for (int i = 0; i < TAC_ROWS; i++) {
            for (int j = 0; j < TAC_COLS; j++) { put(" "); put_f((float)s_pad[k].raw[i][j], 0); }
            put("\r\n");
        }
    }
}
#endif

static void cmd_status(void)
{
    put(s_enabled ? "actif" : "inactif"); put(s_fault ? " | defaut: " : ""); put(s_fault ? s_fault : ""); put("\r\n");
    for (int i = 0; i < N_AXES; i++) {
        axis_t *a = &g_axis[i];
        put("axe "); put_f((float)i, 0);
        put(a->calibrated ? " cal" : " NON-cal"); put(a->homed ? " ref" : " NON-ref");
        put(" dir "); put_f(a->dir, 0); put(" zero_el "); put_f(a->zero_el, 4);
#if WITH_WRIST
        if (i == AXIS_GRIP) { put(" chariot "); put_f(axis_joint(a), 3); put(" mm"); }
        else
#endif
        { put(" q "); put_f(axis_joint(a) / DEG, 2); }
        put(" uq "); put_f(a->uq, 2);
        put(" err_enc "); put_f((float)a->enc_err, 0); put("\r\n");
    }
#if WITH_WRIST
    put("pince : "); put_f(grip_gap(), 1); put(" mm, "); put(grip_mode_name(&s_grip));
    put(s_grip_homed ? "" : " (NON-ref)"); put(" | forces "); put_f((float)tac_force(&s_pad[0], TAC_NOISE), 0);
    put(" "); put_f((float)tac_force(&s_pad[1], TAC_NOISE), 0); put("\r\n");
#endif
}

void arm_command(char *line)
{
    float v[4]; int n;
    while (*line == ' ') line++;
    if (!*line) return;
    if (!strncmp(line, "help", 4)) {
        put("cal [n]        calibre le(s) moteur(s) (bras inactif, articulations libres)\r\n"
            "set n dir zero recharge une calibration connue (valeurs affichees par 'st')\r\n"
            "home           la pose actuelle devient le zero (bras tendu a la verticale)\r\n"
            "en / dis       active / desactive la puissance\r\n"
            "j a b c        consigne articulaire en degres\r\n"
            "xyz x y z      consigne cartesienne en mm\r\n"
            "pos / st       position / etat\r\n"
            "ulim n volts   tension max de l'axe n\r\n"
#if WITH_WRIST
            "j a b c d e    idem avec le poignet (d = tangage, e = rotation)\r\n"
            "gh             prise d'origine de la pince (se ferme doucement, bras actif)\r\n"
            "g mm / go      ouverture de la pince (ecart entre patins) / ouverture maximale\r\n"
            "gf seuil       serrer jusqu'a ce que les 2 doigts sentent 'seuil' (ex. 400)\r\n"
            "t / tz         matrices des 2 capteurs / tare (pince ouverte, rien entre les doigts)\r\n"
#endif
            );
    } else if (!strncmp(line, "cal", 3)) {
        if (s_enabled) { put("desactiver d'abord (dis)\r\n"); return; }
        n = parse_floats(line + 3, v, 1);
        hal_driver_enable(true);
        for (int i = 0; i < N_AXES; i++) {
            if (n && (int)v[0] != i) continue;
            put("calibration axe "); put_f((float)i, 0); put("... ");
            put(axis_calibrate(&g_axis[i]) ? "ok\r\n" : "ECHEC (cablage, alimentation, paires de poles ?)\r\n");
        }
        hal_driver_enable(false);
        cmd_status();
    } else if (!strncmp(line, "set", 3)) {
        n = parse_floats(line + 3, v, 3);
        if (n == 3 && v[0] >= 0 && v[0] < N_AXES && !s_enabled) {
            axis_t *a = &g_axis[(int)v[0]];
            a->dir = v[1] < 0 ? -1.0f : 1.0f; a->zero_el = foc_wrap_2pi(v[2]); a->calibrated = true; a->homed = false;
            put("ok\r\n");
        } else put("usage: set n dir zero (bras inactif)\r\n");
    } else if (!strncmp(line, "home", 4)) {
        if (s_enabled) { put("desactiver d'abord (dis)\r\n"); return; }
        for (int i = 0; i < N_AXES; i++) axis_set_home(&g_axis[i]);
#if WITH_WRIST
        /* la pince a sa propre prise d'origine (gh) : valeur provisoire au milieu de la course */
        axis_set_joint(&g_axis[AXIS_GRIP], 14.0f);
        s_grip_homed = false;
#endif
        put("zero enregistre\r\n");
    } else if (!strncmp(line, "en", 2)) {
        if (!arm_ready()) { put("faire 'cal' puis 'home' d'abord\r\n"); return; }
        s_fault = NULL;
        for (int i = 0; i < N_AXES; i++) axis_enable(&g_axis[i], true);
        hal_driver_enable(true);
        s_enabled = true;
#if WITH_WRIST
        if (s_grip_homed) grip_set_opening(&s_grip, grip_gap());
#endif
        put("actif\r\n");
    } else if (!strncmp(line, "dis", 3)) {
        arm_disable(NULL); put("inactif\r\n");
    } else if (line[0] == 'j' && (line[1] == ' ' || !line[1])) {
        float w[5];
        n = parse_floats(line + 1, w, 5);
        if (n != 3 && !(WITH_WRIST && n == 5)) { put(WITH_WRIST ? "usage: j a b c [d e]\r\n" : "usage: j a b c\r\n"); return; }
        for (int i = 0; i < n; i++) axis_set_target(&g_axis[i], w[i] * DEG);
#if WITH_WRIST
    } else if (!strncmp(line, "gh", 2)) {
        if (!s_enabled) { put("activer d'abord (en)\r\n"); return; }
        axis_t *a = &g_axis[AXIS_GRIP];
        s_grip_u0 = a->u_limit; s_grip_qmin0 = a->qmin;
        a->u_limit = GRIP_HOME_U; a->qmin = -1e6f;
        a->target = axis_joint(a);
        s_grip_homed = false; s_grip_homing = 1;
        put("fermeture lente...\r\n");
    } else if (!strncmp(line, "go", 2)) {
        if (!s_grip_homed) { put("faire 'gh' d'abord\r\n"); return; }
        grip_set_opening(&s_grip, GRIP_GAP_MAX - 0.5f);
    } else if (!strncmp(line, "gf", 2)) {
        if (!s_grip_homed) { put("faire 'gh' d'abord\r\n"); return; }
        if (parse_floats(line + 2, v, 1) != 1 || v[0] <= 0) { put("usage: gf seuil\r\n"); return; }
        grip_grasp(&s_grip, (uint32_t)v[0]); put("serrage...\r\n");
    } else if (line[0] == 'g' && line[1] == ' ') {
        if (!s_grip_homed) { put("faire 'gh' d'abord\r\n"); return; }
        if (parse_floats(line + 1, v, 1) != 1) { put("usage: g mm\r\n"); return; }
        grip_set_opening(&s_grip, v[0]);
    } else if (!strncmp(line, "tz", 2)) {
        tac_tare(&s_pad[0]); tac_tare(&s_pad[1]); put("tare faite\r\n");
    } else if (line[0] == 't' && (line[1] == 0 || line[1] == ' ')) {
        cmd_tactile();
#endif
    } else if (!strncmp(line, "xyz", 3)) {
        float q[3];
        n = parse_floats(line + 3, v, 3);
        if (n != 3) { put("usage: xyz x y z\r\n"); return; }
        if (!kin_inverse(v, q)) { put("hors d'atteinte\r\n"); return; }
        for (int i = 0; i < 3; i++)
            if (q[i] < g_axis[i].qmin || q[i] > g_axis[i].qmax) { put("hors limites articulaires\r\n"); return; }
        for (int i = 0; i < 3; i++) axis_set_target(&g_axis[i], q[i]);
        put3("-> articulations (deg):", q, 1.0f / DEG, 2);
    } else if (!strncmp(line, "pos", 3)) {
        cmd_pos();
    } else if (!strncmp(line, "st", 2)) {
        cmd_status();
    } else if (!strncmp(line, "ulim", 4)) {
        n = parse_floats(line + 4, v, 2);
        if (n == 2 && v[0] >= 0 && v[0] < N_AXES && v[1] > 0 && v[1] <= VBUS * 0.577f) g_axis[(int)v[0]].u_limit = v[1];
        else put("usage: ulim n volts (max VBUS/1.73)\r\n");
    } else {
        put("commande inconnue - 'help'\r\n");
    }
}

void arm_background(void)
{
    static char line[64]; static int len;
    int c;
    while ((c = hal_uart_getc()) >= 0) {
        if (c == '\r' || c == '\n') {
            if (len) { put("\r\n"); line[len] = 0; len = 0; arm_command(line); put("> "); }
        } else if ((c == 8 || c == 127) && len) {
            len--; put("\b \b");
        } else if (c >= 32 && len < (int)sizeof line - 1) {
            line[len++] = (char)c; char e = (char)c; hal_uart_write(&e, 1);
        }
    }
}
