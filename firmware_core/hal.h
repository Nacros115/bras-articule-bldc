/* Couche d'abstraction materielle : a implementer pour chaque cible (RA6T3/FSP, simulation PC...). */
#ifndef HAL_H
#define HAL_H
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>

void     hal_pwm_set(int axis, float da, float db, float dc);  /* rapports cycliques 0..1 des 3 phases */
void     hal_driver_enable(bool on);                           /* broche EN commune des drivers */
bool     hal_enc_read(int axis, uint16_t *raw14);              /* angle brut 14 bits ; false = trame invalide */
void     hal_delay_ms(uint32_t ms);
uint32_t hal_millis(void);
void     hal_uart_write(const char *s, size_t n);
int      hal_uart_getc(void);                                  /* -1 si rien */
bool     hal_estop_pressed(void);                              /* bouton utilisateur = arret */
void     hal_led(int n, bool on);

/* Capteurs tactiles (seulement avec WITH_WRIST) : un UART 115200 8N1 par doigt, ch = 0 (A) ou 1 (B). */
void     hal_sens_write(int ch, const uint8_t *d, size_t n);
int      hal_sens_getc(int ch);                                /* -1 si rien */

#endif
