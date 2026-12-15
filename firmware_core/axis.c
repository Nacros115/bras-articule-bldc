#include "axis.h"
#include "arm_config.h"
#include "foc.h"
#include "hal.h"
#include <math.h>

static float clampf(float v, float lo, float hi) { return v < lo ? lo : (v > hi ? hi : v); }

void axis_init(axis_t *a, int id)
{
    static const int   pp[N_AXES]   = POLE_PAIRS;
    static const float gear[N_AXES] = GEAR_RATIO, jd[N_AXES] = JOINT_DIR, ul[N_AXES] = U_LIMIT;
    static const float ua[N_AXES] = U_ALIGN_AX, kp[N_AXES] = KP_VEL_AX, ki[N_AXES] = KI_VEL_AX;
    static const float vm[N_AXES] = JOINT_VMAX, am[N_AXES] = JOINT_AMAX, un[N_AXES] = JOINT_UNIT;
    static const float qn[N_AXES] = JOINT_MIN, qx[N_AXES] = JOINT_MAX, fe[N_AXES] = FOLLOW_ERR_MAX;
    *a = (axis_t){0};
    a->id = id; a->pole_pairs = pp[id]; a->gear = gear[id]; a->joint_dir = jd[id]; a->u_limit = ul[id];
    a->u_align = ua[id]; a->kp_vel = kp[id]; a->ki_vel = ki[id];
    a->vmax = vm[id] * un[id]; a->amax = am[id] * un[id]; a->qmin = qn[id] * un[id]; a->qmax = qx[id] * un[id];
    a->follow_max = fe[id] * un[id];
    a->dir = 1.0f;
}

bool axis_sense(axis_t *a, float dt)
{
    uint16_t raw;
    if (!hal_enc_read(a->id, &raw)) { a->enc_err++; return false; }
    a->enc_err = 0;
    if (!a->have_prev) { a->raw_prev = raw; a->have_prev = true; a->mpos = raw * (FOC_2PI / 16384.0f); return true; }
    int d = (int)raw - (int)a->raw_prev;          /* deroulement 14 bits */
    if (d > 8192) d -= 16384; else if (d < -8192) d += 16384;
    a->raw_prev = raw;
    float dp = d * (FOC_2PI / 16384.0f);
    a->mpos += dp;
    if (dt > 0.0f) {
        float k = dt / (VEL_LPF_TAU + dt);
        a->mvel += k * (a->dir * dp / dt - a->mvel);
    }
    return true;
}

static float motor_pos(const axis_t *a) { return a->dir * a->mpos; }
static float elec_angle(const axis_t *a) { return foc_wrap_2pi(a->pole_pairs * motor_pos(a) - a->zero_el); }

float axis_joint(const axis_t *a) { return a->joint_dir * (motor_pos(a) - a->home_m) / a->gear; }

void axis_set_home(axis_t *a)
{
    a->home_m = motor_pos(a);
    a->homed = true;
    a->target = a->ref = 0.0f; a->ref_vel = 0.0f;
}

void axis_set_joint(axis_t *a, float q)
{
    a->home_m = motor_pos(a) - q * a->gear / a->joint_dir;
    a->homed = true;
    a->target = a->ref = q; a->ref_vel = 0.0f; a->vint = 0.0f;
}

void axis_enable(axis_t *a, bool on)
{
    if (on) { a->target = a->ref = axis_joint(a); a->ref_vel = 0.0f; a->vint = 0.0f; }
    else    { a->uq = 0.0f; hal_pwm_set(a->id, 0.0f, 0.0f, 0.0f); }
    a->enabled = on;
}

void axis_set_target(axis_t *a, float q) { a->target = clampf(q, a->qmin, a->qmax); }

