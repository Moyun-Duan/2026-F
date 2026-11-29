# 2026F three-board LTspice project

POWER supplies +12 V, +5 V and −12 V. The X board buffers the input and sends an X zero crossing to PA2. The Y board selects the direct signal or amplified DDS signal and sends a Y zero crossing to PA3. The simulation uses a P2 2×13 module symbol. The delivered NWDZ module uses a J2 2×8 header at the bottom of the board. Use the [current wiring table](../../digital/接口映射.md) for physical wiring.

## Run

```bash
cd hardware/three-board
"$LTSPICE" -b -ascii x_board.asc
"$LTSPICE" -b -ascii y_board.asc
"$LTSPICE" -b -ascii power_board.asc
"$LTSPICE" -b -ascii system_a2.asc
"$LTSPICE" -b -ascii system_a3.asc
"$LTSPICE" -b -ascii system_a4_025.asc
"$LTSPICE" -b -ascii system_a4_05.asc
"$LTSPICE" -b -ascii system_a4_075.asc
"$LTSPICE" -b -ascii system_a4_1.asc
"$LTSPICE" -b -ascii system_direct.asc
```

From the repository root, run `python ad9910-dpll/sim/python/plot_three_board_results.py` to regenerate plots and metrics under `hardware/three-board/results/`.

## Results (system, 0.5 V/div)

| case | result |
|---|---|
| A2 | 90.0000009 deg, radial 0.0002206 div |
| A3 | 0.0003430 deg, infinity 0.083494 div |
| A4 | Ypp 2.00013 / 3.99978 / 5.99991 / 8.00004 div; line dev <= 0.0001876 div |
| A1 direct | amplitude error 0.02084 div |
| POWER | +12 V 11.9950, +5 V 4.9446 (2 A), -12 V -11.9201 (0.1 A) |

The 0.2 div limit applies to real amplitude measurements. See the [simulation and wiring details](设计与仿真.md).

## Model boundaries

- AD9910 module: behavioural NCO with the real P2 2x13/J1 package.
- The firmware block in this snapshot generates an analytical phase using PHI_CHAIN and PHI_TRIM. The current [STM32 DPLL](../../digital/DPLL接入.md) uses a common 24 MHz TIM2 timebase and a DMA ring for actual Y captures. Measure phase, Vpp and loss recovery on the wired boards.
- The schematic shows J4 manual mode positions. For MCU control, remove the jumper and connect PA4/JP4-1 to J4-2 MODE and a shared ground. J4-1 remains +5 V.
- POWER: U1 average-switch model, U2 functional -12 V model; external L/C/D, feedback and loads are the real circuit. System sim uses ideal rails; power board is simulated separately.
- OPA192 is an applied part, not in the stock sheet. OPA2131/OPA4228 are stock alternatives but require retrimming PHI_TRIM.
