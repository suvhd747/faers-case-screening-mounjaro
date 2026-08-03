"""Labeled-term set derived from the MOUNJARO USPI, with provenance.

Source: mounjaro-uspi.pdf, "Revised: 04/2026", Initial U.S. Approval 2022.

Every entry carries the label section it came from, an evidence tier, and the
verbatim label phrase supporting it, so an expectedness call can be traced to
the label rather than to someone's memory. Keys are lowercased MedDRA-style
preferred terms (British spelling — FAERS reports `Diarrhoea`, the label says
"Diarrhea"); the quote preserves the label's American spelling.

Evidence tiers, weakest binding to strongest:
    TRIAL         section 6.1, observed in controlled trials (usually with a rate)
    POSTMARKETING section 6.2, reported post-approval, frequency unknown
    WARNING       section 5, a Warning and Precaution
    CONTRA        section 4, a contraindication
    BOXED         the boxed warning

Tier matters for the write-up: "listed in 6.1 at 18%" and "a postmarketing
report in 6.2" are both "labeled", but they are not equally informative about
expectedness. Nothing in this file decides expectedness on its own.

NOT authoritative. This is a screening aid generated from one reading of one
label revision. Confirm any call that matters against the PDF.
"""

# term -> (section, tier, verbatim label phrase)
LABELED = {
    # --- 6.1 Table 1: common adverse reactions, placebo-controlled pool ------
    "nausea": ("6.1", "TRIAL", "Nausea ... 12 15 18 (Table 1, 5/10/15 mg)"),
    "diarrhoea": ("6.1", "TRIAL", "Diarrhea 9 12 13 17 (Table 1)"),
    "decreased appetite": ("6.1", "TRIAL", "Decreased Appetite 1 5 10 11 (Table 1)"),
    "vomiting": ("6.1", "TRIAL", "Vomiting 2 5 5 9 (Table 1)"),
    "constipation": ("6.1", "TRIAL", "Constipation 1 6 6 7 (Table 1)"),
    "dyspepsia": ("6.1", "TRIAL", "Dyspepsia 3 8 8 5 (Table 1)"),
    "abdominal pain": ("6.1", "TRIAL", "Abdominal Pain 4 6 5 5 (Table 1)"),

    # --- 6.1 other gastrointestinal reactions -------------------------------
    "eructation": ("6.1", "TRIAL", "eructation (0.4%, 3.0%, 2.5%, 3.3%)"),
    "flatulence": ("6.1", "TRIAL", "flatulence (0%, 1.3%, 2.5%, 2.9%)"),
    "gastrooesophageal reflux disease": (
        "6.1", "TRIAL", "gastroesophageal reflux disease (0.4%, 1.7%, 2.5%, 1.7%)"),
    "abdominal distension": (
        "6.1", "TRIAL", "abdominal distension (0.4%, 0.4%, 2.9%, 0.8%)"),

    # --- hypoglycaemia (5.3, 6.1 Tables 2-3) --------------------------------
    "hypoglycaemia": (
        "5.3", "WARNING",
        "Patients receiving MOUNJARO in combination with an insulin secretagogue "
        "(e.g., sulfonylurea) or insulin may have an increased risk of hypoglycemia"),
    "hypoglycaemic seizure": (
        "5.3", "WARNING", "including severe hypoglycemia"),
    "hypoglycaemic coma": (
        "5.3", "WARNING", "including severe hypoglycemia"),
    "hypoglycaemic unconsciousness": (
        "5.3", "WARNING", "including severe hypoglycemia"),

    # --- cardiac (6.1 heart rate increase) ----------------------------------
    "sinus tachycardia": (
        "6.1", "TRIAL", "Episodes of sinus tachycardia ... reported in 4.3%, 4.6%, 5.9% and 10%"),
    "heart rate increased": (
        "6.1", "TRIAL", "mean increase in heart rate of 2 to 4 beats per minute"),

    # --- hypersensitivity (4, 5.4, 6.1, 6.2) --------------------------------
    "hypersensitivity": (
        "5.4", "WARNING", "Serious hypersensitivity reactions (e.g., anaphylaxis, angioedema)"),
    "anaphylactic reaction": (
        "6.2", "POSTMARKETING", "Hypersensitivity: anaphylaxis, angioedema"),
    "anaphylactic shock": (
        "6.2", "POSTMARKETING", "Hypersensitivity: anaphylaxis, angioedema"),
    "angioedema": ("6.2", "POSTMARKETING", "Hypersensitivity: anaphylaxis, angioedema"),
    "urticaria": ("6.1", "TRIAL", "sometimes severe (e.g., urticaria and eczema)"),
    "eczema": ("6.1", "TRIAL", "sometimes severe (e.g., urticaria and eczema)"),
    "injection site reaction": (
        "6.1", "TRIAL", "injection site reactions were reported in 3.2%"),

    # --- pancreatitis (5.2, 6.1, 6.2) ---------------------------------------
    "pancreatitis": ("5.2", "WARNING", "Acute pancreatitis ... has been observed"),
    "pancreatitis acute": ("5.2", "WARNING", "Acute pancreatitis"),
    "pancreatitis necrotising": (
        "5.2", "WARNING", "including fatal and non-fatal hemorrhagic or necrotizing pancreatitis"),
    "pancreatitis haemorrhagic": (
        "5.2", "WARNING", "including fatal and non-fatal hemorrhagic or necrotizing pancreatitis"),
    "lipase increased": (
        "6.1", "TRIAL", "serum lipase concentrations of 31% to 42%"),
    "amylase increased": (
        "6.1", "TRIAL", "serum pancreatic amylase concentrations of 33% to 38%"),

    # --- renal (5.5, 6.2) ---------------------------------------------------
    "acute kidney injury": (
        "5.5", "WARNING", "postmarketing reports of acute kidney injury, in some cases "
                          "requiring hemodialysis"),
    "renal failure": ("6.2", "POSTMARKETING", "Renal: acute renal failure"),
    "renal failure chronic": (
        "6.2", "POSTMARKETING", "or worsening of chronic renal failure"),

    # --- gastrointestinal obstruction / motility (5.6, 6.2) -----------------
    "ileus": ("6.2", "POSTMARKETING", "Gastrointestinal: ... ileus"),
    "intestinal obstruction": ("6.2", "POSTMARKETING", "Gastrointestinal: ... intestinal obstruction"),
    "faecal impaction": (
        "6.2", "POSTMARKETING", "severe constipation including fecal impaction"),
    "constipation aggravated": (
        "6.2", "POSTMARKETING", "severe constipation including fecal impaction"),
    # gastroparesis is NOT here — see CLASS_OR_MECHANISM_ONLY. 5.6 only advises
    # against use in patients who already have it.

    # --- gallbladder (5.8, 6.1) ---------------------------------------------
    # Only the three terms 5.8 attributes to MOUNJARO-treated patients.
    # Cholecystitis appears solely in the GLP-1 class sentence — see
    # CLASS_OR_MECHANISM_ONLY.
    "cholelithiasis": (
        "5.8", "TRIAL", "In MOUNJARO placebo-controlled clinical trials in adults, acute "
                        "gallbladder disease (cholelithiasis, biliary colic, and "
                        "cholecystectomy) was reported by 0.6% of MOUNJARO-treated patients"),
    "biliary colic": (
        "5.8", "TRIAL", "In MOUNJARO placebo-controlled clinical trials ... (cholelithiasis, "
                        "biliary colic, and cholecystectomy) ... 0.6% of MOUNJARO-treated patients"),
    "cholecystectomy": (
        "5.8", "TRIAL", "In MOUNJARO placebo-controlled clinical trials ... (cholelithiasis, "
                        "biliary colic, and cholecystectomy) ... 0.6% of MOUNJARO-treated patients"),

    # --- thyroid: see NONCLINICAL_ONLY. The boxed warning is a rat finding, ---
    # --- not an observed human reaction, so it is NOT treated as labeled. -----

    # --- skin (6.2) ----------------------------------------------------------
    "alopecia": ("6.2", "POSTMARKETING", "Skin and Subcutaneous Tissue: alopecia"),

    # --- neurologic / sensory (6.1) -----------------------------------------
    "dysgeusia": ("6.1", "TRIAL", "dysgeusia was reported by 0.1%"),
    "dysaesthesia": ("6.1", "TRIAL", "dysesthesia was reported by 0.4%, 0.4%, and 0.4%"),
}


