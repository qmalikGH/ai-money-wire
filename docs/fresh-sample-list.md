# Fresh sample: the list for Q

40 filings of 2026-12-01 to 2026-12-04, in a mixed order (spec 007). A program writes this file: `python -m fresh_sample.draw`.

How to label:

1. Read the rule first: [`ai-deal-rule.md`](ai-deal-rule.md).
2. For each filing, open the documents linked here and nothing else. They are what the model read: the main document and the exhibits 99, which are mostly press releases.
3. Decide: "yes", "borderline" or "no".
4. Write the labels to Claude in the chat, in blocks of ten, for example "1 no, 2 borderline, 3 no".

Until the last label is stored, do not open the page, the answers file or the sample file. They show what the model answered.

| No. | Company | Filed | Form | Documents |
|---|---|---|---|---|
| 1 | Life360, Inc. | 2026-12-04 | 8-K | [main document](https://www.sec.gov/Archives/edgar/data/1581760/000158176026000200/lifx-20261130.htm) |
| 2 | Apimeds Pharmaceuticals US, Inc. | 2026-12-01 | 8-K | [main document](https://www.sec.gov/Archives/edgar/data/1894525/000121390026125548/ea0314131-8k_apimeds.htm) · [exhibit 99.1](https://www.sec.gov/Archives/edgar/data/1894525/000121390026125548/ea031413101ex99-1.htm) |
| 3 | SPACE EXPLORATION TECHNOLOGIES CORP | 2026-12-04 | 8-K | [main document](https://www.sec.gov/Archives/edgar/data/1181412/000162828026077444/spcx-20261201.htm) |
| 4 | SAIA INC | 2026-12-04 | 8-K | [main document](https://www.sec.gov/Archives/edgar/data/1177702/000119312526487715/saia-20261204.htm) · [exhibit 99.1](https://www.sec.gov/Archives/edgar/data/1177702/000119312526487715/saia-ex99_1.htm) |
| 5 | MongoDB, Inc. | 2026-12-01 | 8-K | [main document](https://www.sec.gov/Archives/edgar/data/1441816/000162828026076462/mdb-20261201.htm) · [exhibit 99.1](https://www.sec.gov/Archives/edgar/data/1441816/000162828026076462/mdb-103126xex991xrelease.htm) · [exhibit 99.2](https://www.sec.gov/Archives/edgar/data/1441816/000162828026076462/q3managementcommentary-leg.htm) |
| 6 | Nexscient, Inc. | 2026-12-02 | 8-K | [main document](https://www.sec.gov/Archives/edgar/data/1976663/000147793226007366/nexscient_8k.htm) · [exhibit 99.1](https://www.sec.gov/Archives/edgar/data/1976663/000147793226007366/nexscient_ex991.htm) |
| 7 | Cycurion, Inc. | 2026-12-01 | 8-K | [main document](https://www.sec.gov/Archives/edgar/data/1868419/000162828026076360/cycu-20261201.htm) · [exhibit 99.1](https://www.sec.gov/Archives/edgar/data/1868419/000162828026076360/exhibit991dec12026pressrel.htm) |
| 8 | Tempus AI, Inc. | 2026-12-01 | 8-K | [main document](https://www.sec.gov/Archives/edgar/data/1717115/000119312526483808/d165481d8k.htm) · [exhibit 99.1](https://www.sec.gov/Archives/edgar/data/1717115/000119312526483808/d165481dex991.htm) |
| 9 | CLARIVATE PLC | 2026-12-03 | 8-K | [main document](https://www.sec.gov/Archives/edgar/data/1764046/000176404626000130/clvt-20261203.htm) · [exhibit 99.1](https://www.sec.gov/Archives/edgar/data/1764046/000176404626000130/ex991clvtoverviewdec2026.htm) |
| 10 | Soluna Holdings, Inc | 2026-12-03 | 8-K | [main document](https://www.sec.gov/Archives/edgar/data/64463/000149315226055152/form8-k.htm) · [exhibit 99.1](https://www.sec.gov/Archives/edgar/data/64463/000149315226055152/ex99-1.htm) |
| 11 | System1, Inc. | 2026-12-02 | 8-K | [main document](https://www.sec.gov/Archives/edgar/data/1805833/000180583326000066/sst-20261201.htm) · [exhibit 99.1](https://www.sec.gov/Archives/edgar/data/1805833/000180583326000066/ex991pressrelease-nysedeli.htm) |
| 12 | Sprinklr, Inc. | 2026-12-02 | 8-K | [main document](https://www.sec.gov/Archives/edgar/data/1569345/000156934526000046/cxm-20261201.htm) · [exhibit 99.1](https://www.sec.gov/Archives/edgar/data/1569345/000156934526000046/live10qearningsrelease.htm) |
| 13 | AEye, Inc. | 2026-12-02 | 8-K | [main document](https://www.sec.gov/Archives/edgar/data/1818644/000121390026125700/ea0314036-8k_aeyeinc.htm) · [exhibit 99.1](https://www.sec.gov/Archives/edgar/data/1818644/000121390026125700/ea031403601ex99-1.htm) |
| 14 | Next Technology Holding Inc. | 2026-12-01 | 8-K | [main document](https://www.sec.gov/Archives/edgar/data/1784970/000121390026125441/ea0314157-8k_nexttech.htm) |
| 15 | Archer Aviation Inc. | 2026-12-02 | 8-K | [main document](https://www.sec.gov/Archives/edgar/data/1824502/000110465926133615/tm2630902d1_8k.htm) · [exhibit 99.1](https://www.sec.gov/Archives/edgar/data/1824502/000110465926133615/tm2630902d1_ex99-1.htm) |
| 16 | Nano Nuclear Energy Inc. | 2026-12-01 | 8-K | [main document](https://www.sec.gov/Archives/edgar/data/1923891/000149315226054842/form8-k.htm) · [exhibit 99.1](https://www.sec.gov/Archives/edgar/data/1923891/000149315226054842/ex99-1.htm) |
| 17 | Stratum Holdings Corp. | 2026-12-01 | 8-K | [main document](https://www.sec.gov/Archives/edgar/data/1879403/000121390026125205/ea0314020-8k_stratum.htm) · [exhibit 99.1](https://www.sec.gov/Archives/edgar/data/1879403/000121390026125205/ea031402001ex99-1.htm) |
| 18 | ASP Isotopes Inc. | 2026-12-04 | 8-K | [main document](https://www.sec.gov/Archives/edgar/data/1921865/000119312526487749/aspi-20261204.htm) · [exhibit 99.1](https://www.sec.gov/Archives/edgar/data/1921865/000119312526487749/aspi-ex99_1.htm) |
| 19 | nCino, Inc. | 2026-12-01 | 8-K | [main document](https://www.sec.gov/Archives/edgar/data/1902733/000190273326000126/ncno-20261201.htm) · [exhibit 99.1](https://www.sec.gov/Archives/edgar/data/1902733/000190273326000126/thirdquarterfy27earningspr.htm) |
| 20 | WEC ENERGY GROUP, INC. | 2026-12-04 | 8-K | [main document](https://www.sec.gov/Archives/edgar/data/783325/000078332526000117/wec-20261204.htm) · [exhibit 99.1](https://www.sec.gov/Archives/edgar/data/783325/000078332526000117/a122026decemberupdatedfi.htm) |
| 21 | ROCKWELL AUTOMATION, INC | 2026-12-01 | 8-K | [main document](https://www.sec.gov/Archives/edgar/data/1024478/000119312526483761/d593427d8k.htm) |
| 22 | Guidewire Software, Inc. | 2026-12-03 | 8-K | [main document](https://www.sec.gov/Archives/edgar/data/1528396/000152839626000080/gwre-20261203.htm) · [exhibit 99.1](https://www.sec.gov/Archives/edgar/data/1528396/000152839626000080/gwreex991earningsrelease10.htm) |
| 23 | Brightline Interactive, Inc./NV | 2026-12-01 | 8-K | [main document](https://www.sec.gov/Archives/edgar/data/1854445/000149315226054768/form8-k.htm) · [exhibit 99.1](https://www.sec.gov/Archives/edgar/data/1854445/000149315226054768/ex99-1.htm) |
| 24 | Bit Digital, Inc | 2026-12-02 | 8-K | [main document](https://www.sec.gov/Archives/edgar/data/1710350/000121390026126026/ea0314025-8k_bitdigital.htm) · [exhibit 99.1](https://www.sec.gov/Archives/edgar/data/1710350/000121390026126026/ea031402501ex99-1.htm) |
| 25 | Ventas, Inc. | 2026-12-02 | 8-K | [main document](https://www.sec.gov/Archives/edgar/data/740260/000110465926133884/tm2631117d1_8k.htm) · [exhibit 99.1](https://www.sec.gov/Archives/edgar/data/740260/000110465926133884/tm2631117d1_ex99-1.htm) |
| 26 | Federal Home Loan Bank of Atlanta | 2026-12-03 | 8-K | [main document](https://www.sec.gov/Archives/edgar/data/1331465/000133146526000220/fhlba-20261130.htm) |
| 27 | Phunware, Inc. | 2026-12-04 | 8-K | [main document](https://www.sec.gov/Archives/edgar/data/1665300/000119312526487364/phun-20261203.htm) · [exhibit 99.1](https://www.sec.gov/Archives/edgar/data/1665300/000119312526487364/phun-ex99_1.htm) |
| 28 | DataMeds AI, Inc. | 2026-12-02 | 8-K | [main document](https://www.sec.gov/Archives/edgar/data/2030763/000149315226055021/form8-k.htm) |
| 29 | Reborn Coffee, Inc. | 2026-12-02 | 8-K | [main document](https://www.sec.gov/Archives/edgar/data/1707910/000121390026126063/ea0314307-8k_reborn.htm) · [exhibit 99.1](https://www.sec.gov/Archives/edgar/data/1707910/000121390026126063/ea031430701ex99-1.htm) |
| 30 | Reformation Inc. | 2026-12-04 | 8-K | [main document](https://www.sec.gov/Archives/edgar/data/1787117/000162828026077447/lymi-20261202.htm) |
| 31 | Hut 8 Corp. | 2026-12-01 | 8-K | [main document](https://www.sec.gov/Archives/edgar/data/1964789/000110465926133026/tm2630922d1_8k.htm) · [exhibit 99.1](https://www.sec.gov/Archives/edgar/data/1964789/000110465926133026/tm2630922d1_ex99-1.htm) |
| 32 | F5, INC. | 2026-12-04 | 8-K | [main document](https://www.sec.gov/Archives/edgar/data/1048695/000104869526000080/ffiv-20261203.htm) · [exhibit 99.1](https://www.sec.gov/Archives/edgar/data/1048695/000104869526000080/exhibit991-december2026.htm) |
| 33 | Vision Marine Technologies Inc. | 2026-12-04 | 8-K | [main document](https://www.sec.gov/Archives/edgar/data/1813783/000110465926134808/tm2631155d1_8k.htm) |
| 34 | Rithm Perpetual Life Residential Trust | 2026-12-04 | 8-K | [main document](https://www.sec.gov/Archives/edgar/data/2081628/000162828026077494/rhome-20261130.htm) |
| 35 | Aperture AC | 2026-12-03 | 8-K | [main document](https://www.sec.gov/Archives/edgar/data/2093524/000121390026126435/ea0314378-8k425_aperture.htm) |
| 36 | VEEVA SYSTEMS INC | 2026-12-03 | 8-K | [main document](https://www.sec.gov/Archives/edgar/data/1393052/000139305226000046/veev-20261203.htm) · [exhibit 99.1](https://www.sec.gov/Archives/edgar/data/1393052/000139305226000046/veev-20261031xex991.htm) |
| 37 | Quantum-Si Inc | 2026-12-01 | 8-K | [main document](https://www.sec.gov/Archives/edgar/data/1816431/000181643126000083/qsi-20261201.htm) · [exhibit 99.1](https://www.sec.gov/Archives/edgar/data/1816431/000181643126000083/qsiabseapressrelease.htm) |
| 38 | Ares Core Infrastructure Fund | 2026-12-01 | 8-K | [main document](https://www.sec.gov/Archives/edgar/data/2031750/000203175026000086/aci-20261124.htm) |
| 39 | Blue Acquisition Corp/Cayman | 2026-12-02 | 8-K | [main document](https://www.sec.gov/Archives/edgar/data/2059654/000118518526005717/bacc8k120126.htm) |
| 40 | Zeta Global Holdings Corp. | 2026-12-02 | 8-K | [main document](https://www.sec.gov/Archives/edgar/data/1851003/000119312526485185/zeta-20261202.htm) · [exhibit 99.1](https://www.sec.gov/Archives/edgar/data/1851003/000119312526485185/zeta-ex99_1.htm) |
