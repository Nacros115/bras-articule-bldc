/* Configuration du bras - a adapter a votre materiel. Toutes les unites sont SI sauf mention.
 *
 * WITH_WRIST = 0 : bras 3 axes (base, epaule, coude) -> c'est ce que la FPB-RA6T3 peut piloter
 *                  (ses 6 timers GPT n'ont que 9 sorties PWM utilisables).
 * WITH_WRIST = 1 : + poignet (J4 tangage, J5 rotation) + pince, 6 moteurs BLDC = 18 sorties PWM,
 *                  6 CS AS5048A et 2 UART pour les capteurs tactiles : pour une carte plus grosse.
 *                  Teste en simulation (test/ : make sim6). */
#ifndef ARM_CONFIG_H
#define ARM_CONFIG_H

#ifndef WITH_WRIST
#define WITH_WRIST          0
#endif

#define DEG_U               0.017453292519943f   /* unite "degre" des tableaux ci-dessous */
#define MM_U                1.0f                 /* unite "mm" (pince : course du chariot) */

#if WITH_WRIST
#define N_AXES              6          /* 0 base, 1 epaule, 2 coude, 3 tangage poignet, 4 rotation, 5 pince */
#define AXIS_GRIP           5
#else
#define N_AXES              3          /* 0 = base (lacet), 1 = epaule, 2 = coude */
#endif

/* --- boucle de commande --- */
#define CTRL_HZ             2000.0f    /* doit correspondre a la periode du timer AGT (g_ctrl_timer) */

/* --- moteurs / puissance --- */
#define VBUS                12.0f      /* tension d'alimentation des drivers */
/* Tensions par axe. J1/J2 = FlyCat 5010 750 KV (moteur de drone, resistance de phase ~0,1-0,3 ohm) : en
 * commande en tension SANS mesure de courant, I ~ U/R -> 1 V peut deja faire 5 A. Commencer bas, mesurer R
 * entre 2 fils au multimetre (R_phase = R/2), puis monter U_LIMIT sans depasser I_max_driver x R_phase
 * (commande 'ulim n volts' de la console). Les 2206 / 2804 (gimbal, ~10 ohm) gardent leurs valeurs. */

#if !WITH_WRIST
#define POLE_PAIRS          { 7, 7, 7 }             /* 5010 / 5010 / 2206 : 12N14P -> 7 paires */
#define U_LIMIT             { 1.0f, 1.0f, 6.5f }    /* tension max appliquee (V) : limite le courant = U/R */
#define U_ALIGN_AX          { 0.5f, 0.5f, 4.0f }    /* tension d'alignement pendant la calibration */
#define KP_VEL_AX           { 0.02f, 0.02f, 0.20f } /* V/(rad/s) : 5010 ~10x plus de couple par volt */
#define KI_VEL_AX           { 1.0f, 1.0f, 10.0f }   /* V/rad */
#define GEAR_RATIO          { 5.0f, 25.0f, 25.0f }  /* voir cad/out/geometrie.json */
#define JOINT_DIR           { 1.0f, 1.0f, -1.0f }   /* sens articulation / sens moteur (+1 / -1) */
#define JOINT_UNIT          { DEG_U, DEG_U, DEG_U }
#define JOINT_VMAX          { 90.0f, 45.0f, 45.0f }        /* unite/s  */
#define JOINT_AMAX          { 360.0f, 180.0f, 180.0f }     /* unite/s2 */
#define JOINT_MIN           { -170.0f, -110.0f, -135.0f }
#define JOINT_MAX           {  170.0f,  110.0f,  135.0f }
#define FOLLOW_ERR_MAX      { 12.0f, 12.0f, 12.0f }        /* ecart consigne/mesure declenchant le defaut */
#else
/* 2804 du kit « 2804 Outer Rotor BLDC Motor Kit » : 12N14P a verifier (si 'cal' echoue, essayer 11) */
#define POLE_PAIRS          { 7, 7, 7, 7, 7, 7 }
#define U_LIMIT             { 1.0f, 1.0f, 6.5f, 5.0f, 4.0f, 4.0f }
#define U_ALIGN_AX          { 0.5f, 0.5f, 4.0f, 4.0f, 4.0f, 4.0f }
#define KP_VEL_AX           { 0.02f, 0.02f, 0.20f, 0.20f, 0.20f, 0.20f }
#define KI_VEL_AX           { 1.0f, 1.0f, 10.0f, 10.0f, 10.0f, 10.0f }
/* pince : "rapport" = radians moteur par mm de chariot (tige M4, pas 0,7 mm) */
#define GEAR_GRIP           (6.283185307f / 0.7f)
#define GEAR_RATIO          { 5.0f, 25.0f, 25.0f, 25.0f, 5.0f, GEAR_GRIP }
#define JOINT_DIR           { 1.0f, 1.0f, -1.0f, 1.0f, 1.0f, 1.0f }   /* pince : -1 si 'g 30' referme */
#define JOINT_UNIT          { DEG_U, DEG_U, DEG_U, DEG_U, DEG_U, MM_U }
#define JOINT_VMAX          { 90.0f, 45.0f, 45.0f, 60.0f, 90.0f, 1.5f }
#define JOINT_AMAX          { 360.0f, 180.0f, 180.0f, 240.0f, 360.0f, 20.0f }
/* tangage : collision au-dela de +-105 deg (CAO) ; rotation : les cables limitent a un tour ;
 * pince : course du chariot (s = 9,4 mm patins en contact, 18,3 mm a 60 mm d'ouverture) */
#define JOINT_MIN           { -170.0f, -110.0f, -135.0f, -100.0f, -170.0f, 9.3f }
#define JOINT_MAX           {  170.0f,  110.0f,  135.0f,  100.0f,  170.0f, 18.4f }
#define FOLLOW_ERR_MAX      { 12.0f, 12.0f, 12.0f, 12.0f, 12.0f, 3.0f }
#define GRIP_HOME_U         1.5f       /* tension pendant la prise d'origine de la pince (fermeture douce) */
#define TAC_NOISE           30         /* bruit des capteurs tactiles (unites brutes) */
#endif

/* --- asservissement (unites cote moteur : rad, rad/s, V) --- */
#define KP_POS              20.0f      /* 1/s   : erreur de position -> consigne de vitesse */
#define VEL_LPF_TAU         0.010f     /* s */

/* --- securite --- */
#define ENC_ERR_MAX         50         /* trames encodeur invalides consecutives avant defaut */

/* --- geometrie (mm), pose zero = bras tendu a la verticale --- */
#define ARM_H               147.8f     /* hauteur de l axe d epaule (21/12 : NEMA 17 + entretoise 1 mm) */
#define ARM_L1              100.0f     /* epaule -> coude */
#define ARM_L2              100.0f     /* coude -> point outil (centre du poignet) */
#define ARM_D               (-3.0f)    /* deport lateral du plan de l'avant-bras */

#endif