# ---------------------------------------------------------------------------
# Label content that is NOT an observed human reaction.
#
# Decision (2026-08-02): expectedness here counts only reactions the label
# reports as observed in humans. Animal findings and mechanistic cautions do not
# make a human case expected, however prominently they appear in the label.
#
# Consequence: thyroid malignancies stay UNEXPECTED. 5.1 is explicit that the
# C-cell tumour finding is in rats and that human relevance is undetermined, so
# a human MTC report is not a labeled human reaction — the boxed warning is a
# statement of unknown risk, not of observed effect.
# ---------------------------------------------------------------------------
NONCLINICAL_ONLY = {
    "thyroid c-cell tumour": (
        "5.1 / boxed", "rodent only",
        "In both sexes of rats, tirzepatide caused a dose-dependent and "
        "treatment-duration-dependent increase in the incidence of thyroid C-cell tumors "
        "(adenomas and carcinomas) ... It is unknown whether MOUNJARO causes thyroid "
        "C-cell tumors, including medullary thyroid carcinoma (MTC), in humans as human "
        "relevance of tirzepatide-induced rodent thyroid C-cell tumors has not been "
        "determined."),
}


# ---------------------------------------------------------------------------
# Observed in humans, but not in humans taking MOUNJARO.
#
# Refined decision (2026-08-03): the bar is a reaction the label reports as
# observed in humans *taking MOUNJARO*. A GLP-1 receptor agonist class finding,
# a general glycaemic phenomenon, or a precaution about pre-existing disease
# does not make a MOUNJARO case expected.
#
# Each entry records the sentence that fails the bar. Where the label also
# contains a MOUNJARO-specific sentence covering neighbouring terms, those
# neighbours stay in LABELED — 5.8 is the clearest example: cholelithiasis,
# biliary colic and cholecystectomy are attributed to MOUNJARO-treated
# patients, cholecystitis only to the class.
# ---------------------------------------------------------------------------
CLASS_OR_MECHANISM_ONLY = {
    "cholecystitis": (
        "5.8", "GLP-1 class only",
        "Acute events of gallbladder disease such as cholelithiasis or cholecystitis have "
        "been reported in GLP-1 receptor agonist trials and postmarketing. "
        "[The MOUNJARO-specific sentence that follows names cholelithiasis, biliary colic "
        "and cholecystectomy — not cholecystitis.]"),
    "aspiration": (
        "5.9 / 6.2", "GLP-1 class only",
        "There have been rare postmarketing reports of pulmonary aspiration in patients "
        "receiving GLP-1 receptor agonists ... [6.2 repeats: 'Pulmonary aspiration has "
        "occurred in patients receiving GLP-1 receptor agonists'. The MOUNJARO mentions "
        "concern risk mitigation, not observation: 'Available data are insufficient to "
        "inform recommendations to mitigate the risk ... in patients taking MOUNJARO'.]"),
    "gastroparesis": (
        "5.6", "precaution about pre-existing disease",
        "MOUNJARO is not recommended in patients with severe gastroparesis. "
        "[A contraindication-style precaution, not a statement that MOUNJARO causes "
        "gastroparesis.]"),
    "diabetic retinopathy": (
        "5.7", "general glycaemic phenomenon; not studied",
        "Rapid improvement in glucose control has been associated with a temporary "
        "worsening of diabetic retinopathy. MOUNJARO has not been studied in patients "
        "with non-proliferative diabetic retinopathy requiring acute therapy, "
        "proliferative diabetic retinopathy, or diabetic macular edema."),
}


