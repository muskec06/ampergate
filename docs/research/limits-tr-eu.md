# Limits for the Turkish profile: research notes (draft, unverified)

Gathered by the agent under D-043. Nothing here is verified; each item says which text was read.
The profile built from it is `rules/tr-interior/` (status draft, 0 of 10 rules verified).

## Sources read

| Id | Document | How it was read |
| --- | --- | --- |
| S1 | Elektrik İç Tesisleri Yönetmeliği, RG 04.11.1984/18565, amendments up to RG 16.06.2004/25494 | Full text, EMO-hosted copy: https://eski.emo.org.tr/ekler/cc5a85842d8d326_ek.pdf. Official consolidated text (mevzuat.gov.tr) not reachable from the build machine; later amendments not checked. |
| S2 | Elektrik İç Tesisleri Proje Hazırlama Yönetmeliği, RG 03.12.2003/25305 | Full text, enerji.gov.tr .docx. Lists voltage-drop calculations as required project content; sets no values. |
| S3 | IEC 60364-5-52:2009 Annex G (informative), Table G.52.1 | Secondary: Schneider Electric Electrical Installation Guide, page "Maximum voltage drop limit", Fig. G27. |
| S4 | IEC 60364-4-43, clause 433.1 | Secondary only (forum quotations of the clause); the 2023 edition renumbered clauses. |
| S5 | EMO papers on voltage drop and demand factors (A. F. Aydın; T. İriz) | Secondary; used only to find articles in S1. |

## Values

| Check | Turkey (S1) | Europe / IEC | In profile |
| --- | --- | --- | --- |
| Voltage drop, lighting and socket | 1.5 % from the building connection box to the consumer (Md. 57 a.3-i) | 3 % lighting from public LV supply; 6 % from private supply (S3, informative) | 1.5 % cumulative |
| Voltage drop, motor | 3 % (Md. 57 a.3-i) | 5 % other uses; 8 % private supply (S3) | 3 % cumulative |
| Voltage drop, transformer to building box | 5 % (Md. 57 a.3-ii) | — | not modelled |
| Voltage drop, other final circuits | not named | 5 % "other uses" (S3) | 1.5 % (interpretation) |
| Min. Cu cross-section, riser (kolon) | 4 mm2 (Md. 52 d-viii) | — | 4 mm2 |
| Min. Cu, service line (yapı bağlantı hattı) | 6 mm2 Cu, 10 mm2 Al (Md. 52 d-vii) | — | not modelled |
| Min. Cu, lighting | 1.5 mm2 outlet (sorti), 2.5 mm2 circuit (linye) (Md. 52 d-ix) | — | 2.5 mm2 (linye) |
| Min. Cu, socket | 2.5 mm2 (Md. 52 d-x) | — | 2.5 mm2 |
| Min. Cu, fixed and protected wiring | 1.5 mm2 (Md. 57 a.1, Çizelge-8 no 1) | — | 1.5 mm2 (fixed load, motor) |
| Breaker vs cable | I_n not above the cable's permitted continuous current (Md. 57 b.1-iii.3); breaker from conductor size by Çizelge-13 | I_B <= I_n <= I_z and I_2 <= 1.45 I_z (S4) | I_B <= I_n <= I_z |
| Phase imbalance | no numeric limit found | — | none (check not run) |

## Demand factors (Md. 57 a.2, changed RG 30.11.1995/22479), not yet in the calculation

- One flat: 60 % of installed power up to 8 kW, 40 % of the rest; no dwelling below 3 kW demand (RG 25.10.1996/22798).
- Building by number of flats (%): 3-5: 45, 5-10: 43, 11-15: 41, 16-20: 39, 21-25: 36, 26-30: 34, 31-35: 31, 36-40: 29, 41-45: 28, 46-50: 26, 51-55: 25, 56-61: 24, 62+: 23. (The 3-5 / 5-10 overlap is as printed.)
- Other buildings: mechanical (larger of winter/summer) 100 %, kitchen 70 %; lighting: hospitals first 50 kVA 40 % then 20 %, hotels first 20 kVA 50 %, 20-100 kVA 40 %, rest 30 %, depots first 12.5 kVA 100 % then 50 %, other 100 %; sockets first 10 kVA 100 % then 50 %; lifts: office/hotel 100 %, school/hospital 85 %, apartment and other 55 %.

