#include "foc.h"
#include <math.h>

float foc_wrap_2pi(float a)
{
    a = fmodf(a, FOC_2PI);
    return (a < 0.0f) ? a + FOC_2PI : a;
}

float foc_wrap_pi(float a)
{
    a = foc_wrap_2pi(a);
    return (a > FOC_PI) ? a - FOC_2PI : a;
}

void foc_svpwm(float ud, float uq, float theta_el, float vbus, float duty[3])
{
    float s = sinf(theta_el), c = cosf(theta_el);
    float ua_ = ud * c - uq * s;                 /* Park inverse */
    float ub_ = ud * s + uq * c;
    float u[3];
    u[0] = ua_;                                  /* Clarke inverse */
    u[1] = -0.5f * ua_ + 0.8660254f * ub_;
    u[2] = -0.5f * ua_ - 0.8660254f * ub_;
    float mx = u[0], mn = u[0];
    for (int i = 1; i < 3; i++) { if (u[i] > mx) mx = u[i]; if (u[i] < mn) mn = u[i]; }
    float shift = -0.5f * (mx + mn);             /* injection du point milieu = SVPWM */
    for (int i = 0; i < 3; i++) {
        float d = 0.5f + (u[i] + shift) / vbus;
        duty[i] = (d < 0.0f) ? 0.0f : (d > 1.0f ? 1.0f : d);
    }
}
