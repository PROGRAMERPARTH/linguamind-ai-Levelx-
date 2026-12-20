# Original workflow analysis

This product was informed only by publicly observable language-learning patterns: short onboarding, a guided course path, varied exercise formats, daily goals, streaks, rewards, review queues, and optional league-style comparisons. It does not use Duolingo source code, API behaviour, brand names, mascot, lesson text, visual assets, or illustrations.

The public reference set included Duolingo’s descriptions of its [learning workflow and gamification](https://blog.duolingo.com/duolingo-101-how-to-learn-a-language-on-duolingo/), [leaderboards](https://blog.duolingo.com/duolingo-leagues-leaderboards/), and [practice choices](https://blog.duolingo.com/ways-to-practice-in-duolingo/). The analysis deliberately abstracts patterns rather than reproducing their exact presentation or rules.

| Observable pattern | Original LINGUAMIND implementation | Improvement |
| --- | --- | --- |
| Guided onboarding | Goal, level, language, and daily-goal preferences | Plan explains the first recommended concept |
| Sequential learning path | Curated prerequisite graph and unit ordering | Shows why a prerequisite is suggested |
| Quick exercises and rewards | Transactional attempts, XP, optional hearts | Wrong answers become retrievable learning records |
| Review/reminders | SM-2 vocabulary records | Shows due date and estimated retention transparently |
| Speaking/conversation practice | Consent-led pronunciation and scenario tutor | Clearly labels approximation vs phonetic analysis |

The central original behaviour is mistake memory: incorrect answers are classified against curated concepts, accumulated per learner, and surfaced as targeted practice. Difficulty is initially rules-based and explained in plain language; no untrained model is presented as intelligent prediction.
