/* Implementation de hal.h pour la FPB-RA6T3 avec le Flexible Software Package (FSP).
 * Les noms d'instances (g_pwm1..5, g_ctrl_timer, g_spi0, g_uart0) et de callbacks doivent etre ceux
 * saisis dans le configurateur FSP : voir FSP_CONFIG.md. */
#include "hal_data.h"
#include "hal.h"
#include "arm_config.h"

#if N_AXES > 3
#error "La FPB-RA6T3 n'a que 9 sorties PWM utilisables : compiler avec WITH_WRIST=0 (voir FSP_CONFIG.md, section 7)"
#endif

/* ---------------------------------------------------------------- brochage */
#define PIN_CS0     BSP_IO_PORT_00_PIN_08   /* D7  : CS encodeur base   */
#define PIN_CS1     BSP_IO_PORT_00_PIN_06   /* D8  : CS encodeur epaule */
#define PIN_CS2     BSP_IO_PORT_05_PIN_00   /* D4  : CS encodeur coude  */
#define PIN_EN      BSP_IO_PORT_01_PIN_05   /* D2  : EN des 3 drivers   */
#define PIN_LED1    BSP_IO_PORT_02_PIN_07
#define PIN_LED2    BSP_IO_PORT_02_PIN_06
#define PIN_SW1     BSP_IO_PORT_03_PIN_04   /* bouton S1 (actif a l'etat bas) */

#define PWM_ACTIVE_HIGH   1   /* mettre 0 si, a l'oscilloscope, le rapport cyclique sort inverse */

typedef struct { gpt_instance_ctrl_t *ctrl; uint32_t pin; } pwm_out_t;

/*                         phase U                              phase V                              phase W            */
static const pwm_out_t s_pwm[N_AXES][3] = {
    { { &g_pwm1_ctrl, GPT_IO_PIN_GTIOCA }, { &g_pwm1_ctrl, GPT_IO_PIN_GTIOCB }, { &g_pwm2_ctrl, GPT_IO_PIN_GTIOCA } },  /* P409 P408 P113 */
    { { &g_pwm2_ctrl, GPT_IO_PIN_GTIOCB }, { &g_pwm3_ctrl, GPT_IO_PIN_GTIOCA }, { &g_pwm3_ctrl, GPT_IO_PIN_GTIOCB } },  /* P102 P403 P112 */
    { { &g_pwm4_ctrl, GPT_IO_PIN_GTIOCA }, { &g_pwm4_ctrl, GPT_IO_PIN_GTIOCB }, { &g_pwm5_ctrl, GPT_IO_PIN_GTIOCA } },  /* P302 P301 P101 */
};
static const bsp_io_port_pin_t s_cs[N_AXES] = { PIN_CS0, PIN_CS1, PIN_CS2 };

/* ---------------------------------------------------------------- tick de commande (AGT0) */
static volatile uint32_t s_ticks;
void ctrl_timer_callback(timer_callback_args_t *p_args)
{
    if (TIMER_EVENT_CYCLE_END == p_args->event) s_ticks++;
}
uint32_t hal_ticks(void) { return s_ticks; }
uint32_t hal_millis(void) { return (uint32_t)((uint64_t)s_ticks * 1000u / (uint32_t)CTRL_HZ); }

/* ---------------------------------------------------------------- UART (SCI0), emission non bloquante */
#define RX_SZ 128u
#define TX_SZ 2048u
static volatile uint8_t  s_rx[RX_SZ];
static volatile uint32_t s_rx_w, s_rx_r;
static uint8_t           s_tx[TX_SZ];
static uint32_t          s_tx_w, s_tx_r;
static uint8_t           s_tx_chunk[32];
static volatile bool     s_tx_busy;

void uart0_callback(uart_callback_args_t *p_args)
{
    if (UART_EVENT_RX_CHAR == p_args->event) {
        uint32_t w = s_rx_w;
        s_rx[w % RX_SZ] = (uint8_t)p_args->data;
        s_rx_w = w + 1;
    } else if (UART_EVENT_TX_COMPLETE == p_args->event) {
        s_tx_busy = false;
    }
}

void hal_poll(void)
{
    if (s_tx_busy || s_tx_r == s_tx_w) return;
    uint32_t n = 0;
    while (n < sizeof s_tx_chunk && s_tx_r != s_tx_w) s_tx_chunk[n++] = s_tx[s_tx_r++ % TX_SZ];
    s_tx_busy = true;
    if (FSP_SUCCESS != R_SCI_UART_Write(&g_uart0_ctrl, s_tx_chunk, n)) s_tx_busy = false;
}

void hal_uart_write(const char *s, size_t n)
{
    for (size_t i = 0; i < n; i++) {
        if (s_tx_w - s_tx_r >= TX_SZ) break;          /* tampon plein : on perd la fin */
        s_tx[s_tx_w++ % TX_SZ] = (uint8_t)s[i];
    }
    hal_poll();
}

int hal_uart_getc(void)
{
    if (s_rx_r == s_rx_w) return -1;
    return s_rx[s_rx_r++ % RX_SZ];
}

/* ---------------------------------------------------------------- PWM (GPT1..5, triangle symetrique) */
void hal_pwm_set(int axis, float da, float db, float dc)
{
    const float d[3] = { da, db, dc };
    for (int i = 0; i < 3; i++) {
        const pwm_out_t *o = &s_pwm[axis][i];
        uint32_t top = o->ctrl->p_reg->GTPR;          /* en mode triangle le rapport cyclique va de 0 a GTPR */
        float v = PWM_ACTIVE_HIGH ? d[i] : 1.0f - d[i];
        if (v < 0.0f) v = 0.0f;
        if (v > 1.0f) v = 1.0f;
        R_GPT_DutyCycleSet(o->ctrl, (uint32_t)(v * (float)top + 0.5f), o->pin);
    }
}

