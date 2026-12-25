# Vendor catalogues for main-panel design (phase 8)

Collected 2026-12-25 by web search, for the owner's decision on catalogue data (step 8/01).
No market-share figures were found; the list below is what Turkish sales pages and catalogue
hosts show, not a ranking. To confirm by the owner.

## Devices sold in Türkiye (MCCB / moulded-case circuit breakers)

| Vendor | Series seen | Where seen |
| --- | --- | --- |
| Schneider Electric | ComPacT NSX, GoPact (16-800 A) | se.com/tr product range, eshop.se.com/tr |
| ABB | SACE Tmax XT | new.abb.com/low-voltage/tr |
| Sigma Elektrik (Türkiye, domestic production) | 1-pole and 3-pole thermal-magnetic MCCB | galip.com.tr price lists 2023-2024, DirectIndustry catalogue |
| EMAS (Türkiye) | Kompakt şalterler (MCCB) | DirectIndustry catalogue |
| Siemens, Legrand, Eaton | 3VA, DPX3, NZM (not confirmed in this search) | to check |

Sources: https://www.se.com/tr/tr/product-range/119264530-gopact-mccb ,
https://eshop.se.com/tr/tum-urunler/alcak-gerilim-enerji-dagitimi/acik-ve-kompakt-tip-salterler/kompakt-tip-salterler.html ,
https://new.abb.com/low-voltage/tr/launches/xt ,
https://galip.com.tr/wp-content/uploads/2023/02/2024-1-Fiyat-Listesi_REV1.pdf ,
https://pdf.directindustry.com/pdf/sigma-elektrik/order-catalogue-low-voltage-products/63375-1006811.html ,
https://pdf.directindustry.com/pdf/emas/moulded-case-circuit-breakers-mccb-s/38087-128003.html

## Licence position

- No catalogue found grants redistribution of its technical data (dimensions, losses). The
  terms of these sites were not confirmed in the search. Default (CLAUDE.md, data/README.md):
  catalogue values are not committed to this public repository.
- What is committed: the schema (`devices.yaml`, D-065) and invented rows in `illustrative/`.
- How the owner uses real data now: a private pack folder outside the repo, e.g.
  `~/ampergate-packs/vendor-x/` with `pack.yaml` (source = catalogue name, year, pages;
  license = the vendor's terms; verified false until checked) and `devices.yaml`, then
  `export AMPERGATE_DATA_PATH=~/ampergate-packs` and `project.data_pack: vendor-x`.
- To ship real data later: written permission from the vendor, recorded in pack.yaml `license`.

## To confirm by the owner
1. Which vendors to support first (suggestion: Schneider ComPacT NSX, ABB Tmax XT, Sigma).
2. Whether to ask vendors for redistribution permission, or keep catalogue packs private.
