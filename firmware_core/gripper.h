/* Pince a biellettes + capteurs tactiles DFRobot SEN0705 (4x8) : partie portable, sans materiel.
 * Teste sur PC : test/test_pince.c */
#ifndef GRIPPER_H
#define GRIPPER_H
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>

/* ---------------------------------------------------------------- Modbus RTU (capteurs tactiles)
 * D'apres la librairie officielle DFRobot_TactileSensor : adresse 1, 115200 8N1, fonction 0x04
 * (registres d'entree), donnees a partir du registre 0x0007, 1 registre 16 bits par point, 32 points. */
#define TAC_FUNC_READ_INPUT 0x04
#define TAC_REG_DATA        0x0007
#define TAC_ROWS            4
#define TAC_COLS            8
#define TAC_N               (TAC_ROWS * TAC_COLS)
#define TAC_RSP_LEN         (5 + 2 * TAC_N)

uint16_t tac_crc16(const uint8_t *d, size_t n);                       /* octet faible emis en premier */
size_t   tac_build_read(uint8_t out[8], uint8_t addr, uint16_t reg, uint16_t count);
/* v[ligne][colonne], ligne 0 = derniere ligne transmise (meme ordre que la librairie DFRobot) */
bool     tac_parse_read(const uint8_t *in, size_t n, uint8_t addr, uint16_t v[TAC_ROWS][TAC_COLS]);

typedef struct {
    uint16_t raw[TAC_ROWS][TAC_COLS], base[TAC_ROWS][TAC_COLS];
    bool     ok;                 /* derniere lecture valide */
    uint32_t errors;
    /* scrutation non bloquante */
    uint8_t  buf[TAC_RSP_LEN + 8];
    size_t   n;
    uint32_t sent_ms;
    bool     waiting;
} tac_pad_t;

void     tac_tare(tac_pad_t *p);
uint32_t tac_force(const tac_pad_t *p, uint16_t noise);   /* somme des points au-dessus de la tare + bruit */

/* ---------------------------------------------------------------- cinematique (identique a cad/gripper.py)
 * s = descente du chariot sous les pivots A (mm) ; l'ecart entre patins croit avec s.
 * La tige M4 fait descendre le chariot de 0,7 mm par tour moteur. */
#define GRIP_SCREW_PITCH 0.7f
#define GRIP_GAP_MAX     60.0f
float grip_s_of_theta(float th);
float grip_gap_of_theta(float th);
float grip_theta_of_gap(float gap);
float grip_s_of_gap(float gap);
float grip_gap_of_s(float s);

/* ---------------------------------------------------------------- serrage a force
 * En SERRER, la consigne d'ouverture se referme a vitesse constante jusqu'a ce que les DEUX patins
 * voient au moins `seuil`, puis elle se fige (la vis M4 est irreversible). Un seul patin en contact :
 * on continue (l'objet se centre). En TENU, au-dela de 1,5 x seuil on rouvre un peu. */
typedef enum { GRIP_POSITION, GRIP_SERRER, GRIP_TENU, GRIP_ECHEC } grip_mode_t;
typedef struct {
    grip_mode_t mode;
    float target;                /* consigne d'ouverture (mm) */
    float gap_min, gap_max, speed;
    uint32_t seuil;
} grip_ctrl_t;

void        grip_init(grip_ctrl_t *g);
float       grip_clamp(const grip_ctrl_t *g, float v);
void        grip_set_opening(grip_ctrl_t *g, float mm);
void        grip_grasp(grip_ctrl_t *g, uint32_t seuil);
void        grip_update(grip_ctrl_t *g, float measured_gap, uint32_t f_a, uint32_t f_b, bool ok, float dt);
const char *grip_mode_name(const grip_ctrl_t *g);

#endif
