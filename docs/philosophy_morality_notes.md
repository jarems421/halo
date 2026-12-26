# Halo — Moral Philosophy and Moral Psychology: Evidence Notes

**Compiled:** 26 December 2026  
**Purpose:** Pre-training research brief for Halo. It maps what moral philosophy and moral psychology argue about the nature of morality, moral judgment, and moral emotion, then records design hypotheses for a synthetic-person model. Labels: **[Argued]** = a position defended in the cited literature; **[Finding]** = an empirical result; **[Design inference]** = our own engineering proposal, not an empirical or philosophical conclusion.

---

## 1. What is morality? The metaethical map

Metaethics studies the metaphysics, epistemology, semantics, and psychology of moral thought and talk: whether moral claims can be true, what could make them true, and what moral language expresses ([SEP, *Metaethics*](https://plato.stanford.edu/entries/metaethics/)). There is no settled answer.

**Realism and its alternatives.** Moral realists hold that moral claims purport to report facts and that at least some are true ([SEP, *Moral Realism*](https://plato.stanford.edu/entries/moral-realism/)). Non-naturalists such as G. E. Moore add that moral properties are not reducible to natural ones; his open-question argument targets natural definitions of "good" ([SEP, *Moore's Moral Philosophy*](https://plato.stanford.edu/entries/moore-moral/)). Non-cognitivists deny that moral sentences state truth-apt facts: emotivists and expressivists such as Ayer, Blackburn, and Gibbard analyse moral talk as expressing attitudes or commitments ([SEP, *Moral Cognitivism vs. Non-Cognitivism*](https://plato.stanford.edu/entries/moral-cognitivism/); [IEP, *Ethical Expressivism*](https://iep.utm.edu/eth-expr/)). Error theorists such as J. L. Mackie accept that moral claims purport to report objective prescriptive facts but deny that any exist ([SEP, *Moral Anti-Realism*](https://plato.stanford.edu/entries/moral-anti-realism/); [SEP, *Moral Motivation*](https://plato.stanford.edu/entries/moral-motivation/)). Constructivists locate morality in what rational agents would agree to or legislate (Kant, Rawls, Korsgaard); relativists make moral truth or justification depend on group practices ([SEP, *Moral Relativism*](https://plato.stanford.edu/entries/moral-relativism/); [SEP, *Kant's Moral Philosophy*](https://plato.stanford.edu/entries/kant-moral/)). Hume's is–ought passage warns that an "ought" conclusion needs explanation when the premises contain only "is" ([SEP, *Hume's Moral Philosophy*](https://plato.stanford.edu/entries/hume-moral/); [Hume, *Treatise* 3.1.1](https://davidhume.org/texts/t/3/full)).

**[Design inference]** Because the metaethical dispute is unresolved, Halo should not encode one contested answer as "the moral truth." It can model *moral cognition*: what a person approves, condemns, feels, or is motivated to do under some standards. A normative "correctness" verdict is a separate, explicitly supplied layer.

---

## 2. Normative ethics: many live theories

**Consequentialism and utilitarianism.** Consequentialism evaluates acts by their consequences; utilitarianism is its best-known family ([SEP, *Consequentialism*](https://plato.stanford.edu/entries/consequentialism/)). Bentham, Mill, Sidgwick, and Parfit develop versions that differ over pleasure, preferences, impartiality, and aggregation ([SEP, *The History of Utilitarianism*](https://plato.stanford.edu/entries/utilitarianism-history/); [Mill, *Utilitarianism*](https://www.gutenberg.org/ebooks/11224)).

**Deontology.** Deontological theories hold that some acts are right or wrong in themselves, not only because of outcomes. Kant's categorical imperative grounds duty in rational consistency and respect for persons; W. D. Ross accepts several prima facie duties that can conflict ([SEP, *Deontological Ethics*](https://plato.stanford.edu/entries/ethics-deontological/); [SEP, *Kant's Moral Philosophy*](https://plato.stanford.edu/entries/kant-moral/)).

**Virtue ethics and eudaimonia.** Aristotelian ethics asks what makes a human life flourish. *Eudaimonia* is activity in accordance with virtue, guided by practical wisdom (*phronesis*), not a score of pleasure ([SEP, *Aristotle's Ethics*](https://plato.stanford.edu/entries/aristotle-ethics/); [SEP, *Virtue Ethics*](https://plato.stanford.edu/entries/ethics-virtue/)).

**Relational and non-Western traditions.** Confucian ethics centres *ren* (humaneness), *li* (ritual propriety), and relationships; Daoism commends responsive, non-coercive action (*wu-wei*) ([SEP, *Chinese Ethics*](https://plato.stanford.edu/entries/ethics-chinese/); [SEP, *Daoism*](https://plato.stanford.edu/entries/daoism/)). Care ethics treats relationships and dependency as morally basic ([IEP, *Care Ethics*](https://iep.utm.edu/care-ethics/)). African ethics and *Ubuntu* emphasize character, community, and common good ([SEP, *African Ethics*](https://plato.stanford.edu/entries/african-ethics/); [Molefe, *Ubuntu Ethics*](https://onlinelibrary.wiley.com/doi/full/10.1002/9781444367072.wbiee936)). Buddhist ethics centres suffering, non-harm, and compassion ([SEP, *Ethics in Indian Buddhism*](https://plato.stanford.edu/entries/ethics-indian-buddhism/)). Natural-law theory grounds morality in human nature and basic goods ([SEP, *Natural Law Ethics*](https://plato.stanford.edu/entries/natural-law-ethics/)). The capability approach evaluates what people are free and able to do and be ([SEP, *The Capability Approach*](https://plato.stanford.edu/entries/capability-approach/)).

**Contract traditions.** Hobbes and Gauthier ground norms in mutual advantage; Scanlon's contractualism says an act is wrong when it violates principles no one could reasonably reject; Rawls adds the original position and reasonable pluralism ([SEP, *Contractarianism*](https://plato.stanford.edu/entries/contractarianism/); [SEP, *Contractualism*](https://plato.stanford.edu/entries/contractualism/); [SEP, *Rawls*](https://plato.stanford.edu/entries/rawls/)).

**[Design inference]** These are not interchangeable labels for one "good" scalar. They pick out different moral concerns: outcomes, duties, character, relationships, community, compassion, capabilities, and fair agreement. Halo should carry them as competing value dimensions and allow profiles to weight them differently.

---

## 3. Moral psychology: how moral judgment and emotion actually work

**Sentimentalism.** Hume makes moral approval a kind of sentiment rather than a discovery by reason; Adam Smith explains judgment through sympathy and the impartial spectator ([SEP, *Moral Sentimentalism*](https://plato.stanford.edu/entries/moral-sentimentalism/); [SEP, *Adam Smith's Moral and Political Philosophy*](https://plato.stanford.edu/entries/smith-moral-political/)). This supports, but does not prove, the claim that emotions are partly constitutive of moral life.

**Moral emotions.** Guilt, shame, and embarrassment are self-conscious emotions tied to standards; gratitude, elevation (moral beauty), admiration, and pride are positive moral emotions that motivate relationship maintenance, emulation, or self-improvement ([Tangney, Stuewig & Mashek, *Moral Emotions and Moral Behavior*](https://pmc.ncbi.nlm.nih.gov/articles/PMC3083636/); [Haidt & Morris, 2009](https://www.tandfonline.com/doi/full/10.1080/17439760802650519)). Not every negative emotion is equally "moral": disgust and contempt are contested, while anger, guilt, compassion, and elevation have stronger credentials ([Cambridge Handbook of Moral Psychology, ch. 10](https://www.cambridge.org/core/books/cambridge-handbook-of-moral-psychology/moral-emotions/4646BF0B4C990A61C83C126B066FBB64)).

**Intuition and reasoning.** Haidt's social intuitionist model argues that moral judgment is usually a fast, automatic evaluation, with reasoning often following as post-hoc justification and social persuasion ([Haidt, 2001](https://doi.org/10.1037/0033-295X.108.4.814)). Greene's dual-process work associates automatic emotional responses with deontological judgments and slower controlled processes with utilitarian judgments, but this mapping is contested ([SEP, *Moral Psychology: Empirical Approaches*](https://plato.stanford.edu/entries/moral-psych-emp/); [Kahane, 2012](https://onlinelibrary.wiley.com/doi/10.1111/mila.12001)). A review notes weak and inconsistent support for key dual-process predictions ([*Annual Review of Psychology*, 2022](https://www.annualreviews.org/content/journals/10.1146/annurev-psych-072220-104358)); a 2025 critique calls the evidence for the standard dual-process account tenuous ([MDPI, 2025](https://www.mdpi.com/2076-328x/16/1/20)).

**Moral foundations and values.** Moral Foundations Theory proposes intuitive systems such as care/harm, fairness/cheating, loyalty/betrayal, authority/subversion, sanctity/degradation, and later liberty/oppression, and has been used to explain political variation ([Graham et al., 2013](https://www.sciencedirect.com/science/article/pii/B9780124072367000024)). It is heavily criticized: Suhler and Churchland argue its innateness, modularity, and taxonomy are unsupported ([*Journal of Cognitive Neuroscience*, 2011](https://direct.mit.edu/jocn/article-abstract/23/9/2103/5179)); Gray and Keeney find purity concerns hard to distinguish from harm ([*Social Psychological and Personality Science*, 2015](https://journals.sagepub.com/doi/full/10.1177/1948550615592243)). Independently, Schwartz's cross-cultural work identifies ten basic values (power, achievement, hedonism, stimulation, self-direction, universalism, benevolence, tradition, conformity, security) in a circular structure of conflict and compatibility ([Schwartz, 1994](https://spssi.onlinelibrary.wiley.com/doi/10.1111/j.1540-4560.1994.tb01196.x)); a refined 19-value model has broader predictive support ([Schwartz et al., 2017](https://link.springer.com/chapter/10.1007/978-3-319-56352-7_3)).

**Development.** Piaget and Kohlberg describe stage-like development toward principled reasoning; Gilligan argued that Kohlberg's justice orientation missed a care orientation ([SEP, *The Philosophy of Childhood*](https://plato.stanford.edu/entries/childhood); [IEP, *Moral Development*](https://iep.utm.edu/moraldev)). Later reviewers found limited empirical support for strong sex-difference claims ([*Psychological Bulletin*, 2000](https://doi.org/10.1037/0033-2909.126.5.703)).

**Situationism.** Doris and Harman use findings such as Milgram's obedience studies to argue that situations drive behaviour more than robust character traits ([SEP, *Moral Character*](https://plato.stanford.edu/entries/moral-character); [SEP, *Empirical Approaches to Moral Character*](https://plato.stanford.edu/entries/moral-character-empirical)). Virtue ethicists reply that virtues are multi-track dispositions ([SEP, *Virtue Ethics*](https://plato.stanford.edu/entries/ethics-virtue/); [*Journal of Ethics*, 2009](https://link.springer.com/article/10.1007/s10892-009-9054-2)).

**[Design inference]** Halo should treat traits as weak, context-sensitive priors and situations as strong causes. It should treat the six MFT dimensions and Schwartz's values as useful feature ideas, not proven modules. "Morality" is better represented as a set of concerns than as a single essence.

---

## 4. Distinctions a model must not collapse

- **Judgment vs. motivation.** A person can judge an act wrong without being moved to avoid it ([SEP, *Moral Motivation*](https://plato.stanford.edu/entries/moral-motivation/)).
- **Agent-relative vs. agent-neutral reasons; partiality vs. impartiality.** Reasons tied to my commitments or relationships differ from impersonal reasons; care ethics and impartialist theories weight them differently ([SEP, *Deontological Ethics*](https://plato.stanford.edu/entries/ethics-deontological/); [IEP, *Care Ethics*](https://iep.utm.edu/care-ethics/)).
- **Moral luck.** Nagel and Williams show that praise and blame often depend on factors outside control (results, circumstances, constitution); a control principle conflicts with these judgments ([SEP, *Moral Luck*](https://plato.stanford.edu/entries/moral-luck/)).
- **Dirty hands.** Walzer describes agents who do wrong to prevent greater evil and remain morally stained even when justified ([SEP, *The Problem of Dirty Hands*](https://plato.stanford.edu/entries/dirty-hands/)).
- **Moral uncertainty and value pluralism.** There are several irreducible values and reasonable uncertainty over which theory is right; decision procedures under moral uncertainty are themselves debated ([SEP, *Moral Decision-Making Under Uncertainty*](https://plato.stanford.edu/entries/moral-decision-uncertainty/); [SEP, *Value Pluralism*](https://plato.stanford.edu/entries/value-pluralism/)).
- **Supererogation.** Some acts are praiseworthy but not required; a binary "required/forbidden" output loses this category ([SEP, *Supererogation*](https://plato.stanford.edu/entries/supererogation/)).
- **Blame, responsibility, and free will.** Blame practices are contested; whether free will is compatible with determinism, and whether it is needed for responsibility, remains disputed ([SEP, *Blame*](https://plato.stanford.edu/entries/blame/); [SEP, *Moral Responsibility*](https://plato.stanford.edu/entries/moral-responsibility/); [SEP, *Free Will*](https://plato.stanford.edu/entries/freewill/)).
- **Disagreement and toleration.** Deep moral disagreement is a standing condition of plural societies; toleration is conditional acceptance of what one still considers wrong ([SEP, *Moral Disagreement*](https://plato.stanford.edu/entries/disagreement-moral/); [SEP, *Toleration*](https://plato.stanford.edu/entries/toleration/)).

---

## 5. Applied ethics: what this means for designing Halo

Machine ethics distinguishes ethical-impact agents, implicit ethical agents, explicit ethical agents (machines that represent ethical categories and reason about them), and full ethical agents ([Moor, 2006](https://ieeexplore.ieee.org/document/1667948)). Architectural reviews contrast top-down imposition of a theory with bottom-up learning of norms or values ([Wallach, Franklin & Allen, 2007](https://link.springer.com/article/10.1007/s00146-007-0099-0)); values can be embedded in artefacts and agents explicitly ([van de Poel, 2020](https://link.springer.com/article/10.1007/s11023-020-09537-4)). The SEP survey of AI ethics places machine ethics inside this broader field ([SEP, *Ethics of Artificial Intelligence and Robotics*](https://plato.stanford.edu/entries/ethics-ai)).

For alignment, Gabriel argues that the central problem is not finding the one true morality but fair terms of cooperation among people with different moral beliefs ([Gabriel, 2020](https://link.springer.com/article/10.1007/s11023-020-09539-2)). Pluralistic alignment work formalizes presenting a spectrum of views, steering to a chosen perspective, or matching a population ([Sorensen et al., 2024](https://arxiv.org/html/2402.05070)); others warn that preference aggregation hides incommensurable values ([*Beyond Preferences in AI Alignment*, 2024](https://link.springer.com/article/10.1007/s11098-024-02249-w)).

**[Design inference]** Halo is best classified as an *explicit ethical-impact agent at most*: it represents moral emotions and value appraisals but does not deserve the label of a full moral agent. Its purpose is descriptive simulation and measurement, not moral authority.

---

## 6. Design implications for Halo (pre-training hypotheses)

These are testable engineering hypotheses derived from the literature above. None is yet validated as a model of real people.

**H1 — Moral pluralism vector, not a single goodness score.** Represent moral concerns as a vector. Candidate axes: harm/care, fairness/reciprocity, loyalty/community, authority/role-duty, sanctity/purity, liberty/autonomy, plus Schwartz-style achievement, hedonism, security, tradition, and universalism. *Basis:* MFT, its critiques, Schwartz's value circle, and pluralistic alignment. *Test:* profiles should yield distinct emotion patterns for the same event (for example, a loyalty violation evokes anger or remorse in a communal profile, weak response in a universalist one).

**H2 — Separate self-conscious moral emotions with standards-based appraisal.** Do not collapse guilt, shame, embarrassment, remorse, and pride into "negative/positive." In Halo's 28-label space, *remorse* is the nearest output to guilt, *embarrassment* the nearest to shame, and *pride*, *gratitude*, *admiration*, *disapproval*, *anger*, and *caring* carry other moral roles. *Basis:* Tangney et al. and Haidt's moral emotions. *Test:* scenarios about "I broke my own rule and hurt someone" should elevate remorse; "my private flaw was exposed" should elevate embarrassment; "I met my standard" should elevate pride.

**H3 — Traits are weak priors; situations dominate.** Big Five and value weights should adjust sensitivity modestly, with stronger effects in ambiguous situations. *Basis:* situationism plus the empirical weakness of global trait predictions. *Test:* large situation changes should overpower moderate trait changes.

**H4 — Judgment and motivation are separate outputs.** Return both a normative appraisal (does this fit the person's standards?) and action tendencies (approach, withdraw, confront, repair, share). *Basis:* the moral-motivation debate. *Test:* profiles can report high disapproval yet low action tendency under high fear or low agency.

**H5 — A person has a value profile, not a moral type.** Expose explicit weights for concerns, in-group loyalty, and impartiality as persona parameters. *Basis:* care ethics, agent-relative reasons, Schwartz's conflict structure. *Test:* changing loyalty weight must change only the predicted appraisal and felt response, not the core emotion classifier.

**H6 — Descriptive prediction and normative endorsement must be different fields.** `felt_response` says what the simulated person is likely to feel; `value_appraisal` says how it fits that person's standards; `wrongness` or `blame` must be an explicit output tied to a supplied profile, never a hidden universal constant. *Basis:* metaethical disagreement, value pluralism, pluralistic alignment. *Test:* API review must show no global "moral truth" field.

**H7 — Conflict, uncertainty, and dirty hands must be representable.** Allow mixed emotions, confidence intervals, value-conflict flags, and "no clean option" states. A justified harmful act may still produce remorse. *Basis:* Walzer, moral uncertainty, supererogation. *Test:* a trolley-style or whistleblowing scenario can return both relief/approval and remorse at once.

**H8 — Luck and control belong in the responsibility model.** Separate intention, causal control, outcome severity, and social visibility before predicting blame, guilt, or anger. *Basis:* Nagel and Williams on moral luck; crowd-enVENT appraisals of self/other responsibility and control. *Test:* the same outcome with different control must change remorse or anger even when the event text is similar.

**H9 — Supererogation is not obligation.** Track whether an act goes beyond duty so that Halo can predict admiration or gratitude without implying the act was required. *Basis:* SEP supererogation. *Test:* "gave a kidney to a stranger" should raise admiration and elevation-like warmth (admiration/awe proxies here), not lower blame for not doing so.

**H10 — Toleration and measurement bias.** Test profiles across traditions and report that the emotion backbone is trained on English Reddit data. Toleration does not require pretending all views are true; it requires modelling them without a hidden default. *Basis:* toleration and moral disagreement. *Test:* calibration and error rates must be reported by profile and subgroup where labels exist.

**H11 — Versioned value configuration.** Store the ethical/value parameters and model version with every output so simulated drift can be audited. *Basis:* value-loading and value-drift concerns in AI ethics. *Test:* identical inputs and versions must reproduce identical outputs.

**H12 — No single doctrine in the objective.** Halo's loss should train emotion and appraisal prediction; moral evaluation enters only through explicit persona or user-supplied criteria. *Basis:* metaethical pluralism and Gabriel's fair-agreement framing. *Test:* removing persona values must remove normative claims.

---

## 7. Bottom line

The literature supports a **plural, appraisal-rich, context-sensitive** picture of moral emotion and a strong warning against **moral monism** or **trait determinism**. It does not establish that Halo can know what is morally right, nor that any simulated profile matches a real person. Halo's defensible aim is narrower and useful: predict expressed emotion and appraisal from text, then simulate how explicitly configured value profiles and situations shape felt response, conflict, and responsibility.

---

## References

1. SEP — Metaethics: https://plato.stanford.edu/entries/metaethics/
2. SEP — Moral Realism: https://plato.stanford.edu/entries/moral-realism/
3. SEP — Moral Anti-Realism: https://plato.stanford.edu/entries/moral-anti-realism/
4. SEP — Moral Cognitivism vs. Non-Cognitivism: https://plato.stanford.edu/entries/moral-cognitivism/
5. IEP — Ethical Expressivism: https://iep.utm.edu/eth-expr/
6. SEP — Moore's Moral Philosophy: https://plato.stanford.edu/entries/moore-moral/
7. SEP — Hume's Moral Philosophy: https://plato.stanford.edu/entries/hume-moral/
8. Hume — A Treatise of Human Nature, Book 3: https://davidhume.org/texts/t/3/full
9. SEP — Moral Relativism: https://plato.stanford.edu/entries/moral-relativism/
10. SEP — Moral Motivation: https://plato.stanford.edu/entries/moral-motivation/
11. SEP — Consequentialism: https://plato.stanford.edu/entries/consequentialism/
12. SEP — The History of Utilitarianism: https://plato.stanford.edu/entries/utilitarianism-history/
13. Mill — Utilitarianism: https://www.gutenberg.org/ebooks/11224
14. SEP — Deontological Ethics: https://plato.stanford.edu/entries/ethics-deontological/
15. SEP — Kant's Moral Philosophy: https://plato.stanford.edu/entries/kant-moral/
16. SEP — Virtue Ethics: https://plato.stanford.edu/entries/ethics-virtue/
17. SEP — Aristotle's Ethics: https://plato.stanford.edu/entries/aristotle-ethics/
18. SEP — Chinese Ethics: https://plato.stanford.edu/entries/ethics-chinese/
19. SEP — Daoism: https://plato.stanford.edu/entries/daoism/
20. IEP — Care Ethics: https://iep.utm.edu/care-ethics/
21. SEP — African Ethics: https://plato.stanford.edu/entries/african-ethics/
22. Molefe — Ubuntu Ethics: https://onlinelibrary.wiley.com/doi/full/10.1002/9781444367072.wbiee936
23. SEP — Ethics in Indian Buddhism: https://plato.stanford.edu/entries/ethics-indian-buddhism/
24. SEP — The Natural Law Tradition in Ethics: https://plato.stanford.edu/entries/natural-law-ethics/
25. SEP — The Capability Approach: https://plato.stanford.edu/entries/capability-approach/
26. SEP — Contractarianism: https://plato.stanford.edu/entries/contractarianism/
27. SEP — Contractualism: https://plato.stanford.edu/entries/contractualism/
28. SEP — John Rawls: https://plato.stanford.edu/entries/rawls/
29. SEP — Moral Sentimentalism: https://plato.stanford.edu/entries/moral-sentimentalism/
30. SEP — Adam Smith's Moral and Political Philosophy: https://plato.stanford.edu/entries/smith-moral-political/
31. Tangney, Stuewig & Mashek — Moral Emotions and Moral Behavior: https://pmc.ncbi.nlm.nih.gov/articles/PMC3083636/
32. Haidt & Morris — Elevation, gratitude, admiration: https://www.tandfonline.com/doi/full/10.1080/17439760802650519
33. Cambridge Handbook of Moral Psychology — Moral Emotions: https://www.cambridge.org/core/books/cambridge-handbook-of-moral-psychology/moral-emotions/4646BF0B4C990A61C83C126B066FBB64
34. Haidt — The Emotional Dog and Its Rational Tail: https://doi.org/10.1037/0033-295X.108.4.814
35. SEP — Moral Psychology: Empirical Approaches: https://plato.stanford.edu/entries/moral-psych-emp/
36. Kahane — On the Wrong Track: https://onlinelibrary.wiley.com/doi/10.1111/mila.12001
37. Annual Review of Psychology — Moral Judgments: https://www.annualreviews.org/content/journals/10.1146/annurev-psych-072220-104358
38. MDPI — Critique of Dual-Process Account: https://www.mdpi.com/2076-328x/16/1/20
39. Graham et al. — Moral Foundations Theory: https://www.sciencedirect.com/science/article/pii/B9780124072367000024
40. Suhler & Churchland — Challenges for Moral Foundations Theory: https://direct.mit.edu/jocn/article-abstract/23/9/2103/5179
41. Gray & Keeney — Disconfirming Moral Foundations Theory: https://journals.sagepub.com/doi/full/10.1177/1948550615592243
42. Schwartz — Are There Universal Aspects in Human Values?: https://spssi.onlinelibrary.wiley.com/doi/10.1111/j.1540-4560.1994.tb01196.x
43. Schwartz et al. — The Refined Theory of Basic Values: https://link.springer.com/chapter/10.1007/978-3-319-56352-7_3
44. SEP — The Philosophy of Childhood: https://plato.stanford.edu/entries/childhood
45. IEP — Moral Development: https://iep.utm.edu/moraldev
46. Psychological Bulletin — Gilligan's theory review: https://doi.org/10.1037/0033-2909.126.5.703
47. SEP — Moral Character: https://plato.stanford.edu/entries/moral-character
48. SEP — Empirical Approaches to Moral Character: https://plato.stanford.edu/entries/moral-character-empirical
49. Journal of Ethics — Situationism Debate: https://link.springer.com/article/10.1007/s10892-009-9054-2
50. SEP — Moral Luck: https://plato.stanford.edu/entries/moral-luck/
51. SEP — The Problem of Dirty Hands: https://plato.stanford.edu/entries/dirty-hands/
52. SEP — Moral Decision-Making Under Uncertainty: https://plato.stanford.edu/entries/moral-decision-uncertainty/
53. SEP — Value Pluralism: https://plato.stanford.edu/entries/value-pluralism/
54. SEP — Supererogation: https://plato.stanford.edu/entries/supererogation/
55. SEP — Blame: https://plato.stanford.edu/entries/blame/
56. SEP — Moral Responsibility: https://plato.stanford.edu/entries/moral-responsibility/
57. SEP — Free Will: https://plato.stanford.edu/entries/freewill/
58. SEP — Moral Disagreement: https://plato.stanford.edu/entries/disagreement-moral/
59. SEP — Toleration: https://plato.stanford.edu/entries/toleration/
60. Moor — The Nature, Importance, and Difficulty of Machine Ethics: https://ieeexplore.ieee.org/document/1667948
61. Wallach, Franklin & Allen — Machine Morality: https://link.springer.com/article/10.1007/s00146-007-0099-0
62. van de Poel — Embedding Values in AI Systems: https://link.springer.com/article/10.1007/s11023-020-09537-4
63. SEP — Ethics of Artificial Intelligence and Robotics: https://plato.stanford.edu/entries/ethics-ai
64. Gabriel — Artificial Intelligence, Values, and Alignment: https://link.springer.com/article/10.1007/s11023-020-09539-2
65. Sorensen et al. — A Roadmap to Pluralistic Alignment: https://arxiv.org/html/2402.05070
66. Beyond Preferences in AI Alignment: https://link.springer.com/article/10.1007/s11098-024-02249-w