Implemented in step 02b as `rules/tr-interior/demand.yaml` (TR-DEM-FLAT, TR-DEM-BUILDING; panels
select them with `demand_method`). Interpretations flagged there: 3 kW minimum always applied;
bands 3-5 / 6-10; building factor on the flats' installed power only, other loads added with their
own demand; no band for 1-2 flats. Other building types (hospital, hotel, ...) not yet entered.

## Formula difference

S1 gives u = 2·L·I·cos φ / (κ·S) (single phase) and u = 1.73·L·I·cos φ / (κ·S) (three phase),
percent of the operating voltage (line-to-line for three phase), κ = 50 m/(Ω·mm2) for copper,
no reactance. ampergate uses R and X per km from the data pack (IEC 60364-5-52 Annex G form, D-035).
Both give the same percentage for resistive drop when R = 1000/(κ·S); results differ by the
reactance term and by κ = 50 against the pack's resistance.

## To confirm by the owner

1. Official consolidated text: are the articles above unchanged after 2004?
2. Reference point: may the root panel stand for the building connection box, or should the service line be modelled?
3. Final circuits other than lighting/socket/motor: 1.5 % or 3 %?
4. Lighting circuit minimum: 2.5 mm2 for the linye, as read?
5. Phase imbalance: limit and source, or no check.
6. Voltage-drop formula for the TR profile: regulation form (κ = 50, no X) or the pack R/X form?
7. Demand factors: the interpretations listed under "Demand factors" (minimum, band overlap, common loads, 1-2 flats).
8. Coordination: also check I_2 <= 1.45 I_z, and Çizelge-13?

## Documents the owner can provide

- Official consolidated text of the regulation: https://www.mevzuat.gov.tr (search "Elektrik İç Tesisleri Yönetmeliği"), PDF export.
- TS HD 60364-5-52 and TS HD 60364-4-43 (TSE, paid): only the articles named above are needed; values are cited, tables are not committed.
- Cable manufacturer catalogue with ampacities and permission to use the values (data pack).

## Reactive energy limits (phase 3 step 02)

- Source read: Kaypmaz & Engin, EMO paper (eski.emo.org.tr/ekler/51c98a554a14c26_ek.pdf), citing the
  Elektrik Piyasası Müşteri Hizmetleri Yönetmeliği: installed power under 50 kVA: inductive reactive
  energy above 33 % or capacitive above 20 % of active energy is billed; 50 kVA and above: 20 % / 15 %.
  The same paper gives Q_C = P (tan φ1 - tan φ2), eq. (1.1).
- That regulation was replaced (Tüketici Hizmetleri Yönetmeliği 2014, then RG 30.05.2018/30436, amended
  RG 14.01.2025/32782). To confirm: the current article and values; whether the 50 kVA class uses
  installed or contracted power; checking an energy ratio as a power ratio at design demand.
- In rules/tr-interior/limits.yaml as TR-REACT-SMALL / TR-REACT-LARGE (inductive only), unverified.

## Earth resistance (phase 3 step 04)

- Formulas: Elektrik Tesislerinde Topraklamalar Yönetmeliği (RG 21.08.2001/24500), Ek-K, read from
  web.itu.edu.tr/ozverenf/documents/yonetmelik.pdf: strip ρ/(πL)·ln(2L/d), ring ρ/(π²D)·ln(2πD/d),
  deep rod ρ/(2πL)·ln(4L/d), mesh ρ/(2D). Chart values d = 0.015 m (strip/ring), 0.02 m (rod).
- Interpretations to confirm: foundation electrode computed with the mesh formula over its area
  (Ek-K: "can be treated as an electrode buried in soil"); Ek-K defines d for a strip as half the
  strip thickness (as printed; possibly width); plate has no formula; no combination method for
  several electrodes (bounds reported instead).
- Limit: none found for a consumer installation in TN systems. TT: RA × Ia ≤ 50 V (Md. 8) needs the
  protective device's Ia (not in the spec yet). Md. 10 c6.1.5's 2 Ω concerns overhead-line networks
  (operator's responsibility). tr-interior has no earth-resistance rule; AG-EARTH-001 is skipped
  until the owner names a limit (e.g. a distribution company requirement).
