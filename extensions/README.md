# Extensions for `pi-flux-lc-chain`

Self-contained hardware, simulation, and application extensions built on top of the frozen v0.1 4-diamond differential π-flux LC chain (`README.md` at repository root). Nothing in this folder modifies the v0.1 core schematics, KiCad project, or Gerbers.

| Extension | Core Mechanism | Hardware & Scaling Paths | Status |
| :--- | :--- | :--- | :---: |
| [`crlh-steerable-feed/`](./crlh-steerable-feed/) | Push-pull rim balance (`ΔC* = Cc / √2`) closes the `0°` broadside stopband and turns the flat-band cage into a phase-shifter-free CRLH radar feed with switchless mute | Zero-respin `1.533 MHz` v0.1 E12 bench mod **+** `60.5 GHz` 8-element drone SIW radar **+** `79.0 GHz` 8-element automotive/corridor radar | Simulation-verified (`v0.1 ext`) |
