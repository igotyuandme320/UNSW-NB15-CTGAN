# Session 7 fifteen-minute presentation outline

1. 0:00-1:15 Research question and Session 6 anchors. Show the original four-method validation table, including the class-weight winner.
2. 1:15-3:00 Motivation: semantic repair burden and class-frequency drift. Separate validity from realistic joint distributions.
3. 3:00-5:00 Improvement: log coordinates and training-only class-wise IF ranking. Show the 2x2 design and same-pool random controls.
4. 5:00-6:30 Data boundaries: fixed A transform, full quotas, original conditional-offset fix, no label reassignment; freeze all models before held-out reads.
5. 6:30-9:30 Main tables: all eight methods, validation and test mean/SD across RF seeds. Report Log IF5 whether it improves or deteriorates.
6. 9:30-11:15 Ablations and Worms hits/support. Distinguish rank effects, representation effects and three RF seeds from GAN replications.
7. 11:15-12:45 Quality, diversity and cost. IF score is a selection diagnostic; show independent distribution measures.
8. 12:45-14:15 Limitations: one generator seed, previously inspected validation, label conflicts/duplicates, public-benchmark test and downstream environment sensitivity.
9. 14:15-15:00 Conclusion and handoff. What improved, what did not, what would need confirmation with new GAN seeds/folds.