# ---------------------------------------------------------------------------
# Administrative terms — not adverse reactions at all.
#
# These are medication-error and product-use PTs. They say nothing about
# expectedness and should not sit in unlabeled_terms inflating an unexpectedness
# signal. `Off label use` is the second most common "unlabeled" term in the
# current pull; for MOUNJARO it usually means weight-loss use, which is a real
# question but a different one.
# ---------------------------------------------------------------------------
ADMINISTRATIVE_PT = {
    "off label use", "product dose omission issue", "product dose omission in error",
    "inappropriate schedule of product administration", "drug ineffective",
    "drug ineffective for unapproved indication", "product use issue",
    "product use in unapproved indication", "incorrect dose administered",
    "wrong technique in product usage process", "product substitution issue",
    "expired product administered", "underdose", "accidental overdose",
    "intentional product misuse", "product prescribing error",
    "intercepted product prescribing error", "product availability issue",
    "product preparation issue", "therapy non-responder", "no adverse event",
    "drug titration error", "incorrect route of product administration",
    "product storage error", "device use error", "prescribed overdose",
    "intentional dose omission", "product quality issue",
}


# ---------------------------------------------------------------------------
# PROPOSED granularity variants — NOT applied unless explicitly enabled.
#
# FAERS reports MedDRA preferred terms; the label names clinical concepts. A PT
# can be a narrower or synonymous expression of a labeled concept without
# matching it as a string. Confirming these needs the MedDRA hierarchy (licensed,
# not in this repo) plus a human decision, so each row records the labeled
# concept it maps to and the label text behind it. Review, then move accepted
# rows into LABELED or delete them.
#
# Counts are cases in the 2026-08 pull that hinge on each row.
# ---------------------------------------------------------------------------
PROPOSED_VARIANTS = {
    # PT                              (labeled concept, section, rationale, cases)
    #
    # Evidence column comes from src/variant_evidence.py, which compares the
    # co-reported reaction profile of each PT against every candidate target
    # (cosine similarity, ranked). Read the RANK, not the raw score: unrelated
    # GI terms score 0.60-0.84 on this data, so an absolute number inside that
    # band says nothing. Rank 1 supports a mapping; it cannot prove MedDRA
    # parentage, because a sibling term under the same syndrome also ranks 1st.
    "blood glucose decreased": (
        "hypoglycaemia", "5.3, 6.1",
        "Table 2 is titled 'Hypoglycemia Adverse Reactions' and its operational measure "
        "IS 'Blood glucose <54 mg/dL' — the label defines the labeled reaction as a "
        "glucose value. EVIDENCE: rank 1 of 7, cos 0.852, next best 0.544. The widest "
        "margin in the set and outside the crowded GI cluster. STRONGEST CANDIDATE.", 129),
    "abdominal pain upper": (
        "abdominal pain", "6.1 Table 1",
        "Narrower PT under the labeled term. EVIDENCE: rank 1, cos 0.937 — but abdominal "
        "pain vs ileus baselines at 0.836, so the margin is thin. Supportive, not "
        "decisive; the clinical relationship is the real argument.", 112),
    "small intestinal obstruction": (
        "intestinal obstruction", "6.2",
        "Narrower PT under the labeled term. EVIDENCE: rank 1, cos 0.823, 123 cases.", 88),
    "large intestinal obstruction": (
        "intestinal obstruction", "6.2",
        "Narrower PT. EVIDENCE: rank 1 but only 15 cases and cos 0.703 sits inside the "
        "baseline band. Accept on clinical grounds, not on this evidence.", None),
    "abdominal pain lower": (
        "abdominal pain", "6.1 Table 1",
        "Narrower PT. EVIDENCE: untestable, 8 cases. Decide clinically.", None),
    "renal impairment": (
        "renal failure", "6.2",
        "RETARGETED. Originally proposed against acute kidney injury; the evidence puts "
        "renal failure first (cos 0.820) and AKI second (0.812). Both are labeled, so the "
        "labeling outcome is the same either way, but the stated mapping should be the "
        "one the data supports.", None),
    # Zero-impact decisions: these PTs return no cases under the base filter, so
    # accepting or rejecting them changes nothing in this dataset. Do not spend
    # review time on them unless the base filter changes.
    "subileus": ("ileus", "6.2", "Narrower PT. EVIDENCE: 0 cases — no impact.", 0),
    "renal failure acute": (
        "renal failure", "6.2", "Synonym. EVIDENCE: 0 cases — no impact.", 0),
    "pancreatitis chronic": (
        "pancreatitis", "5.2",
        "Label addresses ACUTE pancreatitis; chronic is a different entity. EVIDENCE: "
        "3 cases, untestable. Recommend REJECT on clinical grounds.", 3),
}


