# Sheet-metal rocker v2: thin plates, boxed with webs (sit-and-bounce mock-up)

Same P / S / D hole centres and outline as rocker v7 and the 5 mm sheet rocker (../sheet-rocker). Origin = pivot hole P.
Plain M10 bolts, no bushes. Printed spacers make up widths (plates are 29.2 across the outside up top).

## Cut list, 3 mm mild steel (all on `sheet-rocker-v2-3mm-flat.dxf`)
- 2x plate (identical). Plasma 8 mm pilots (PILOT_8), drill to 10.5 (DRILL_10.5).
- 16x webs, numbered on the DXF. All 23.2 tall (= gap between the plates). Webs 2 and 5 are Z-shaped: they wrap the joggle.
- 2x doubler ring 25 OD, 10.5 hole. Weld to the INSIDE faces of the lower cheeks at D (slot becomes 17.2).
- 2x tube 20 OD x 10 ID, 23.2 long, drill to 10.5, at P and S (not on the sheet).

## Joggle
Two 45 deg bends, opposite ways, on the BEND lines. Offset 17.25 mm, inside radius ~3. Developed length is in the flat pattern.
Both plates bend the SAME way (jog towards you looking at the DXF).

## Webs
They box the whole edge except round the three eye ends (kept clear for the tubes, clevis, frame mount and dogbone swing).
Each web sits 1 mm in from the plate edges so the MIG fillet fills the groove flush and nothing stands proud.
`sheet-rocker-v2-3mm-drawing.png` (left) shows where every number goes.
Inner-curve webs 6-9 are short chords; you could roll one strip round instead.
Tack the Z webs (2, 5) in first, as they hold the joggled plates in line.

## Strength (hand calc, guessed full-bump loads: shock ~11 kN, dogbone ~20 kN, force taken square to the arm = worst case)
| section | v2 3 mm boxed | v1 5 mm plates (no edge webs) |
|---|---|---|
| lower arm at joggle | ~175 MPa | ~195 |
| lower arm past joggle | ~160 | ~185 |
| C root | ~180 | ~180 |
| top arm by the notch | ~135 | ~210 |
Joggle trying to straighten: ~50 MPa with the Z webs (the box carries it), versus the plates alone bending flat.
Sitting at sag is roughly 0.4 of these (~55-70 MPa). Mild steel yield ~275. Bearing at D with doublers ~170 MPa.
Mass ~1.15 kg.

Scripts: getoutline.py (rebuilds the outline from the v1 flat DXF), rocker3.py <T> (3D + webs), flat2.py <T> (DXF + drawing), view.py.
