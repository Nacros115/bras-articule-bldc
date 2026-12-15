#ifndef ARM_CTRL_H
#define ARM_CTRL_H
#include "axis.h"
#include "arm_config.h"

extern axis_t g_axis[N_AXES];

void arm_init(void);
void arm_tick(void);          /* a appeler a CTRL_HZ (contexte principal, pas en interruption) */
void arm_background(void);    /* a appeler en boucle : console serie */
void arm_command(char *line); /* execute une ligne de commande */
const char *arm_fault(void);  /* NULL si pas de defaut */
#if WITH_WRIST
const char *arm_grip_mode(void);   /* position / serrage / tenu / echec */
bool        arm_grip_homed(void);
#endif
#endif
