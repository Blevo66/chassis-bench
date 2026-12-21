# Sheet-metal rocker v3: 3 mm plates, 3 rolled edge strips, tab and slot (sit-and-bounce mock-up)

Same P / S / D holes and outline as rocker v7. Origin = pivot hole P. Plain M10 bolts, printed spacers for widths (29.2 outside up top).

## Cut list, 3 mm mild steel (`sheet-rocker-v3-3mm-flat.dxf`)
- 2x plate (identical) with slots 12.3 x 3.3. Plasma 8 mm pilots, drill 10.5. File slots to fit.
- Strip A, 92 long: outer edge, Z step wraps the joggle. 2 tabs per side.
- Strip B, 195 long: inner edge, Z step wraps the joggle, then hand roll round the C and along the top arm. 6 tabs per side.
- Strip C, 153 long: top edge, gentle roll. 5 tabs per side.
- 2x doubler ring 25 OD, inside faces of the lower cheeks at D (slot 17.2).
- 2x tube 20 OD x 10 ID, 23.2 long, drill 10.5, at P and S (not on the sheet).
Strips are 23.2 between the plates, tabs stick through 3 mm (flush with the outside). Strips sit 3 mm in from the plate edge, so you can fillet along that ledge.
No tabs in the joggle (slanted plate): weld the Z steps there.

## Joggle
Two 45 deg bends opposite ways on BEND lines, offset 17.25, inside radius ~3. Both plates bend the same way.

## Strength (hand calc on guessed full-bump loads, shock ~11 kN, dogbone ~20 kN, force square to the arm = worst case)
lower arm at joggle ~185 MPa, past joggle ~170, C root ~185, top arm by notch ~165; joggle straightening ~50. Sitting at sag ~0.4 of that (~65-75). Mild steel yield ~275. ~1.17 kg.
