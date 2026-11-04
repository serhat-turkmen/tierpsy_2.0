# UAB Nathan Shock Center — Exploratory Fund Request (DRAFT v2: full fatty-acid panel)

**RE: Request support for "A fatty-acid pathway map of behavioral aging in *C. elegans*"**
Data for: **UAB NSC Pilot/Feasibility Grant** ([next deadline]), followed by an **NIH/NIA R21 or R01** "[title]", planned submission **June 16, 2027** (PI: Early Stage Investigator)

Dear Dr. Austad and UAB NSC Executive Board:

We request **$[≤ 10,000]** to measure behavioral aging, lifespan and reproduction in the same animals across the full set of *C. elegans* fatty-acid desaturase mutants, in three independent replicates (separate egg preps). Each mutant removes a different class of fatty acids, so the panel will show which lipid species control behavioral healthspan, lifespan and reproductive output, and how these trade off — the preliminary data for a Pilot Grant and an NIA R21/R01.

**1. Rationale for funding request/analyses**
Membrane lipid composition changes with age and is a candidate mechanism linking metabolism to the decline of neuromuscular function. In *C. elegans*, single genes remove defined fatty-acid classes: Δ9 desaturases *fat-5/6/7* (monounsaturated), Δ12 *fat-2* (nearly all PUFAs), Δ6 *fat-3* (all C20 PUFAs), ω-3 *fat-1* (all n-3, excess arachidonic acid, ARA) and Δ5 *fat-4* (ARA and eicosapentaenoic acid, EPA) (Watts & Browse 2002; Kahn-Kirby et al. 2004). Using a deep-learning tracker (Tierpsy 2.0/DeepTangle) on our 6-camera rig we measured 225 behavioral features in N2, *fat-1* and *fat-4* across 8 days of adulthood (3 plates/strain/day, ~30 adults/plate; video counts agree with hand counts, r = 0.95). The pattern maps onto the lipid defects: both mutants move forward less and pause more (shared loss of EPA/n-3); forward speed follows ARA level (*fat-4* < N2 < *fat-1*); head turning, pause frequency and dwelling change only in *fat-4*; 16 (*fat-4*) and 9 (*fat-1*) features decline with age at rates different from N2 (FDR < 0.05). Two mutants from one egg prep cannot separate a specific lipid from strain background or batch; the full panel in three independent egg preps can.

