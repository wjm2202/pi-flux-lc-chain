# Circuit Diagram, Pin-Level Edge List & PCB Layout Rules

Every site `X` in the 13-node lattice is a **floating differential pair `(XP, XN)`**. The synthetic gauge phase `e^{iπ} = -1` comes purely from copper geometry: straight links (`P→P`, `N→N`) implement `+J`, and **one crossed link per diamond (`P→N`, `N→P`)** implements `−J` across all frequencies.

## Differential Tank Cell (`TANK(X)`)

```text
                C_i (1 nF on H1–H3; 2×1 nF = 2 nF on H0, H4, RT0–RT3, RB0–RB3)
                ┌──────────────||──────────────┐
                │                              │
  XP ───────────┼─────[4.7 µH]──[Rs ≤ 0.6 Ω]───┼─────────── XN
       │                                            │
    [100 kΩ]                                     [100 kΩ]
       │                                            │
     V_BIAS                                       V_BIAS
  (Stage 1: GND | Stage 2: +2.5 V mid-rail)
```

## One π-Flux Diamond Unit Cell (Repeat for `k = 0, 1, 2, 3`)

```text
                      ┌───[JP_RTk / SW_RTk (Void Short)]───┐
                      │                                    │
                  [RTkP]                               [RTkN]
                 /   │  \                              /   │  \
          1nF(═)/  TANK  \1nF(═)                1nF(═)/  TANK  \1nF(═)
               /          \                          /          \
   H[k]P ─────┘            └───── H[k+1]P   H[k]N ──┘            └── H[k+1]N
          \                 /                  \                 /
    1nF(═) \               / 1nF(X)      1nF(═) \               / 1nF(X)
            \             /  ◄── CROSSOVER ──►   \             /
             └─[RBkP]──┬─┘   (RBkP ─||─ H[k+1]N)  └─[RBkN]──┬─┘
                       │     (RBkN ─||─ H[k+1]P)            │
                     TANK                                 TANK
```

## Full 4-Diamond Chain + RF Tap Topology

```text
           RT0(2n)         RT1(2n)*        RT2(2n)*        RT3(2n)*
         +J /   \ +J     +J /   \ +J     +J /   \ +J     +J /   \ +J
   H0(2n)──────────H1(1n)──────────H2(1n)──────────H3(1n)──────────H4(2n)
         +J \   / -J     +J \   / -J     +J \   / -J     +J \   / -J
           RB0(2n)         RB1(2n)         RB2(2n)         RB3(2n)
                     ▲               ▲               ▲
                 68pF/leg        68pF/leg        68pF/leg
                  1:1 Balun       1:1 Balun       (opt. tap)
                  PORT 1 (TX)     PORT 2 (RX)     PORT 3 / Scope

   * Short XP ↔ XN on RTk to carve a void (leaves hub C_tot untouched!).
   - Every edge labeled +J = two straight 1.0 nF caps (P↔P, N↔N).
   - Every edge labeled -J = two crossed  1.0 nF caps (P↔N, N↔P).
```

## Exact Pin-Level Edge List (`16` Edges, `32` Coupling Caps)

### Diamond 0 (`H0 ↔ H1`)
- Straight (`+J`): `H0P —(1 nF)— RT0P`, `H0N —(1 nF)— RT0N`
- Straight (`+J`): `RT0P —(1 nF)— H1P`, `RT0N —(1 nF)— H1N`
- Straight (`+J`): `H0P —(1 nF)— RB0P`, `H0N —(1 nF)— RB0N`
- **Crossed (`−J`):** `RB0P —(1 nF)— H1N`, `RB0N —(1 nF)— H1P`

### Diamond 1 (`H1 ↔ H2`)
- Straight (`+J`): `H1P —(1 nF)— RT1P`, `H1N —(1 nF)— RT1N`
- Straight (`+J`): `RT1P —(1 nF)— H2P`, `RT1N —(1 nF)— H2N`
- Straight (`+J`): `H1P —(1 nF)— RB1P`, `H1N —(1 nF)— RB1N`
- **Crossed (`−J`):** `RB1P —(1 nF)— H2N`, `RB1N —(1 nF)— H2P`

### Diamond 2 (`H2 ↔ H3`)
- Straight (`+J`): `H2P —(1 nF)— RT2P`, `H2N —(1 nF)— RT2N`
- Straight (`+J`): `RT2P —(1 nF)— H3P`, `RT2N —(1 nF)— H3N`
- Straight (`+J`): `H2P —(1 nF)— RB2P`, `H2N —(1 nF)— RB2N`
- **Crossed (`−J`):** `RB2P —(1 nF)— H3N`, `RB2N —(1 nF)— H3P`

### Diamond 3 (`H3 ↔ H4`)
- Straight (`+J`): `H3P —(1 nF)— RT3P`, `H3N —(1 nF)— RT3N`
- Straight (`+J`): `RT3P —(1 nF)— H4P`, `RT3N —(1 nF)— H4N`
- Straight (`+J`): `H3P —(1 nF)— RB3P`, `H3N —(1 nF)— RB3N`
- **Crossed (`−J`):** `RB3P —(1 nF)— H4N`, `RB3N —(1 nF)— H4P`

## PCB Layout Rules (2-Layer FR-4, `100 mm × 98 mm`)

1. **Differential pair symmetry:** Route `(XP, XN)` side-by-side with matched lengths; cross `RB[k] ↔ H[k+1]` via short symmetric bottom-layer via transitions directly at the diamond corner.
2. **Ground-plane clearance:** Keep continuous `GND` / `V_BIAS` pour strictly under MCU/divider/SMA edges — pull solid copper planes away from floating tank coils and pads to minimize parasitic shunt capacitance and common-mode mismatch.
3. **Inductor isolation:** Prefer closed-flux toroids or shielded RF inductors. With open coils, leave `≳ 15–20 mm` center-to-center spacing and rotate adjacent coil axes by `90°`.
4. **Stage 2 RF taps:** Place `68 pF` C0G taps symmetrically on `H1`, `H2`, and `H3` (`P` and `N` legs) close to the hub pads, feeding `1:1` baluns and `50 Ω` edge-launch SMAs.
5. **Mid-rail bias routing:** Distribute `+2.5 V` (`2 × 10 kΩ` divider buffered with `10 µF`) via thin traces to the cold ends of all `26 × 100 kΩ` bias resistors. Keep `SW_RT0–SW_RT3` traces short to minimize stray capacitance across `RT[k]P ↔ RT[k]N`.
