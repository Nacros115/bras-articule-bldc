#ifndef AXIS_H
#define AXIS_H
#include <stdint.h>
#include <stdbool.h>

typedef struct {
    /* configuration */
    int   id, pole_pairs;
    float gear, joint_dir, u_limit, u_align, kp_vel, ki_vel, vmax, amax, qmin, qmax, follow_max;   /* unites articulation : rad (pince : mm) */
    /* calibration */
    bool  calibrated, homed;
    float dir;            /* sens capteur vs sens electrique (+1/-1) */
    float zero_el;        /* angle electrique quand le capteur (corrige) vaut 0 */
    float home_m;         /* position moteur corrigee a l'angle articulaire 0 */
    /* mesure */
    uint16_t raw_prev;
    bool  have_prev;
    float mpos;           /* position moteur multi-tours, sens capteur (rad) */
    float mvel;           /* vitesse moteur filtree, sens corrige (rad/s) */
    int   enc_err;
    /* commande */
    bool  enabled;
    float target, ref, ref_vel;   /* articulation (rad) */
    float vint, uq;
} axis_t;

void  axis_init(axis_t *a, int id);
bool  axis_sense(axis_t *a, float dt);          /* lit l'encodeur, deroule les tours, filtre la vitesse */
void  axis_control(axis_t *a, float dt);        /* trajectoire + position + vitesse + SVPWM */
bool  axis_calibrate(axis_t *a);                /* bloquant (~5 s) : sens + zero electrique */
float axis_joint(const axis_t *a);              /* angle articulaire mesure (rad) */
void  axis_set_home(axis_t *a);                 /* la pose courante devient l'angle 0 */
void  axis_set_joint(axis_t *a, float q);       /* la pose courante vaut q (unites articulation) */
void  axis_enable(axis_t *a, bool on);
void  axis_set_target(axis_t *a, float q);      /* borne aux limites articulaires */
#endif