void axis_control(axis_t *a, float dt)
{
    if (!a->enabled) { hal_pwm_set(a->id, 0.0f, 0.0f, 0.0f); return; }

    /* generateur de trajectoire : vitesse et acceleration bornees */
    float e = a->target - a->ref;
    float vdes = sqrtf(2.0f * a->amax * fabsf(e));
    if (vdes > a->vmax) vdes = a->vmax;
    if (e < 0.0f) vdes = -vdes;
    a->ref_vel += clampf(vdes - a->ref_vel, -a->amax * dt, a->amax * dt);
    a->ref += a->ref_vel * dt;
    if (fabsf(e) < 2e-5f && fabsf(a->ref_vel) <= 2.0f * a->amax * dt) { a->ref = a->target; a->ref_vel = 0.0f; }

    /* position -> vitesse -> tension, cote moteur */
    float k = a->joint_dir * a->gear;
    float perr = (a->home_m + k * a->ref) - motor_pos(a);
    float vlim = 1.5f * a->vmax * a->gear;
    float vcmd = clampf(KP_POS * perr + k * a->ref_vel, -vlim, vlim);
    float verr = vcmd - a->mvel;
    float u = a->kp_vel * verr + a->vint;
    if ((u < a->u_limit && u > -a->u_limit) || (u * verr < 0.0f))    /* anti-emballement de l'integrale */
        a->vint = clampf(a->vint + a->ki_vel * verr * dt, -a->u_limit, a->u_limit);
    a->uq = clampf(a->kp_vel * verr + a->vint, -a->u_limit, a->u_limit);

    float duty[3];
    foc_svpwm(0.0f, a->uq, elec_angle(a), VBUS, duty);
    hal_pwm_set(a->id, duty[0], duty[1], duty[2]);
}

/* ---- calibration : on impose un vecteur tension tournant et on regarde le capteur ---- */
static void drive_angle(axis_t *a, float theta)
{
    float duty[3];
    foc_svpwm(a->u_align, 0.0f, theta, VBUS, duty);     /* vecteur de module u_align a l'angle electrique theta */
    hal_pwm_set(a->id, duty[0], duty[1], duty[2]);
}

static void sweep(axis_t *a, float from, float to, int ms)
{
    for (int i = 0; i <= ms; i++) {
        drive_angle(a, from + (to - from) * (float)i / (float)ms);
        hal_delay_ms(1);
        axis_sense(a, 0.0f);
    }
}

static float settle(axis_t *a, int ms)
{
    float acc = 0.0f; int n = 0;
    for (int i = 0; i < ms; i++) {
        hal_delay_ms(1);
        if (axis_sense(a, 0.0f) && i >= ms / 2) { acc += a->mpos; n++; }
    }
    return n ? acc / (float)n : a->mpos;
}

bool axis_calibrate(axis_t *a)
{
    a->calibrated = false; a->homed = false; a->enabled = false; a->have_prev = false;
    axis_sense(a, 0.0f); axis_sense(a, 0.0f);         /* l'AS5048A repond avec une trame de retard */
    drive_angle(a, 0.0f);
    float m0 = settle(a, 700);
    sweep(a, 0.0f, FOC_2PI, 1200);
    float m1 = settle(a, 400);
    sweep(a, FOC_2PI, 0.0f, 1200);
    float ma = settle(a, 500);                        /* angle 0 atteint "par le haut" */
    sweep(a, 0.0f, -FOC_2PI, 1200);
    sweep(a, -FOC_2PI, 0.0f, 1200);
    float mb = settle(a, 500);                        /* angle 0 atteint "par le bas" */
    hal_pwm_set(a->id, 0.0f, 0.0f, 0.0f);

    float delta = m1 - m0;                            /* attendu : +-2pi / paires de poles */
    float turn = fabsf(delta) * (float)a->pole_pairs / FOC_2PI;
    if (a->enc_err > 0 || turn < 0.7f || turn > 1.3f) return false;
    a->dir = (delta > 0.0f) ? 1.0f : -1.0f;
    a->zero_el = foc_wrap_2pi((float)a->pole_pairs * a->dir * 0.5f * (ma + mb));
    a->mvel = 0.0f;
    a->calibrated = true;
    return true;
}