# ---------------------------------------------------------------------------
# Variants ruled out, kept so the reasoning is not relitigated.
# ---------------------------------------------------------------------------
REJECTED_VARIANTS = {
    "dehydration": (
        "2026-08-03", "mechanism statement",
        "5.5 describes GI reactions 'leading to dehydration' as the pathway to acute "
        "kidney injury. A mechanism statement explains how a listed reaction arises; it "
        "does not list a reaction. 189 cases stay unlabeled."),
    "impaired gastric emptying": (
        "2026-08-03", "mechanism statement",
        "Both routes are closed. Gastroparesis is no longer labeled (5.6 is a precaution "
        "about pre-existing disease), and 12.2's 'MOUNJARO delays gastric emptying' is a "
        "pharmacodynamic property, not a section 6 reaction. Note delayed gastric "
        "emptying is part of what occurs in gastroparesis, so this PT and Gastroparesis "
        "are the same clinical entity — both unlabeled, both screened. 288 cases."),
    "gastrointestinal hypomotility": (
        "2026-08-03", "mechanism statement", "Same reasoning as impaired gastric emptying."),
    "cholecystitis acute": (
        "2026-08-03", "target no longer labeled",
        "Maps to cholecystitis, which moved to CLASS_OR_MECHANISM_ONLY. Accepting this "
        "would label nothing."),
    "cholecystitis chronic": (
        "2026-08-03", "target no longer labeled", "Same as cholecystitis acute."),
    "weight decreased": (
        "2026-08-03", "efficacy outcome",
        "Weight loss is an efficacy endpoint for MOUNJARO in T2DM; section 6 does not "
        "list it as an adverse reaction. 77 cases."),
}


