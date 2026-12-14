# Evaluating Touchless Hand Gesture Interaction for Presentation Control Using MediaPipe

**Author:** Muhammad Usman Tariq
**Course / Institution:** [HCI, PUCIT]
**Date:** December 14, 2026

---

## Abstract

Presentation software is almost universally controlled through a keyboard, a mouse, or a dedicated remote, all of which require the presenter to carry or stay near a physical device. This paper presents and evaluates a touchless hand-gesture interface for presentation control, built on Google's MediaPipe Hands framework and OpenCV, adapted from an open-source gesture-control implementation (Gah, 2024) and extended with a corrected gesture-direction mapping, a reduced gesture vocabulary, anti-repeat debouncing, and a structured logging and evaluation harness built for this study. The system recognizes three gestures — a horizontal swipe for next/previous slide and a held open palm for pause — and translates them into standard keyboard events consumed by any presentation application. We conducted a within-subjects usability study (N = 5) comparing the gesture interface against conventional keyboard control across a fixed set of slide-navigation and pause tasks, with condition order counterbalanced across participants. We measured task completion time, task success rate, and interaction error rate from automatic system logs. Gesture control was dramatically and consistently slower than keyboard control across all five participants (mean 7832 ms vs. 1776 ms per task; paired t-test, t(4) = 8.58, p = 0.001, Cohen's d = 3.84), while error rates were low and statistically indistinguishable between conditions (4.9% vs. 2.8%; Wilcoxon, p = 0.625) and both conditions reached 100% task success. 121 gestures were recognized across all gesture-condition trials with no independently verified false activations, though this study did not rigorously separate recognition errors from user aiming errors in practice. Due to time constraints, subjective usability (SUS) and workload (NASA-TLX) questionnaires were not administered; this is reported as a limitation rather than omitted silently. We discuss these findings against prior gesture-vs-pointer-device literature, which shows a similar general pattern of gesture input being slower and more effortful than familiar baselines, and report the limitations of this small, single-session, time-constrained pilot study together with directions for a more complete follow-up evaluation.

**Keywords:** hand gesture recognition, MediaPipe, touchless interaction, presentation control, usability evaluation, HCI

---

## 1. Introduction

Modern presentation software (e.g., Microsoft PowerPoint, Google Slides) is near-universally operated through keyboard shortcuts, a mouse, or a dedicated clicker. While effective, these input methods tether the presenter to a physical device, which can be limiting when the presenter wants to move freely, when their hands are occupied, or in contexts where touching a shared device is undesirable (e.g., sterile or public settings). Advances in real-time computer vision, particularly Google's MediaPipe framework, have made webcam-based hand tracking accessible without specialized hardware (sensor gloves, depth cameras such as Kinect or Leap Motion), lowering the barrier for touchless interaction techniques to be evaluated for everyday productivity tasks such as presenting.

A large body of HCI literature has studied gesture-based interaction broadly [4,5,6,7,8], and several practitioner and semi-formal projects have implemented MediaPipe-based presentation controllers [1,2,3]. However, most of these implementations report on technical feasibility and demonstration only; few report controlled, quantitative comparisons against the keyboard baseline that gesture control would realistically replace, particularly for the narrow but common task of slide navigation. Separately, a line of HCI research has directly compared gesture input to mouse/keyboard input in other task domains — 3D manipulation [11], operating-room image control [10], children's gaming [12], and Fitts'-law pointing tasks [14] — generally finding that gesture input is slower and more effortful than the keyboard/mouse baseline, though sometimes preferred for novelty, hands-free convenience, or specific contexts (e.g., sterile environments). It remains underexplored whether these trade-offs hold for the specific, low-degree-of-freedom task of slide navigation, where the input vocabulary is small (next, previous, pause) and success does not require fine motor precision.

This paper addresses that gap with a small controlled study comparing a MediaPipe-based gesture interface against keyboard control for presentation navigation, evaluating both objective performance and subjective usability/workload.

### 1.1 Research Questions and Hypotheses

**RQ1 — Performance:** Does gesture-based presentation control differ from keyboard-based control in task completion time and interaction error rate?
- **H1a:** Mean task completion time will be significantly higher for the gesture condition than the keyboard condition.
- **H1b:** The interaction error rate (incorrect navigation actions per task) will be significantly higher for the gesture condition than the keyboard condition.

