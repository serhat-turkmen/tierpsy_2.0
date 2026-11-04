# UAB Nathan Shock Center — Exploratory Fund Request (DRAFT)

**RE: Request support for "Polyunsaturated fatty acids as drivers of behavioral and energetic aging in *C. elegans*"**
Data for: **UAB NSC Pilot/Feasibility Grant** ([next deadline]), followed by an **NIH/NIA R21** "[title]", planned submission **June 16, 2027** (PI: Early Stage Investigator)

Dear Dr. Austad and UAB NSC Executive Board:

We request **$[amount ≤ 10,000]** to test whether specific polyunsaturated fatty acids (PUFAs) cause the behavioral deficits and their age trajectory that we measured in *fat-1* and *fat-4* mutants, and whether these behaviors track whole-animal energetics. The data will form the preliminary results for [grant] and a full NSC Pilot Grant application.

**1. Rationale for funding request/analyses**
Membrane PUFA composition is a candidate mechanistic link between lipid metabolism and the decline of neuromuscular function with age. *C. elegans* offers a clean genetic entry point: *fat-1* (ω-3 desaturase) mutants make no n-3 PUFAs (no EPA) and accumulate n-6 arachidonic acid (ARA), whereas *fat-4* (Δ5 desaturase) mutants make neither ARA nor EPA (Watts & Browse 2002; Kahn-Kirby et al. 2004). Using a deep-learning tracker (Tierpsy 2.0 / DeepTangle) on our multi-camera rig, we quantified 225 behavioral features in N2, *fat-1* and *fat-4* on 8 days of adulthood (D1–D9; 3 independent plates per strain per day, ~30 adults per plate; video counts match hand counts, r = 0.95). Size-normalized analyses show a coherent pattern that maps onto the lipid defects: (i) both mutants spend less time moving forward, pause more and bend less — consistent with **loss of EPA/n-3**; (ii) forward speed follows **ARA level** (*fat-4* [no ARA] slower, *fat-1* [excess ARA] faster than N2 on most days); (iii) head turning, pause frequency, bend variability and dwelling change only in *fat-4* — consistent with **ARA/Δ5-product loss**. Over D3–D9 all strains decline; 16 features (*fat-4*) and 9 (*fat-1*) decline at rates different from N2 (FDR < 0.05). These are correlations from two mutants; the decisive test is dietary rescue, together with a direct readout of energetics, which our lab cannot yet measure.

**2. Specific hypotheses to be tested**
- **H1 (n-3/EPA):** Dietary EPA restores forward locomotion and pausing in both *fat-1* and *fat-4*, but not *fat-4* speed or head turning.
- **H2 (ARA dose):** Dietary ARA restores *fat-4* speed and head turning in a dose-dependent manner and further increases speed in N2.
- **H3 (energetics):** *fat-4* has lower basal and maximal respiration than N2, the age-related decline in respiration (D1→D8) parallels behavioral decline, and the PUFA that rescues behavior also rescues respiration.

**3. Use of NSC cores, support and budget approval from Core Leader**
- **Research Development Core (Dr. Anna Thalacker-Mercer):** mentorship on study design and on developing these data into a full NSC Pilot/Feasibility Grant application; advice on the best-suited data core for whole-worm energetics. [RDC support: attach email.]
- **Comparative Mitochondrial Health Assessment Core (Dr. Jianhua Zhang):** whole-worm oxygen consumption (basal, maximal, spare capacity) [on the Seahorse XF platform — confirm with core] for N2, *fat-1*, *fat-4* ± EPA/ARA at D1, D4 and D8. [Core Leader approval of scope and cost: attach email.]
- **Comparative Data Analytics Core (Dr. David Allison):** consultation on the design (plates as the unit, strain × diet × age mixed models, multiplicity over features) and the power analysis for the follow-on grant.
- [Optional: fatty-acid composition by GC-MS on the same cohorts — core or outside service, to confirm the supplementation changed membrane PUFA.]
Behavioral recording and analysis are done in our lab at no cost to the Center (existing rig; analysis on UAB Cheaha HPC).

**4. Power analyses supporting feasibility**
From our preliminary plates, the *fat-4* vs N2 difference in forward speed is very large (plate-level Cohen's d ≈ 6.6; time paused d ≈ 5.3; head turning d ≈ 3.4). A 50% rescue (d ≈ 3.3) is therefore detectable with 3 plates per group (α = 0.05, power ≥ 0.8); we will use 4 plates per strain × diet × day (~120 adults per group). Differences in the *rate* of decline are subtler (the *fat-1* activity-slope difference reached p = 0.07 with 3 plates); this pilot will estimate their variance with 4 plates and determine the plate number needed (our estimate: 6–7 per strain per day) for the follow-on grant. For respiration, the pilot will establish effect sizes and variance across ages for the power calculation of [grant].

**5. Feasibility and plan for publishable data or subsequent funding**
The tracking and analysis pipeline is built and validated (automated per-plate scale, dead-worm detection, size normalization, statistics); a full 8-day experiment (~70 videos) runs on UAB's Cheaha cluster within a day. Strains are in hand; supplementation follows established protocols (fatty-acid sodium salts in NGM with Tergitol; Watts lab; [confirm concentrations]). Positive rescue results plus respiration data will provide the mechanistic preliminary data for [grant] and a manuscript on PUFA-specific control of behavioral aging (target: [journal]).

**6. Timeline for deliverables**
- Months 1–2: supplementation dose check (GC-MS optional); core scheduling.
- Months 2–4: aging cohorts N2 / *fat-1* / *fat-4* × control / EPA / ARA, behavior D1–D9; respiration at D1, D4, D8.
- Months 4–5: analysis with Analytics Core.
- Month 5: NSC Pilot/Feasibility application ([deadline]).
- Month 7–8: NIA R21 submission (June 16, 2027); manuscript draft.

Sincerely,
[Name, title, department, email]

---

## Budget and justification (draft — confirm core rates)

| Item | Cost | Justification |
|---|---|---|
| Mitometabolism Core: whole-worm respiration, 3 strains × 3 diets × 3 ages | $[core quote] | Primary energetics readout (H3) |
| Research Development Core mentorship | in-kind | Pilot Grant development, core matching |
| Analytics Core consultation | $[core quote or in-kind] | Design, models, power analysis |
| Fatty acids (EPA, ARA, sodium salts) and NP-40 | ~$[600] | Dietary supplementation (H1, H2) |
| NGM plates, OP50, consumables for 3 × 3 × 4 plates × transfers | ~$[800] | Behavioral aging cohorts |
| [Optional] GC-MS fatty-acid profiles (~36 samples) | ~$[x] | Confirms supplementation changed composition |
| **Total** | **≤ $10,000** | |

## Still needed from Serhat
1. Target grant: set to NSC Pilot (deadline from RDC) then NIA R21 June 16, 2027 — confirm R21 PI eligibility (PI-eligible title at UAB, or after the faculty move); give the R21 working title.
2. PI / requester name and title; mentor if required.
3. RDC: ask Dr. Thalacker-Mercer (a) which data core can measure C. elegans respiration (Mitometabolism page says "yeast to mice"; Organismal Energetics is the other option), (b) whether the NSC Pilot Grant is the right follow-on target; then the data Core Leader's quote + approval email (template item 3).
4. Whether to include GC-MS.
5. NIH Biosketch (current).
