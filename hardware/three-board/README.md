# 2026F three-board LTspice project

Boards: POWER (12 V in -> +12 V / +5 V 2 A / -12 V), X (input buffer + zero-cross -> A2), Y (AD9910 module + x4 + ADG409 + buffer + zero-cross -> A3). The STM32 Guide board and the AD9910 normal-version module are off-board.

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

Metrics: `python ad9910-dpll/sim/python/plot_three_board_results.py`.

## Results (system, 0.5 V/div)

| case | result |
|---|---|
| A2 | 90.0000009 deg, radial 0.0002206 div |
| A3 | 0.0003430 deg, infinity 0.083494 div |
| A4 | Ypp 2.00013 / 3.99978 / 5.99991 / 8.00004 div; line dev <= 0.0001876 div |
| A1 direct | amplitude error 0.02084 div |
| POWER | +12 V 11.9950, +5 V 4.9446 (2 A), -12 V -11.9201 (0.1 A) |

Limit: 0.2 div. Details: [设计与仿真.md](设计与仿真.md).

## Model boundaries

- AD9910 module: behavioural NCO with the real P2 2x13/J1 package.
- Firmware DPLL: analytical phase + PHI_CHAIN + PHI_TRIM; A2/A3 comparator outputs are drawn and wired, but the actual capture loop is a hardware check.
- POWER: U1 average-switch model, U2 functional -12 V model; external L/C/D, feedback and loads are the real circuit. System sim uses ideal rails; power board is simulated separately.
- OPA192 is an applied part, not in the stock sheet. OPA2131/OPA4228 are stock alternatives but require retrimming PHI_TRIM.
