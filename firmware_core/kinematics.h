#ifndef KINEMATICS_H
#define KINEMATICS_H
#include <stdbool.h>
/* Angles en rad. q[0] lacet (autour de Z), q[1] epaule depuis la verticale, q[2] coude relatif.
 * Positions en mm, origine au centre de la base, Z vers le haut. */
void kin_forward(const float q[3], float xyz[3]);
bool kin_inverse(const float xyz[3], float q[3]);   /* false si hors d'atteinte */
#endif