# ---------------------------------------------------------------------------
# Calls that need a human decision before the package goes out.
# ---------------------------------------------------------------------------
DECIDED = [
    ("thyroid malignancies stay UNEXPECTED", "2026-08-02",
     "Expectedness counts only reactions the label reports as observed in humans. 5.1 "
     "states the C-cell tumour finding is in rats and that human relevance is "
     "undetermined, so it does not make a human thyroid cancer report expected. "
     "`thyroid c-cell tumour` moved out of LABELED into NONCLINICAL_ONLY; the thyroid "
     "PTs remain in UNEXPECTED_TERMS."),
    ("the bar is observed in humans TAKING MOUNJARO", "2026-08-03",
     "Refinement of the above. A GLP-1 receptor agonist class finding, a general "
     "glycaemic phenomenon, or a precaution about pre-existing disease does not make a "
     "MOUNJARO case expected. Moved cholecystitis, aspiration, gastroparesis and "
     "diabetic retinopathy out of LABELED into CLASS_OR_MECHANISM_ONLY. Neighbouring "
     "gallbladder terms that 5.8 does attribute to MOUNJARO-treated patients "
     "(cholelithiasis, biliary colic, cholecystectomy) stay labeled."),
    ("mechanism statements do not list a reaction", "2026-08-03",
     "A statement describing how a reaction arises — 5.5's dehydration pathway to acute "
     "kidney injury, 12.2's 'MOUNJARO delays gastric emptying' — explains a listed "
     "reaction rather than listing one. Dehydration, impaired gastric emptying and "
     "gastrointestinal hypomotility are therefore NOT labeled: 404 cases stay unlabeled. "
     "See REJECTED_VARIANTS."),
]

OPEN_QUESTIONS = [
    ("accept the 6 testable granularity variants?",
     "blood glucose decreased (129 cases), abdominal pain upper (112), small intestinal "
     "obstruction (88), large intestinal obstruction, abdominal pain lower, renal "
     "impairment. All rank 1 against their target except renal impairment, which is "
     "retargeted to renal failure. Enable with --variants to see the effect; move "
     "accepted rows into LABELED to make it permanent. Note blood glucose decreased stays "
     "in HYPO_TERMS either way — J2 is about the absence of a secretagogue, not about "
     "labeling."),
    ("reject pancreatitis chronic?",
     "3 cases. The label addresses ACUTE pancreatitis; chronic pancreatitis is a "
     "different entity. Recommend reject."),
]


def labeled_pt(include_variants=False):
    """The lowercase PT set used for expectedness screening."""
    terms = set(LABELED)
    if include_variants:
        terms |= set(PROPOSED_VARIANTS)
    return terms


def provenance(term):
    """(section, tier, quote) for a labeled term, or None."""
    return LABELED.get(term.lower())