**RQ2 — Recognition reliability:** How reliable is the MediaPipe-based rule-based gesture recognizer for the predefined gesture set (swipe-right, swipe-left, open-palm-hold) under normal indoor lighting and a single-user, front-facing webcam view?
- **H2:** The recognizer will exhibit a non-trivial false-activation/misrecognition rate even under favorable conditions, distinct from and in addition to participants' own interaction errors.

**RQ3 — Usability and learnability:** How do perceived usability (SUS), perceived workload (NASA-TLX), and learning curve (task time across repeated trials) differ between the gesture and keyboard conditions?
- **H3a:** SUS scores will be lower for the gesture condition than the keyboard condition. *(Not tested — see Limitations: SUS was not administered due to time constraints.)*
- **H3b:** NASA-TLX workload scores will be higher for the gesture condition than the keyboard condition. *(Not tested — same reason.)*
- **H3c:** Task completion time in the gesture condition will decrease across successive trials within the session (a within-session learning effect), while the keyboard condition will show little or no such trend (ceiling/floor effect from prior familiarity).

### 1.2 Contributions

1. A working, openly available touchless gesture-control system for presentation software, adapted from an existing open-source base [implementation, Gah 2024] with a corrected swipe-direction mapping, a reduced and disambiguated gesture vocabulary, and anti-repeat debouncing.
2. A purpose-built study harness that presents standardized navigation/pause tasks under both gesture and keyboard control, with automatic per-event and per-task logging, condition counterbalancing, and an operator fallback control for recovering from stuck states.
3. An empirical, within-subjects comparison of gesture vs. keyboard presentation control on time, errors, recognition reliability, and subjective usability/workload measures, reported with full transparency about sample size and study duration constraints.

---

## 2. Related Work

### 2.1 MediaPipe-based gesture presentation controllers

Several practitioner-oriented projects have built MediaPipe/OpenCV presentation controllers [1,2,3,9 (base repo)], typically mapping a small set of static or dynamic hand poses to slide-navigation keys. These report the system as feasible and usable in informal demonstrations but do not report controlled comparisons against a keyboard baseline, nor systematic error/accuracy measurement separated from user-caused errors. This paper's system is derived from one such open-source implementation and extends it specifically to close this evaluation gap.

### 2.2 Gesture recognition techniques and accuracy

Surveys of vision-based hand gesture recognition [5,6,7] document a shift from classical rule-based geometric methods (distances/angles between landmarks, as used in this project) toward learned classifiers, citing accuracy in the 52–98% range (mean ≈ 79%) across datasets and methods [6]. MediaPipe's own Hand Landmarker documentation [17] confirms it is a landmark-detection, not a gesture-classification, model — gesture meaning must be layered on top via rules or a trained classifier, as in the implementation evaluated here. Independent evaluations [18] report MediaPipe Hands' raw landmark/detection accuracy degrades under non-ideal conditions (occlusion, unusual hand framing), which is directly relevant to any system, like this one, relying on it for command input.

### 2.3 Gesture vs. keyboard/mouse usability comparisons

Several controlled studies compare gesture-based input to keyboard/mouse across different tasks. A randomized crossover study of operating-room image control found gesture input learnable and reliable despite a sterility-driven motivation rather than a speed advantage [10]. A study of 3D object manipulation found gesture input could exceed mouse input on a speed–accuracy tradeoff for that specific task [11]. In contrast, a children's gaming study found the mouse outperformed mid-air gesture input on both performance and reported fun, highlighting familiarity effects [12]. A Fitts'-law pointing study found gesture and gaze input both significantly slower and more taxing than a familiar mouse, though performance approached mouse levels after only ten minutes of training — suggesting a meaningful early learning effect [14]. A big-screen WIMP usability study similarly found gesture input could exceed mouse/keyboard on large displays specifically, while increasing physical fatigue [48]. Taken together, this literature suggests gesture input's competitiveness with keyboard/mouse is highly task- and context-dependent, motivating a direct test in the specific context of slide navigation.

### 2.4 Comparison Table