**2. Specific hypotheses to be tested**
- **H1:** Each behavioral domain tracks one lipid class across the panel: forward locomotion and pausing track n-3/EPA (affected in *fat-1, fat-4, fat-3, fat-2*); speed tracks ARA (low in *fat-4, fat-3, fat-2*; high in *fat-1*).
- **H2:** Loss of all C20 PUFAs (*fat-3*, *fat-2*) accelerates behavioral decline and shortens behavioral healthspan (age at which movement is no longer observed) relative to N2, more than loss of a single C20 PUFA (*fat-1*, *fat-4*).
- **H3:** Behavioral healthspan, lifespan and reproduction are separable: lipid classes that shorten behavioral healthspan do not necessarily shorten lifespan or reduce brood size, i.e. behavior reports aging independently of survival and reproduction.
- **H4:** The *fat-1*/*fat-4* phenotypes measured in our first egg prep replicate in three independent egg preps.

**3. Use of NSC cores, support and budget approval from Core Leader**
- **Research Development Core (Dr. Anna Thalacker-Mercer):** mentorship on design and on developing the panel into an NSC Pilot/Feasibility Grant. [Support email attached.]
- **Comparative Data Analytics Core (Dr. David Allison):** design and analysis for a multi-strain study with three egg preps (egg prep as a random effect, strain × age models, multiplicity over 225 features, power for the R21/R01). [Approval attached.]
- **Comparative Mitochondrial Health Assessment Core (Dr. Jianhua Zhang):** whole-worm respiration at D4 for N2 and the 3–4 strains with the strongest behavioral phenotypes, linking behavior to energetics. [Quote and approval attached.]
- **Fatty-acid composition (GC-MS):** fatty-acid methyl ester (FAME) profiles of each strain at D1 and D8 (one pooled sample per strain per egg prep), to replace literature values with measured composition in our hands. Run on our in-house GC-MS by the applicant.
Behavioral recording and analysis are done in our lab (existing 6-camera MAT rig; analysis on UAB's Cheaha cluster).

**4. Power analyses supporting feasibility**
Design: 10 strains (N2, *fat-1, fat-2, fat-3, fat-4, fat-5, fat-6, fat-7, fat-6;fat-7, fat-1;fat-4*) × **3 independent egg preps** (biological replicates, each with its own N2 control) × 3 plates per strain per prep (9 plates and ~270 adults per strain per day), recorded daily D1–D9 and every 2 days thereafter until no movement is observed (expected ~D20–25). In our pilot, plate-level effects vs N2 were d ≈ 3.4–6.6 for *fat-4* and d ≈ 1.3–2.6 for *fat-1*. With 9 plates per group, a two-group comparison has 80% power for d ≥ 1.4 at α = 0.05 on a single day, and analyses pooled over days are more sensitive; *fat-1*-sized effects are therefore detectable per strain after correction. The three egg preps let us estimate between-prep variance, which sets the replicate number for the R21/R01.

**5. Feasibility and plan for publishable data or subsequent funding**
The pipeline is built and validated (per-plate scale from worm size, dead-worm detection, size normalization, statistics, report generation). With 6 cameras, 30 plates per day take 5 recording rounds (~45 min; ~1.5 h on days when two egg preps overlap). Each egg prep produces ~500 videos. **Lifespan** comes from the same videos (automated dead-worm detection, validated against hand counts) confirmed by touch-scoring at each transfer (bagged/lost worms censored). **Reproduction**: each vacated plate is imaged 2 days after transfer and progeny counted automatically (egg/larva detector in training) with hand counts on a subset, giving brood per worm through the reproductive period; DT_C analysis runs on Cheaha, and summaries and statistics run locally overnight. Strains are available from the CGC; slow-growing strains (*fat-2*, *fat-6;fat-7*) will be synchronized earlier so all reach D1 together, and their survival is recorded as data. The panel will yield a lipid map of behavioral healthspan, lifespan and reproduction (manuscript) and the preliminary data and aims for an NSC Pilot Grant and an NIA R21/R01 (dietary rescue of the identified lipid classes, energetics across age).

**6. Timeline for deliverables**
- Month 1: order and expand strains; core consultations.
- Months 2–5: three egg preps, staggered ~3 weeks apart (recording from D1 until no movement is observed; transfers every 2 days); respiration at D4; GC-MS samples at D1 and D8.
- Month 6: analysis (Analytics Core); NSC Pilot/Feasibility application.
- Months 6–8: manuscript draft; NIA R21/R01 submission (June 16, 2027).

Sincerely,
[Name, title, department, email]

---

## Budget and justification (draft — confirm prices and core rates)

| Item | Cost | Justification |
|---|---|---|
| Strains from CGC (~9) + shipping | ~$[150] | Fatty-acid mutant panel |
| Petri dishes, NGM/agar, OP50, bleach-sync reagents, tips, tubes, gloves (~1,300 plates) | ~$[3,500] | Assay to end of behavior (~700), expansion/bleach (~150) and stock maintenance (~450) plates, 3 egg preps |
| 2 × 16 TB NAS hard drives (WD Red Pro / IronWolf Pro) | ~$[800] | Raw video archive (~1,500 videos ≈ 6–7 TB), mirrored |
| GC-MS consumables and operating supplies: FAME standards, C17:0, reagents, vials, column, liners, septa, carrier gas | ~$[3,000] | Fatty-acid composition, 60 samples; in-house GC-MS operated by applicant (in-kind) |
| Mitometabolism Core: whole-worm respiration, D4, N2 + 3–4 strains | $[core quote] | Energetics readout |
| Analytics Core consultation | $[quote or in-kind] | Multi-prep design and power |
| Research Development Core | in-kind | Mentorship, Pilot Grant development |
| **Fixed items subtotal** | **~$7,450** | strains, plates, drives, GC-MS |
| **Total** | **≤ $10,000** | ≤ ~$2,550 left for core quotes (respiration, Analytics) |

## Notes for Serhat
- Replicates = 3 separate egg preps (confirmed), each with all strains + N2 and 3 plates/strain/day. If you want fewer plates per prep (e.g. 2), say so: power drops to d ≥ 1.8 with 6 plates/strain.
- Check strain list and allele choices with the lab (e.g. fat-2 is very sick; consider fat-2 partial or drop; elo-1 as an alternative C20 loss).
- GC-MS: in-house, run by Serhat (time in-kind). Ask RDC whether salary/effort is allowable at all; if paid by HHMI, that salary generally cannot be charged to another award.
- Literature statements (enzymes, missing fatty acids) are from memory: verify against Watts & Browse 2002 and later papers.
