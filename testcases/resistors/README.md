# Resistors: simulated thermal resistance against the PDK

The polysilicon resistors rhigh, rppd and rsil lie on the field oxide, not in the silicon. Their heat has to pass
0.4 µm of oxide before it reaches the substrate, so their thermal resistance depends on the oxide's conductivity
and on the metal wired to their terminals. The two test cases here compare the simulation with the PDK's thermal
model of the resistors and settle how the stackup describes the field oxide.

## The answers at a glance

| Question | Answer |
| --- | --- |
| Do simulation and PDK agree? | 🟡 Not for all sizes. With the oxide values under test the simulation is 0.4 to 0.9 times the PDK value for 0.5 × 0.5 and 1 × 1 µm, and 1.2 to 1.5 times for 1 × 4 and 4 × 4 µm. The two scale differently with size. |
| What do the oxide values under test change (1.4 W/(m K) in the field oxide, 1.1 above)? | They lower the simulated Rth by 7 % to 21 %. |
| Does the wiring matter? | 🔴 Yes: Metal1 strips on the terminals take 11 % to 32 % off Rth. For small resistors Rth is not a property of the resistor alone. |
| Is field oxide only under the resistors enough in the stackup? | 🟢 Yes: the same Rth within 0.5 %. |
| Which mesh does a resistor need in a chip model? | An eighth of its width at its body: then Rth is 2 % to 6 % low. At 2 µm it is 19 % to 46 % low. |

No measurement decides between simulation and PDK here: IHP's measured values and the test structures are not
available to us. The oxide values are literature values, none measured on IHP oxide. The 1.4 W/(m K) of the field
oxide is one data point under investigation, not a final value for the stackup.

## The two test cases

### 1. [`Rth_vs_PDK`](Rth_vs_PDK/README.md): three resistor types, four sizes, with and without wiring

<img src="Rth_vs_PDK/img/rth_vs_pdk.png" width="900" alt="Simulated Rth of the resistors over the PDK value, for each size, wiring variant and oxide value">

- **Question:** how do rhigh, rppd and rsil compare with the PDK's thermal model, alone and with wiring, and what
  does a field oxide of 1.4 W/(m K) change?
- **Models:** 0.5 × 0.5, 1 × 1, 1 × 4 and 4 × 4 µm; alone, with Metal1 strips on the terminals, and with the
  terminals held at the backside temperature; the stackup's default oxide values and the ones under test. 216 models.
- **Answer:** the rows of the table above. With ideally cooled terminals the larger resistors come down to 1.17
  times the PDK value, so wiring alone doesn't close the gap.

### 2. [`Rth_vs_PDK_localFOX`](Rth_vs_PDK_localFOX/README.md): field oxide only where a resistor is

<img src="Rth_vs_PDK_localFOX/img/localfox_vs_fox.png" width="700" alt="Rth with field oxide only under the resistors against field oxide everywhere">

- **Question:** the first test case put the field oxide under the whole model. That makes EM models of the same
  stackup bigger and slower. Is field oxide only under the resistors, 2 µm beyond them, enough?
- **Answer:** yes, the same resistor Rth within 0.5 % for every size, type and wiring. A layout without resistors
  then has no field oxide at all.

## Where the results are used

- The mesh rule (an eighth of the resistor's width) is what the tools set at a heated resistor in a chip model;
  [`../chips/radar24_lo_core`](../chips/radar24_lo_core/README.md) checks it on a block with 67 resistors.
- The stackup with these oxide values is [`../sio2_thermalcond/SG13G2_FEM_200um.xml`](../sio2_thermalcond/SG13G2_FEM_200um.xml);
  the background on the oxide's conductivity is in
  [`fundamentals`](../../fundamentals/material_properties/SiO2_thermal_conductivity.md).
- Not checked: what the modified stackup does to the transistor results of the other test cases.
