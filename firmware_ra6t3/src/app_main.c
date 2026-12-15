/* Point d'entree applicatif. Dans le hal_entry.c genere par e2 studio, ajouter :
 *     extern void app_main(void);
 * et appeler app_main(); au debut de hal_entry(). */
#include "arm.h"
#include "hal.h"

void     hal_port_init(void);
void     hal_poll(void);
uint32_t hal_ticks(void);

void app_main(void)
{
    hal_port_init();
    arm_init();
    uint32_t done = hal_ticks();
    for (;;) {
        uint32_t now = hal_ticks();
        if (now != done) {
            if (now - done > 4u) done = now - 1u;   /* retard (calibration, etc.) : on se resynchronise */
            done++;
            arm_tick();
        }
        arm_background();
        hal_poll();
    }
}