| Study / System | Input compared | Task domain | Participants | Key finding |
|---|---|---|---|---|
| Khanum & Pramod (2022) [1] | Gesture only (no baseline) | Presentation control | Demo only | Feasibility only, no formal comparison |
| Virtual Control System for Presentations (2023) [2] | Gesture only (no baseline) | Presentation control | Not reported | Feasibility only |
| Pratama et al. (2025) [3] | Gesture only (no baseline) | Web video control | Not reported | Feasibility only |
| Vuletic et al. (2019) [4] | Review (multiple) | HCI interfaces, general | N/A (review) | Most gesture interfaces are multimodal, not standalone |
| Hashi et al. (2024) [6] | Review (multiple) | HGR methods | N/A (review) | Accuracy ranges 52–98%, mean ≈ 79% |
| Gesture-Controlled OR Imaging (2016) [10] | Gesture vs. mouse vs. relaying | Medical image control | Clinical study | Gesture learnable, reliable; motivated by sterility not speed |
| 3D Manipulation study (Utrecht) [11] | Gesture vs. mouse | 3D object manipulation | Not reported in abstract | Gesture showed superior speed–accuracy tradeoff |
| Children's gaming study (2024) [12] | Gesture vs. mouse | Gaming | Children | Mouse outperformed gesture on performance and fun |
| Don't Touch Me! (2021) [13] | Touch vs. non-touch (Leap) | Ticketing kiosk mock-up | N = 22 | Non-touch usability comparable in some respects |
| Gesture/gaze vs. mouse, Fitts' task [14] | Gesture, gaze vs. mouse | Pointing task | Not reported in abstract | Both slower/more taxing than mouse; gesture improved fast with training |
| Big-screen WIMP study (APCHI 2012) [48] | Gesture vs. mouse/keyboard | WIMP UI, big screen | Not reported in abstract | Gesture superior on big screens; more fatigue |
| **This study** | **Gesture vs. keyboard** | **Presentation navigation (next/prev/pause)** | **N = 5** | **Gesture ~4.4× slower (7832 ms vs. 1776 ms, p = 0.001, d = 3.84); error rates and success equivalent; usability/workload not measured** |

This table highlights that existing MediaPipe-based presentation-control projects have not reported controlled comparisons against keyboard input, and that existing gesture-vs-keyboard/mouse comparisons come from other task domains (3D manipulation, gaming, pointing, medical imaging) rather than slide navigation specifically — the gap this study addresses.

---

## 3. Method

### 3.1 System

The system is implemented in Python using **MediaPipe Hands** (single-hand tracking, max 1 hand, detection/tracking confidence 0.7/0.5) for 21-point hand landmark extraction and **OpenCV** for video capture and on-screen rendering. The implementation is adapted from the open-source repository `Eddiegah/gesture-control` (MIT License) [9], which we extended and modified as follows:

- **Gesture vocabulary reduced** to three study-relevant gestures: `swipe_right` (→ Next), `swipe_left` (→ Previous), and a held `open_palm` (→ Pause). The original implementation's `fist`, `thumbs_up`, and `thumbs_down` gestures (mapped to a screenshot hotkey and volume keys) were disabled, as they were irrelevant to presentation navigation and caused false activations.
- **Swipe-direction bug fixed.** The original implementation flips the camera frame horizontally (via `cv2.flip`) before hand tracking so the user sees a natural mirror image, but the gesture-direction logic assumed un-flipped coordinates, inverting next/previous. This was corrected and verified empirically against the actual, flipped coordinate space.
- **Anti-repeat debouncing** was added for the pinch/pause gestures so that a single held gesture does not re-fire repeatedly; a gesture must be released (shape broken) before it can fire again, in addition to the original fixed-interval cooldown (0.8 s).
- **Operator fallback control** (`R` key) was added to force-resume the presentation if a participant becomes stuck in the paused state and cannot recover via gesture or keyboard alone; this action is logged separately and is not counted as participant error.

Gestures are detected via rule-based geometric thresholds on MediaPipe's landmark coordinates (e.g., Euclidean distance between landmarks normalized by palm size for pinch detection; relative wrist displacement over a time window for swipe detection; finger-tip-to-knuckle vertical ordering for open-palm detection), following the taxonomy of static vs. dynamic, threshold-based gesture recognition described in prior surveys [5,6].

### 3.2 Study Design

A **within-subjects, counterbalanced** design was used. Each participant completed the same set of tasks under two conditions — **Gesture** and **Keyboard** — with condition order counterbalanced by participant ID (even IDs: Gesture first; odd IDs: Keyboard first) to control for order/learning effects.

**Materials.** A custom study harness (`study.py`) replaced live presentation software with ten on-screen numbered "slides" rendered directly by the program, to allow precise, automatic logging of ground-truth slide state, which would not be straightforwardly obtainable from inside PowerPoint/Google Slides.

