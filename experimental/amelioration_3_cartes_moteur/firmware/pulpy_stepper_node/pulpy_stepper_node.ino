/* PULPY Stepper Node v0.1 - firmware EXPERIMENTAL, jamais execute sur une vraie carte.
   Arduino IDE + STM32duino, carte "Generic STM32G0", modele "G0B1CBTx". Bibliotheques : AccelStepper, TMCStepper.
   Perte de liaison CAN : l'axe freine et RESTE ALIMENTE (sinon le bras tomberait). */
#include <AccelStepper.h>
#include <TMCStepper.h>
#include "protocole.h"

const int P_STEP = PB0, P_DIR = PB1, P_EN = PB2, P_DIAG = PB12, P_ID0 = PB13, P_ID1 = PB14, P_LED = PC6, P_VIN = PA0;
const uint16_t COURANT_MA = 800;          // courant efficace par phase : a adapter a la plaque du moteur
const uint16_t VITESSE_MAX = 8000;        // micro-pas/s, bride quoi que demande le maitre
const uint32_t DELAI_LIAISON = 500;       // ms sans trame -> arret freine

HardwareSerial SerieTMC(PA3, PA2);        // RX, TX (TX via 1 k sur PDN_UART)
TMC2209Stepper tmc(&SerieTMC, 0.11f, 3);  // MS1 = MS2 = 3,3 V -> adresse 3
AccelStepper moteur(AccelStepper::DRIVER, P_STEP, P_DIR);
FDCAN_HandleTypeDef can1;
uint8_t id; bool actif = false, perdu = false, tmcOk = false; uint32_t derniere = 0;

extern "C" void SystemClock_Config(void) {        // quartz 8 MHz -> 64 MHz ; le CAN est cadence par le quartz
  RCC_OscInitTypeDef o = {}; RCC_ClkInitTypeDef c = {}; RCC_PeriphCLKInitTypeDef p = {};
  HAL_PWREx_ControlVoltageScaling(PWR_REGULATOR_VOLTAGE_SCALE1);
  o.OscillatorType = RCC_OSCILLATORTYPE_HSE; o.HSEState = RCC_HSE_ON; o.PLL.PLLState = RCC_PLL_ON; o.PLL.PLLSource = RCC_PLLSOURCE_HSE;
  o.PLL.PLLM = RCC_PLLM_DIV1; o.PLL.PLLN = 16; o.PLL.PLLP = RCC_PLLP_DIV2; o.PLL.PLLQ = RCC_PLLQ_DIV2; o.PLL.PLLR = RCC_PLLR_DIV2;
  if (HAL_RCC_OscConfig(&o) != HAL_OK) Error_Handler();
  c.ClockType = RCC_CLOCKTYPE_HCLK | RCC_CLOCKTYPE_SYSCLK | RCC_CLOCKTYPE_PCLK1; c.SYSCLKSource = RCC_SYSCLKSOURCE_PLLCLK;
  c.AHBCLKDivider = RCC_SYSCLK_DIV1; c.APB1CLKDivider = RCC_HCLK_DIV1;
  if (HAL_RCC_ClockConfig(&c, FLASH_LATENCY_2) != HAL_OK) Error_Handler();
  p.PeriphClockSelection = RCC_PERIPHCLK_FDCAN; p.FdcanClockSelection = RCC_FDCANCLKSOURCE_HSE;
  if (HAL_RCCEx_PeriphCLKConfig(&p) != HAL_OK) Error_Handler();
}

void canInit() {
  __HAL_RCC_FDCAN_CLK_ENABLE(); __HAL_RCC_GPIOA_CLK_ENABLE();
  GPIO_InitTypeDef g = {}; g.Pin = GPIO_PIN_11 | GPIO_PIN_12; g.Mode = GPIO_MODE_AF_PP; g.Pull = GPIO_NOPULL; g.Speed = GPIO_SPEED_FREQ_HIGH; g.Alternate = GPIO_AF3_FDCAN1;
  HAL_GPIO_Init(GPIOA, &g);
  can1.Instance = FDCAN1; auto& i = can1.Init;
  i.ClockDivider = FDCAN_CLOCK_DIV1; i.FrameFormat = FDCAN_FRAME_CLASSIC; i.Mode = FDCAN_MODE_NORMAL; i.AutoRetransmission = ENABLE;
  i.TransmitPause = DISABLE; i.ProtocolException = DISABLE;
  i.NominalPrescaler = 1; i.NominalSyncJumpWidth = 2; i.NominalTimeSeg1 = 13; i.NominalTimeSeg2 = 2;   // 8 MHz / 16 = 500 kbit/s
  i.DataPrescaler = 1; i.DataSyncJumpWidth = 1; i.DataTimeSeg1 = 1; i.DataTimeSeg2 = 1;
  i.StdFiltersNbr = 0; i.ExtFiltersNbr = 0; i.TxFifoQueueMode = FDCAN_TX_FIFO_OPERATION;
  if (HAL_FDCAN_Init(&can1) != HAL_OK) Error_Handler();
  HAL_FDCAN_ConfigGlobalFilter(&can1, FDCAN_ACCEPT_IN_RX_FIFO0, FDCAN_REJECT, FDCAN_REJECT_REMOTE, FDCAN_REJECT_REMOTE);
  if (HAL_FDCAN_Start(&can1) != HAL_OK) Error_Handler();
}
void canEnvoi(uint16_t ident, uint8_t* d) {
  FDCAN_TxHeaderTypeDef h = {}; h.Identifier = ident; h.IdType = FDCAN_STANDARD_ID; h.TxFrameType = FDCAN_DATA_FRAME; h.DataLength = FDCAN_DLC_BYTES_8;
  h.ErrorStateIndicator = FDCAN_ESI_ACTIVE; h.BitRateSwitch = FDCAN_BRS_OFF; h.FDFormat = FDCAN_CLASSIC_CAN; h.TxEventFifoControl = FDCAN_NO_TX_EVENTS;
  if (HAL_FDCAN_GetTxFifoFreeLevel(&can1)) HAL_FDCAN_AddMessageToTxFifoQ(&can1, &h, d);
}

