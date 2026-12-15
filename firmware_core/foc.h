#ifndef FOC_H
#define FOC_H
#define FOC_2PI   6.28318530718f
#define FOC_PI    3.14159265359f

float foc_wrap_2pi(float a);     /* -> [0, 2pi[ */
float foc_wrap_pi(float a);      /* -> ]-pi, pi] */
/* Vecteur tension (ud, uq) dans le repere rotor d'angle electrique theta -> rapports cycliques SVPWM. */
void  foc_svpwm(float ud, float uq, float theta_el, float vbus, float duty[3]);
#endif