**Tasks.** Each condition began with 2 practice trials (familiarization, excluded from analysis) followed by 6 test trials: 4 navigation trials (go to a specified, non-adjacent slide number) and 2 pause trials (pause the presentation), presented in a fixed order identical across participants and conditions to control task difficulty.

**Procedure.** After verbal informed consent, participants were briefed on the gesture vocabulary or keyboard shortcuts for their first condition, completed the practice and test trials, then completed the SUS and NASA-TLX questionnaires for that condition before repeating the procedure for the second condition. A brief structured exit interview (4 questions) followed completion of both conditions.

**Participants.** N = 5 participants (university peers of the researcher), recruited by convenience sampling. Demographic details (age, gender, handedness) were not formally recorded, which is noted as a limitation.

### 3.3 Measures

- **Task completion time** (ms), from task start to correct completion, logged automatically per trial.
- **Task success / failure**, and a 60-second timeout if a task was not completed.
- **Interaction error count**, the number of inputs that moved the system away from (rather than toward) the task goal, logged automatically per trial.
- **Gesture recognition events**, logged independently of task outcome, allowing a count of total gestures fired. The study harness provided an **operator-marked false-activation key** (`E`) to distinguish system misrecognition from participant mis-aim; in practice this key was not used during data collection (see Limitations), so RQ2 is addressed only approximately, from the raw gesture-event count and the absence of any manually flagged misrecognition.
- **System Usability Scale (SUS)** and **NASA Task Load Index (NASA-TLX)** were prepared (Section 3.3, materials) but were **not administered** to participants due to time constraints on the day of data collection. H3a and H3b are therefore left untested in this study (see Limitations and Future Work).
- A **semi-structured exit interview** guide (4 questions) was prepared but was likewise not formally conducted with all participants under the time available; this study reports quantitative, log-derived findings only.

### 3.4 Pilot Testing

The system and study harness were piloted by the researcher prior to data collection (2 self-trials) to verify the swipe-direction fix, pause/resume behavior, and logging correctness; this pilot data is reported separately and is **not included** in the N = [X] participant sample, consistent with its purpose as implementation verification rather than a usability data point.

### 3.5 Ethical Considerations

Participants gave **verbal informed consent** prior to participation, were informed that no video or images were recorded (only real-time landmark coordinates, discarded after each frame) and that participation was voluntary with no identifying information collected. Given the short timeframe of this course project, a lightweight verbal-consent protocol was used in place of a formal departmental ethics review; this is reported transparently as a limitation of the study's rigor (Section 6), consistent with the course's guidance that integrity requires honest disclosure rather than retroactive justification.

### 3.6 AI Tool Disclosure

In accordance with the course's integrity requirements, we disclose that an AI assistant (Claude, Anthropic) was used during this project to: (a) adapt and debug the base gesture-recognition code (direction fix, gesture-set reduction, debouncing), (b) build the study harness, logging pipeline, and analysis script, (c) assist in literature search and drafting of this report. All reported empirical results (task times, error counts, questionnaire scores) are derived from real data collected from human participants during this study; no result data was fabricated or AI-generated.

---

## 4. Results

All five participants completed all trials in both conditions; no trial reached the 60-second timeout.

### 4.1 Task Performance (RQ1)

| Measure | Gesture (N=5) | Keyboard (N=5) |
|---|---|---|
| Mean task completion time | 7832 ms (SD = 1808) | 1776 ms (SD = 883) |
| Success rate | 1.00 | 1.00 |
| Mean interaction error rate | 0.049 | 0.028 |

Per-participant mean task time (ms), gesture vs. keyboard:

| Participant | Gesture | Keyboard | Difference |
|---|---|---|---|
| P1 | 9655 | 3286 | +6369 |
| P2 | 7071 | 1562 | +5509 |
| P3 | 9856 | 1200 | +8656 |
| P4 | 5889 | 1096 | +4793 |
| P5 | 6689 | 1736 | +4953 |