void hal_driver_enable(bool on)
{
    R_IOPORT_PinWrite(&g_ioport_ctrl, PIN_EN, on ? BSP_IO_LEVEL_HIGH : BSP_IO_LEVEL_LOW);
}

/* ---------------------------------------------------------------- encodeurs AS5048A (SPI0, mode 1, 16 bits) */
static volatile bool        s_spi_done;
static volatile spi_event_t s_spi_evt;
void spi0_callback(spi_callback_args_t *p_args)
{
    s_spi_evt = p_args->event;
    s_spi_done = true;
}

static bool spi16(int axis, uint16_t tx, uint16_t *rx)
{
    static uint16_t txb, rxb;
    txb = tx; rxb = 0;
    s_spi_done = false;
    R_IOPORT_PinWrite(&g_ioport_ctrl, s_cs[axis], BSP_IO_LEVEL_LOW);
    fsp_err_t err = R_SPI_WriteRead(&g_spi0_ctrl, &txb, &rxb, 1, SPI_BIT_WIDTH_16_BITS);
    for (uint32_t t = 200000; FSP_SUCCESS == err && !s_spi_done && t; t--) { __NOP(); }
    R_IOPORT_PinWrite(&g_ioport_ctrl, s_cs[axis], BSP_IO_LEVEL_HIGH);
    *rx = rxb;
    return FSP_SUCCESS == err && s_spi_done && SPI_EVENT_TRANSFER_COMPLETE == s_spi_evt;
}

static bool even_parity(uint16_t v)
{
    v ^= (uint16_t)(v >> 8); v ^= (uint16_t)(v >> 4); v ^= (uint16_t)(v >> 2); v ^= (uint16_t)(v >> 1);
    return (v & 1u) == 0u;
}

/* Chaque trame envoie "lire l'angle" (0xFFFF) ; la reponse recue est celle de la trame precedente. */
bool hal_enc_read(int axis, uint16_t *raw14)
{
    uint16_t rx;
    if (!spi16(axis, 0xFFFFu, &rx)) return false;
    if (!even_parity(rx)) return false;
    if (rx & 0x4000u) {                    /* drapeau d'erreur : on l'efface en lisant le registre 0x0001 */
        uint16_t dummy;
        spi16(axis, 0x4001u, &dummy);
        return false;
    }
    *raw14 = rx & 0x3FFFu;
    return true;
}

/* ---------------------------------------------------------------- divers */
void hal_delay_ms(uint32_t ms)
{
    while (ms--) { R_BSP_SoftwareDelay(1, BSP_DELAY_UNITS_MILLISECONDS); hal_poll(); }
}

bool hal_estop_pressed(void)
{
    bsp_io_level_t lvl = BSP_IO_LEVEL_HIGH;
    R_IOPORT_PinRead(&g_ioport_ctrl, PIN_SW1, &lvl);
    return BSP_IO_LEVEL_LOW == lvl;
}

void hal_led(int n, bool on)
{
    R_IOPORT_PinWrite(&g_ioport_ctrl, n ? PIN_LED2 : PIN_LED1, on ? BSP_IO_LEVEL_HIGH : BSP_IO_LEVEL_LOW);
}

static void trap(fsp_err_t err)
{
    if (FSP_SUCCESS == err) return;
    for (;;) {                               /* erreur d'initialisation : les 2 LED clignotent */
        hal_led(0, true);  hal_led(1, true);  R_BSP_SoftwareDelay(100, BSP_DELAY_UNITS_MILLISECONDS);
        hal_led(0, false); hal_led(1, false); R_BSP_SoftwareDelay(100, BSP_DELAY_UNITS_MILLISECONDS);
    }
}

void hal_port_init(void)
{
    hal_driver_enable(false);
    for (int i = 0; i < N_AXES; i++) R_IOPORT_PinWrite(&g_ioport_ctrl, s_cs[i], BSP_IO_LEVEL_HIGH);

    trap(R_GPT_Open(&g_pwm1_ctrl, &g_pwm1_cfg));
    trap(R_GPT_Open(&g_pwm2_ctrl, &g_pwm2_cfg));
    trap(R_GPT_Open(&g_pwm3_ctrl, &g_pwm3_cfg));
    trap(R_GPT_Open(&g_pwm4_ctrl, &g_pwm4_cfg));
    trap(R_GPT_Open(&g_pwm5_ctrl, &g_pwm5_cfg));
    for (int i = 0; i < N_AXES; i++) hal_pwm_set(i, 0.0f, 0.0f, 0.0f);
    trap(R_GPT_Start(&g_pwm1_ctrl));
    trap(R_GPT_Start(&g_pwm2_ctrl));
    trap(R_GPT_Start(&g_pwm3_ctrl));
    trap(R_GPT_Start(&g_pwm4_ctrl));
    trap(R_GPT_Start(&g_pwm5_ctrl));

    trap(R_SPI_Open(&g_spi0_ctrl, &g_spi0_cfg));
    trap(R_SCI_UART_Open(&g_uart0_ctrl, &g_uart0_cfg));
    trap(R_AGT_Open(&g_ctrl_timer_ctrl, &g_ctrl_timer_cfg));
    trap(R_AGT_Start(&g_ctrl_timer_ctrl));
}