// setCurrentPosition annule aussi la vitesse et la cible : aucun pas fantome apres une coupure
void activer(bool on) { if (on != actif) moteur.setCurrentPosition(moteur.currentPosition()); actif = on; digitalWrite(P_EN, on ? LOW : HIGH); }

void traiter(uint16_t ident, const uint8_t* d, uint8_t n) {
  if (ident == CAN_ARRET) { moteur.stop(); return; }
  if ((ident & 0xFF) != id) return;
  Cible c;
  switch (ident & 0x700) {
    case CAN_CIBLE:
      if (!actif || !lireCible(d, n, c)) return;
      moteur.setMaxSpeed(min(c.vmax, VITESSE_MAX)); moteur.setAcceleration(c.acc10 * 10.0f); moteur.moveTo(c.pos); break;
    case CAN_ACTIVE: if (n < 1) return; activer(d[0] == 1); break;
    case CAN_ZERO: { if (n < 4 || moteur.isRunning()) return; int32_t p; memcpy(&p, d, 4); moteur.setCurrentPosition(p); break; }
    default: return;
  }
  derniere = millis(); perdu = false;
}

void setup() {
  digitalWrite(P_EN, HIGH); pinMode(P_EN, OUTPUT);
  pinMode(P_ID0, INPUT_PULLUP); pinMode(P_ID1, INPUT_PULLUP); pinMode(P_DIAG, INPUT); pinMode(P_LED, OUTPUT); analogReadResolution(12);
  delay(5); id = (digitalRead(P_ID0) == LOW) | ((digitalRead(P_ID1) == LOW) << 1);   // cavalier soude = 1
  SerieTMC.begin(115200); tmc.begin(); tmc.toff(4); tmc.rms_current(COURANT_MA, 0.5f); tmc.microsteps(16); tmc.pdn_disable(true); tmc.mstep_reg_select(true); tmc.pwm_autoscale(true);
  tmcOk = tmc.test_connection() == 0;
  moteur.setMinPulseWidth(2); moteur.setMaxSpeed(1000); moteur.setAcceleration(2000);
  canInit();
}

void loop() {
  moteur.run();
  if (HAL_FDCAN_GetRxFifoFillLevel(&can1, FDCAN_RX_FIFO0)) {
    FDCAN_RxHeaderTypeDef h; uint8_t d[8] = {};
    if (HAL_FDCAN_GetRxMessage(&can1, FDCAN_RX_FIFO0, &h, d) == HAL_OK) traiter(h.Identifier, d, h.DataLength > 8 ? h.DataLength >> 16 : h.DataLength);
  }
  uint32_t t = millis();
  if (!perdu && t - derniere > DELAI_LIAISON) { perdu = true; moteur.stop(); }
  static uint32_t tEtat = 0;
  if (t - tEtat >= 50) {
    tEtat = t; uint32_t mv = analogRead(P_VIN) * 3300UL * 11 / 4095; uint8_t d[8];
    uint8_t f = (actif ? F_ACTIF : 0) | (moteur.isRunning() ? F_MOUVEMENT : 0) | (digitalRead(P_DIAG) ? F_DEFAUT_TMC : 0) | (perdu ? F_LIAISON_PERDUE : 0) | (mv < 9000 || mv > 14500 ? F_TENSION : 0) | (tmcOk ? 0 : F_TMC_MUET);
    ecrireEtat(d, moteur.currentPosition(), mv, f); canEnvoi(CAN_ETAT + id, d);
    digitalWrite(P_LED, perdu ? (t / 100) & 1 : HIGH);
  }
}
