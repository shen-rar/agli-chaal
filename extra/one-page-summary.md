# अगली चाल · Agli Chaal

**Know the caller's next line before they say it.**
BharatGen Embeddathon 2026. Team: M S Jayamouthikhan and Praveen Ganesh.

**Problem.** In the three financial years to March 2026, people in India filed over 53.8 lakh cyber fraud complaints and reported over ₹56,087 crore lost. About ₹206 crore has been refunded [1]. Help has to come while the caller is still on the line. Existing tools can say "this may be a scam". They do not say what will happen next, which is what a frightened person needs in order to stop.

**Idea.** Scam calls follow scripts. If we know where a caller is in the script, we know the next line. When the caller then says that line, the spell breaks.

**What it does.** You type what the caller has said, in your own language. Agli Chaal finds which of 10 scam scripts the call follows and which of 53 moves it has reached. It shows the next line, one thing to do, the government's own warning, and the 1930 helpline. If the line comes true, you tap once and the sheet moves on. If the call looks ordinary, it says it found no script.

**How it works.** Param 2 Embedding turns each sentence into a vector and compares it with our library. A small sequence method (a left-to-right hidden Markov model for each script) adds up the evidence over the call to choose the script and find the place in it. A rival "ordinary call" explanation keeps false alarms down. Param 2 is the only AI model. Nothing is generated: every line shown was written in advance.

**Results.** On 31 simulated call stories in 15 languages and writing styles, the next move was right on the first guess 73% of the time (95% interval 63 to 81) and within two guesses 91%. The same method with word matching got 31%. In languages and spellings that are not in our library, Param 2 got 78% and word matching 9%. 3 of 16 genuine call stories were wrongly questioned, one of them with confidence. We wrote the stories ourselves, so real calls will be harder.

**Honest limits.** No test with real victims yet. The lines in six languages still need native speakers to check them. No agency or bank has endorsed this.

**Next.** Native-speaker review, a small test with families, then a prompt sheet for 1930 operators and bank branch staff.

[1] Government of India, PIB release 2287674, 22 July 2026.