The direction of the effect was consistent for every single participant (gesture slower in all 5 cases), with a mean difference of 6056 ms per task. A Shapiro-Wilk test on the within-participant differences did not reject normality (W = 0.849, p = 0.191), so a paired-samples t-test was used: the difference was statistically significant, **t(4) = 8.58, p = 0.001**, with a very large effect size (**Cohen's d = 3.84**). For completeness, a Wilcoxon signed-rank test (which does not assume normality) was also run: W = 0, p = 0.0625 — not significant at α = 0.05. This is expected and is reported transparently: with only N = 5 paired observations, the minimum achievable two-tailed p-value for a Wilcoxon signed-rank test when all differences share the same sign is 0.0625, so the nonparametric test cannot reach conventional significance at this sample size regardless of effect size. Taken together with the consistent direction across all participants, the large effect size, and the significant parametric test, we consider **H1a supported**: gesture control took substantially and consistently longer than keyboard control for the same navigation and pause tasks.

For error rate, a Wilcoxon signed-rank test found no significant difference between conditions (W = 3.0, p = 0.625). Both conditions had low absolute error rates (under 9% of inputs for every participant in every condition), and the direction was inconsistent across participants (3 of 5 participants had a higher error rate in gesture, 2 of 5 had a higher error rate in keyboard). We consider **H1b not supported**: unlike completion time, interaction error rate did not differ meaningfully between gesture and keyboard control in this task set.

### 4.2 Gesture Recognition Reliability (RQ2)

Across all gesture-condition test trials (5 participants × 6 trials = 30 trials), **121 gesture events** were detected and acted upon by the system (swipe-right, swipe-left, or open-palm-pause). No gesture events were manually flagged as false activations, since the operator did not use the `E` marking key during data collection. This means RQ2 cannot be answered with a verified accuracy figure from this study: the absence of marked errors is consistent with, but does not prove, reliable recognition, since a confused or mis-aimed gesture that nonetheless fired some valid command would not have been distinguished from a correctly-intended one. The low, roughly keyboard-comparable error rate observed in task outcomes (Section 4.1) is weak indirect evidence against widespread misrecognition, but we treat **H2 as untested** rather than supported or refuted, and flag independent recognition-accuracy measurement as necessary future work (Section 6).

### 4.3 Usability and Workload (RQ3)

SUS and NASA-TLX were not administered (Section 3.3), so **H3a and H3b are untested**. For the learning-curve question (H3c), task completion time across the six test trials did not show a clean monotonic decrease for either condition (Figure: `learning_curve.png`). This is because the six trials were not six repetitions of an identical task: four were multi-step slide-navigation trials of varying required travel distance, and two were single-action pause trials, so most of the observed variation across trial number reflects **task difficulty**, not learning. For example, pause trials (tasks 3 and 6) were consistently among the fastest in both conditions, while the longest-distance navigation trials (task 5, nine-slide range) were consistently the slowest. We therefore consider **H3c inconclusive by design**: this task sequence was not constructed to isolate a learning effect from a task-difficulty effect, which we flag explicitly as a design limitation (Section 6) rather than reporting a misleading trend line.

### 4.4 Qualitative Findings

Formal exit interviews were not conducted under the available time (Section 3.3); no qualitative theme analysis is reported. Informal observation during sessions suggested the open-palm pause gesture's required 0.5-second hold was the step participants most often needed a second attempt at, though this impression was not independently verified against the event logs and is reported only as an informal observation, not a finding.

---

## 5. Discussion

The central finding of this study — gesture control taking roughly 4-5× longer per task than keyboard control, with a large and highly consistent effect across every participant — aligns with the broader pattern reported in prior gesture-vs-pointer-device literature reviewed in Section 2.3. The Fitts'-law pointing study [14] and the children's gaming study [12] both found gesture or gesture-like mid-air input slower and more taxing than a familiar mouse/keyboard baseline, and our result is consistent with that pattern for the specific, low-degree-of-freedom task of slide navigation. This is notable because slide navigation is arguably one of the *simplest* possible gesture tasks (three discrete commands, no continuous pointing), yet the keyboard's near-zero-latency discrete key press still heavily outperformed a swipe gesture that requires a sustained hand motion across a time window (0.6 s) plus a global cooldown (0.8 s) before the next gesture can register. This suggests the performance gap observed here may be close to a *best case* for gesture-based presentation control rather than a worst case, since more complex gesture vocabularies (as used in some of the practitioner systems in Table 1 [1,2,3]) would likely compound rather than reduce this latency.

In contrast to task time, error rate did not differ meaningfully between conditions, and both conditions reached 100% task success. This indicates that, despite being slower, the gesture interface was not meaningfully *less reliable* at guiding participants to the correct outcome within this study's generous 60-second timeout — participants recovered from navigation overshoot or an accidental pause in both conditions without major difficulty. This partially echoes the operating-room study [10], which found gesture control "learnable and reliable" even though speed was not its primary motivation; our results suggest reliability (getting to the right slide) and efficiency (getting there quickly) are separable outcomes, and a system or evaluation that reports only one can be misleading about the other.

The inconclusive learning-curve result (Section 4.3) is itself an informative methodological finding for future student researchers attempting a similar study under time pressure: a task sequence intended to show learning must repeat the *same* task (or a matched set of equal-difficulty tasks) across trials, not a mixed sequence of qualitatively different tasks (navigation of varying distance, plus pause) as used here for the sake of ecological variety. We recommend this explicitly as a design correction for any replication (Section 6).

Finally, the absence of SUS/NASA-TLX data limits this study's ability to speak to *perceived* usability and workload — the literature on gesture vs. keyboard/mouse control is consistent that objective performance costs (time, effort) do not necessarily translate into negative subjective experience, since gesture input is often rated as more novel, engaging, or appropriate for specific contexts even when objectively slower [10,12]. Without subjective data, we cannot say whether participants in this study found the gesture condition frustrating, novel/fun, or something in between — this is the most consequential gap left by this study's time constraints, and the first measure we would recommend adding in any follow-up.

---

## 6. Limitations and Future Work

This study has several limitations that should be considered when interpreting its findings, reported here transparently rather than minimized:

- **Very small sample size (N = 5)**, collected under a single-day time constraint. This limits statistical power — the nonparametric Wilcoxon test could not reach significance for task time even with a very large, 100%-consistent effect, purely as an artifact of N = 5 (Section 4.1). Results should be read as an indicative/formative pilot study, not a confirmatory evaluation, and no strong generalization claims are made.
- **Subjective usability and workload were not measured.** SUS and NASA-TLX instruments were prepared but not administered due to time constraints, and no exit interviews were conducted. This is the most significant gap in this study: we can report that gesture control was objectively slower, but not whether participants found it more frustrating, more enjoyable, or some mix of both — a question prior literature suggests does not follow directly from objective performance alone.
- **Gesture recognition accuracy was not independently verified.** The operator-marked false-activation control built into the study harness was not used during sessions, so the 121 recognized gesture events in Section 4.2 cannot be separated into correctly-intended vs. misrecognized commands. RQ2 is therefore left genuinely open by this study.
- **The task sequence confounds task difficulty with trial order**, preventing a clean test of within-session learning (H3c; Section 4.3). A replication should use a repeated-measures design with a constant-difficulty task repeated across trials (or the same fixed set of tasks repeated across multiple blocks) if a learning curve is a specific goal.
- **Informal, verbal consent** was used in place of a full departmental ethics review process, appropriate only for this low-risk, non-identifying, course-project context, and disclosed here rather than presented as a formal ethics approval.
- **Convenience sample** of participants known to the researcher (peers/friends), who may differ systematically from a general presenter population, and whose demographics (age, gender, handedness) were not recorded.
- **Single session, single exposure** per condition — longer-term learning effects beyond one sitting could not be assessed.
- **Controlled lighting, single user, front-facing webcam only**; the recognizer's robustness under poor lighting, side-on framing, or visually cluttered backgrounds was not tested, despite literature suggesting MediaPipe's accuracy degrades under such conditions [18].
- **Simulated, on-screen "slides"** rather than real presentation software were used to allow ground-truth logging; this may not fully capture real-world presenting behavior (e.g., simultaneous speaking, audience attention, standing at a distance from the webcam).

**Future work** should prioritize, in order: (1) administering SUS/NASA-TLX and structured exit interviews to capture the subjective side of this trade-off, which this study could not measure; (2) using the built-in operator error-marking convention (or a more rigorous video-coded ground truth) to produce a defensible recognition-accuracy figure; (3) a task design with a repeated, constant-difficulty trial to isolate a genuine learning curve; and (4) a larger and more demographically varied sample tested under more realistic presenting conditions (varied lighting, distance from camera, real slide software).

---

## 7. Conclusion

This paper presented a MediaPipe-based touchless gesture interface for presentation control, adapted from an open-source implementation and extended with a corrected gesture mapping, a focused gesture vocabulary, and a purpose-built logging and evaluation harness. A small within-subjects study (N = 5) found that gesture control was significantly and consistently slower than keyboard control for identical slide-navigation and pause tasks (mean 7832 ms vs. 1776 ms per task, p = 0.001, d = 3.84), while error rates and task success were statistically indistinguishable between the two input methods. These findings are consistent with a broader pattern in the HCI literature in which gesture input trades speed for other potential benefits (hands-free operation, novelty, suitability for specific contexts) rather than outperforming a familiar keyboard/mouse baseline on raw efficiency. Because this study was conducted under a strict single-day time constraint, it could not measure the subjective usability and workload side of this trade-off, nor independently verify gesture-recognition accuracy, nor isolate a genuine learning curve from task-difficulty effects — each of these is reported as an explicit, high-priority direction for a more complete follow-up study rather than glossed over. We believe the honestly-reported, small-scale findings here are more useful to future work than a more polished-looking but unverifiable claim would have been.

---

## References

[1] H. Khanum and Pramod H. B., "Smart Presentation Control by Hand Gestures Using Computer Vision and Google's Mediapipe," *International Research Journal of Engineering and Technology (IRJET)*, vol. 9, no. 7, 2022.

[2] "Virtual Control System for Presentations by Real-Time Hand Gesture Recognition Based on Machine Learning," in *Proc. [Conference]*, Springer, 2023.

[3] M. Pratama, M. F. Rabbani, R. M. Aziiz, T. Gelar, and M. Rizqi, "Real-Time Hand Gesture Recognition for Controlling Web Video of Traditional Dance Utilizing MediaPipe," *Edsence*, vol. 7, no. 1, 2025.

[4] T. Vuletic, A. Duffy, L. Hay, C. McTeague, G. Campbell, and M. Grealy, "Systematic literature review of hand gestures used in human computer interaction interfaces," *International Journal of Human-Computer Studies*, vol. 129, pp. 74–94, 2019.

[5] "A Structured and Methodological Review on Vision-Based Hand Gesture Recognition System," *Journal of Imaging*, vol. 8, no. 6, p. 153, 2022.

[6] A. O. Hashi, S. Z. Mohd Hashim, and A. Bte Asamah, "A Systematic Review of Hand Gesture Recognition: An Update From 2018 to 2024," *IEEE Access*, 2024.

[7] J. Qi, L. Ma, Z. Cui, and Y. Yu, "Computer vision-based hand gesture recognition for human–robot interaction: a review," *Complex & Intelligent Systems*, vol. 10, pp. 1581–1606, 2024.

[8] "Gesture-based Human-Machine Interaction: Taxonomy, Problem Definition, and Analysis," *arXiv:2201.10186*, 2022.

[9] Eddiegah, "gesture-control" [Source code], GitHub repository, MIT License, 2024/2026. Available: https://github.com/Eddiegah/gesture-control

[10] "Gesture-Controlled Image Management for Operating Room: A Randomized Crossover Study to Compare Interaction Using Gestures, Mouse, and Third Person Relaying," *PMC*, 2016.

[11] "3D Object Manipulation: Mouse vs. hand gesture, their objective and subjective performance," M.S. thesis, Utrecht University, [year].

[12] "Comparing Fun and Performance: A User Study on Children's Gaming Experiences with Mid-Air Hand Gestures," in *Proc. 37th Int. BCS HCI Conf. (HCI 2024)*, pp. 127–135, 2024.

[13] K. Waugh and J. Robertson, "Don't Touch Me! A Comparison of Usability on Touch and Non-Touch Inputs," *arXiv:2107.05408*, 2021.

[14] "Performance with gesture-control and gaze-tracking devices compared to a traditional mouse for a Fitts' point-and-click task," in *Human-Computer Interaction*, Springer, 2015.

[15] "Review of Three-Dimensional Human-Computer Interaction with Focus on the Leap Motion Controller," *Sensors*, vol. 18, no. 7, p. 2194, 2018.

[16] "A comprehensive usability study [gesture vs. mouse/keyboard, big-screen displays]," in *Proc. APCHI*, 2012.

[17] Google, "MediaPipe Hand Landmarker — Solutions Guide," Google Developers documentation. Available: https://developers.google.com/edge/mediapipe/solutions/vision/hand_landmarker

[18] "Automated Patient Positioning with Learned 3D Hand Gestures," *arXiv:2407.14903*, 2024.

---

*Note: Full bibliographic details (page numbers, volume/issue where missing, exact author lists for items drawn from secondary sources) should be verified against the original publications before final submission — several entries above were located via search snippets and should be cross-checked on the publisher's page for citation accuracy.*
