# Version 4 Phase 1: comparison rule, written 4 Dec 2026 before band_stability.py was run

Data: band_stability.jsonl, every seen student essay of 150 words or more with raw score above 7.94 and at
most 12. Halves fixed by a hash of the group key (salt "detechum/v4/phase1/halves").

On the discovery half only:

* Rule S (stability): an essay with stable_share below 0.5 is no longer labelled AI.
* Rule T (threshold): the threshold is raised to the smallest value that removes at least as many human
  essays as rule S removes.
* Report for each rule: human essays removed, AI essays kept, with exact 95% intervals, by source and by
  learner group.
* Stability is worth carrying on with only if rule S keeps more AI essays than rule T while removing as many
  human essays.

Then once on the confirmation half, with the cut 0.5 and the threshold value of rule T from discovery, no
change: the same report. A result that holds on discovery but not on confirmation is reported as not
confirmed.

Added 5 Dec 2026, still before any row of band_stability.jsonl was read:

* Both directions: also give rule T's threshold that keeps as many AI essays as rule S keeps, and how many
  human essays it removes.
* Collapse as its own measure: compare the median variant score (not only the share above 7.94) between
  human and AI essays of the same score, in bands 7.94 to 9, 9 to 10.5 and 10.5 to 12.
* Secondary only: logistic regression of the label on the score, and on the score plus stable_share, fitted
  on discovery and scored on confirmation (log loss and AUROC). It does not decide anything alone.
* Each AI source and each human group is reported on its own; an effect seen in one source only is said so.
* Outcome, named in the report: A, stability adds information beyond the score; B, it duplicates the score
  (rule T does as well); C, it does worse; D, too little data to tell.

This is exploration on texts already seen. It decides whether a stability rule goes into the plan of
version 4, which is tested on new data.
