#include "kinematics.h"
#include "arm_config.h"
#include <math.h>

void kin_forward(const float q[3], float xyz[3])
{
    float r = ARM_L1 * sinf(q[1]) + ARM_L2 * sinf(q[1] + q[2]);
    float c = cosf(q[0]), s = sinf(q[0]);
    xyz[0] = r * c - ARM_D * s;
    xyz[1] = r * s + ARM_D * c;
    xyz[2] = ARM_H + ARM_L1 * cosf(q[1]) + ARM_L2 * cosf(q[1] + q[2]);
}

bool kin_inverse(const float xyz[3], float q[3])
{
    float rho2 = xyz[0] * xyz[0] + xyz[1] * xyz[1];
    float r2 = rho2 - ARM_D * ARM_D;
    if (r2 < 0.0f) return false;
    float r = sqrtf(r2);
    float zz = xyz[2] - ARM_H;
    float c3 = (r2 + zz * zz - ARM_L1 * ARM_L1 - ARM_L2 * ARM_L2) / (2.0f * ARM_L1 * ARM_L2);
    if (c3 > 1.0f || c3 < -1.0f) return false;
    q[2] = acosf(c3);                                          /* solution coude "vers l'avant" */
    q[1] = atan2f(r, zz) - atan2f(ARM_L2 * sinf(q[2]), ARM_L1 + ARM_L2 * cosf(q[2]));
    q[0] = atan2f(xyz[1], xyz[0]) - atan2f(ARM_D, r);
    return true;
}
